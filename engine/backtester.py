"""
StupidBot Funding Harvest v1.1.0 — Real 180-Day Historical Funding Backtester.

Fetches REAL historical 8-hour funding settlements from Binance `/fapi/v1/fundingRate`
(up to 540 records = 180 days) + REAL Spot 8-hour klines (`/api/v3/klines`), and
simulates exact Delta-Neutral Cash-and-Carry:
  - Capital Split: Spot Long = C * L / (L + 1), Perp Short Collateral = C / (L + 1)
    (At L = 1x -> exact 50% Spot Long + 50% 1x Perp Short)
  - Exact Spot Fee (bps), Perp Fee (bps), Entry/Exit Slippage (bps) — 0 bps allowed!
  - Strict ZERO-LOOKAHEAD Negative-Funding Auto-Guard (uses ONLY trailing past rates)
  - Realistic Short-Leg Liquidation check when leverage > 1x
  - Apples-to-apples comparison vs Always-On Delta-Neutral & Buy & Hold Spot
  - Monthly × Week-of-Month Funding Yield Heatmap matrix + full time-series arrays
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from engine.exchange_client import (
    PAIR_MAP,
    THAILAND_TZ,
    ExchangeClient,
    compute_annualized_apy,
    normalize_symbol,
    safe_float,
)
from engine.risk_guard import DEFAULT_MMR

WEEK_BUCKETS = (
    "W1 (1-7)",
    "W2 (8-14)",
    "W3 (15-21)",
    "W4 (22-28)",
    "W5 (29-31)",
)


def _match_spot_price(
    ts_ms: int,
    spot_map: Dict[int, float],
    sorted_spot_ts: List[int],
    fallback_mark: float,
) -> float:
    """Align 8h funding timestamp to nearest real Spot 8h candle close."""
    if ts_ms in spot_map:
        return spot_map[ts_ms]
    # Exact 8h bucket floor
    eight_h_ms = 8 * 3600 * 1000
    floored = (ts_ms // eight_h_ms) * eight_h_ms
    if floored in spot_map:
        return spot_map[floored]
    if not sorted_spot_ts:
        return fallback_mark

    # Binary search nearest timestamp within 24 hours
    lo, hi = 0, len(sorted_spot_ts) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if sorted_spot_ts[mid] < ts_ms:
            lo = mid + 1
        else:
            hi = mid
    best_ts = sorted_spot_ts[lo]
    if lo > 0 and abs(sorted_spot_ts[lo - 1] - ts_ms) < abs(best_ts - ts_ms):
        best_ts = sorted_spot_ts[lo - 1]
    if abs(best_ts - ts_ms) <= 3 * eight_h_ms:
        return spot_map[best_ts]
    return fallback_mark


def _compute_max_drawdown_pct(equity_curve: List[float]) -> float:
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    max_dd = 0.0
    for val in equity_curve:
        if val > peak:
            peak = val
        if peak > 0:
            dd = ((peak - val) / peak) * 100.0
            if dd > max_dd:
                max_dd = dd
    return round(max_dd, 2)


def _compute_sharpe_approx(equity_curve: List[float]) -> float:
    if len(equity_curve) < 4:
        return 0.0
    rets: List[float] = []
    for i in range(1, len(equity_curve)):
        prev = equity_curve[i - 1]
        if prev > 0:
            rets.append((equity_curve[i] - prev) / prev)
    if len(rets) < 3:
        return 0.0
    mean_r = sum(rets) / len(rets)
    var_r = sum((r - mean_r) ** 2 for r in rets) / len(rets)
    std_r = math.sqrt(max(0.0, var_r))
    if std_r <= 1e-12:
        return 0.0 if mean_r <= 0 else 10.0
    # 3 settlements/day * 365 days = 1095 periods/year
    sharpe = (mean_r / std_r) * math.sqrt(1095.0)
    return round(max(-20.0, min(20.0, sharpe)), 2)


def _simulate_delta_neutral_leg(
    rates: List[float],
    prices: List[float],
    capital_usdt: float,
    spot_fee_bps: float,
    perp_fee_bps: float,
    slippage_bps: float,
    leverage: float,
    auto_guard: bool,
    guard_window: int = 21,
    guard_threshold_bps: float = -0.25,
    maintenance_margin_rate: float = DEFAULT_MMR,
) -> Dict[str, Any]:
    """
    Core deterministic settlement-by-settlement Cash-and-Carry engine.
    Strict zero-lookahead: Auto-Guard decisions at step `i` inspect ONLY `rates[:i]`.
    """
    n = len(rates)
    if n == 0:
        raise ValueError("Cannot simulate backtest with zero funding records.")

    one_way_rate = (spot_fee_bps + perp_fee_bps + 2.0 * slippage_bps) / 10000.0
    notional_ratio = leverage / (leverage + 1.0)
    liq_multiplier = (1.0 + 1.0 / leverage) / (1.0 + maintenance_margin_rate)
    reentry_hysteresis = 0.000015  # +0.15 bps buffer to avoid fee-burning whipsaw
    thresh_dec = guard_threshold_bps / 10000.0

    equity = float(capital_usdt)
    in_position = False
    entry_price = prices[0]
    notional = 0.0

    total_fees = 0.0
    gross_funding = 0.0
    positive_funding_sum = 0.0
    negative_funding_sum = 0.0
    positive_collected = 0
    negative_paid = 0
    in_market_bars = 0
    guard_switches = 0
    liquidation_events = 0

    equity_curve: List[float] = []
    cum_funding_curve: List[float] = []
    in_pos_flags: List[int] = []

    def _open_pos(cur_price: float) -> None:
        nonlocal equity, in_position, entry_price, notional, total_fees
        if equity <= 0.0:
            return
        notional = equity * notional_ratio
        fee = notional * one_way_rate
        equity = max(0.0, equity - fee)
        total_fees += fee
        entry_price = cur_price
        in_position = True

    def _close_pos() -> None:
        nonlocal equity, in_position, notional, total_fees
        if not in_position:
            return
        fee = notional * one_way_rate
        equity = max(0.0, equity - fee)
        total_fees += fee
        notional = 0.0
        in_position = False

    for i in range(n):
        px = prices[i]
        rate = rates[i]

        # Decide position state BEFORE observing settlement `i` (ZERO lookahead)
        if not auto_guard:
            if not in_position and equity > 0.0:
                _open_pos(px)
        else:
            if i == 0:
                _open_pos(px)
            else:
                past = rates[max(0, i - guard_window) : i]
                rolling_mean = sum(past) / len(past)
                if in_position and rolling_mean < thresh_dec:
                    _close_pos()
                    guard_switches += 1
                elif (not in_position) and rolling_mean >= (max(0.0, thresh_dec) + reentry_hysteresis):
                    _open_pos(px)
                    guard_switches += 1

        # Check short-leg liquidation during violent upside surge (if leverage > 1x)
        if in_position and entry_price > 0.0 and px >= entry_price * liq_multiplier:
            # Forced short-leg liquidation penalty (~1.5% of notional + rebalance fee)
            penalty = notional * (0.015 + one_way_rate)
            equity = max(0.0, equity - penalty)
            total_fees += penalty
            liquidation_events += 1
            entry_price = px
            notional = equity * notional_ratio

        # Settle 8-hour funding payment
        if in_position and equity > 0.0:
            in_market_bars += 1
            payment = notional * rate
            equity = max(0.0, equity + payment)
            gross_funding += payment
            if payment >= 0.0:
                positive_funding_sum += payment
                positive_collected += 1
            else:
                negative_funding_sum += payment
                negative_paid += 1
            # Keep notional synced to current equity only on rebalance; otherwise Delta remains neutral
            # Mark-to-market liquidation equity deducts hypothetical exit fee
            mtm_equity = max(0.0, equity - notional * one_way_rate)
        else:
            mtm_equity = equity

        equity_curve.append(round(mtm_equity, 2))
        cum_funding_curve.append(round(gross_funding, 2))
        in_pos_flags.append(1 if in_position else 0)

    # Close position at end for exact realized net profit
    if in_position:
        _close_pos()
        equity_curve[-1] = round(equity, 2)

    actual_days = max(1.0, n / 3.0)
    net_profit = equity - capital_usdt
    net_roi_pct = (net_profit / capital_usdt) * 100.0
    annualized_apy_pct = net_roi_pct * (365.0 / actual_days)
    max_dd_pct = _compute_max_drawdown_pct(equity_curve)
    sharpe = _compute_sharpe_approx(equity_curve)

    avg_daily_gross = gross_funding / actual_days
    if total_fees <= 0.0:
        break_even_days: Optional[float] = 0.0
    elif avg_daily_gross <= 0.0:
        break_even_days = None
    else:
        break_even_days = round(total_fees / avg_daily_gross, 2)

    return {
        "final_equity_usdt": round(equity, 2),
        "net_profit_usdt": round(net_profit, 2),
        "net_roi_pct": round(net_roi_pct, 2),
        "annualized_apy_pct": round(annualized_apy_pct, 2),
        "gross_funding_usdt": round(gross_funding, 2),
        "positive_funding_usdt": round(positive_funding_sum, 2),
        "negative_funding_usdt": round(negative_funding_sum, 2),
        "total_fees_usdt": round(total_fees, 2),
        "positive_collected_count": positive_collected,
        "negative_paid_count": negative_paid,
        "in_market_pct": round((in_market_bars / n) * 100.0, 1),
        "guard_switches": guard_switches,
        "liquidation_events": liquidation_events,
        "max_drawdown_pct": max_dd_pct,
        "sharpe_ratio": sharpe,
        "break_even_days": break_even_days,
        "equity_curve": equity_curve,
        "cumulative_funding_curve": cum_funding_curve,
        "in_position_flags": in_pos_flags,
    }


def _simulate_buy_and_hold(
    prices: List[float],
    capital_usdt: float,
    spot_fee_bps: float,
    slippage_bps: float,
) -> Dict[str, Any]:
    one_way = (spot_fee_bps + slippage_bps) / 10000.0
    entry_fee = capital_usdt * one_way
    invested = max(0.0, capital_usdt - entry_fee)
    p0 = prices[0] if prices and prices[0] > 0 else 1.0
    coin_qty = invested / p0

    curve: List[float] = []
    for px in prices:
        gross_val = coin_qty * px
        mtm_net = max(0.0, gross_val * (1.0 - one_way))
        curve.append(round(mtm_net, 2))

    final_eq = curve[-1] if curve else capital_usdt
    exit_fee = (coin_qty * prices[-1]) * one_way if prices else 0.0
    actual_days = max(1.0, len(prices) / 3.0)
    net_profit = final_eq - capital_usdt
    net_roi_pct = (net_profit / capital_usdt) * 100.0
    ann_apy = net_roi_pct * (365.0 / actual_days)

    return {
        "final_equity_usdt": round(final_eq, 2),
        "net_profit_usdt": round(net_profit, 2),
        "net_roi_pct": round(net_roi_pct, 2),
        "annualized_apy_pct": round(ann_apy, 2),
        "total_fees_usdt": round(entry_fee + exit_fee, 2),
        "max_drawdown_pct": _compute_max_drawdown_pct(curve),
        "sharpe_ratio": _compute_sharpe_approx(curve),
        "start_price": round(p0, 4),
        "end_price": round(prices[-1], 4) if prices else round(p0, 4),
        "spot_price_change_pct": round(((prices[-1] / p0) - 1.0) * 100.0, 2) if prices else 0.0,
        "equity_curve": curve,
    }


def _build_monthly_heatmap(
    timestamps_ms: List[int], rates: List[float]
) -> Dict[str, Any]:
    """
    Build a Month (YYYY-MM) x Week-of-Month (W1..W5) annualized funding APY matrix
    plus monthly rollup rows for ECharts Heatmap visualization.
    """
    buckets_data: Dict[Tuple[str, int], List[float]] = defaultdict(list)
    month_data: Dict[str, List[float]] = defaultdict(list)

    for ts_ms, r in zip(timestamps_ms, rates):
        dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=THAILAND_TZ)
        ym = dt.strftime("%Y-%m")
        day = dt.day
        w_idx = min(4, (day - 1) // 7)
        buckets_data[(ym, w_idx)].append(r)
        month_data[ym].append(r)

    months = sorted(month_data.keys())
    cells: List[Dict[str, Any]] = []
    min_apy = 0.0
    max_apy = 0.0

    for m_idx, ym in enumerate(months):
        for w_idx in range(5):
            vals = buckets_data.get((ym, w_idx), [])
            if not vals:
                continue
            avg_r = sum(vals) / len(vals)
            apy = round(compute_annualized_apy(avg_r, 8.0), 2)
            pos_pct = round((sum(1 for x in vals if x > 0.0) / len(vals)) * 100.0, 1)
            min_apy = min(min_apy, apy)
            max_apy = max(max_apy, apy)
            cells.append(
                {
                    "month_idx": m_idx,
                    "bucket_idx": w_idx,
                    "month": ym,
                    "bucket": WEEK_BUCKETS[w_idx],
                    "apy_pct": apy,
                    "avg_rate_bps": round(avg_r * 10000.0, 3),
                    "count": len(vals),
                    "positive_pct": pos_pct,
                }
            )

    monthly_rows: List[Dict[str, Any]] = []
    for ym in months:
        vals = month_data[ym]
        avg_r = sum(vals) / len(vals)
        pos = sum(1 for x in vals if x > 0.0)
        monthly_rows.append(
            {
                "month": ym,
                "settlements": len(vals),
                "positive_pct": round((pos / len(vals)) * 100.0, 1),
                "avg_rate_bps": round(avg_r * 10000.0, 3),
                "annualized_apy_pct": round(compute_annualized_apy(avg_r, 8.0), 2),
                "cumulative_yield_pct": round(sum(vals) * 100.0, 3),
            }
        )

    return {
        "months": months,
        "buckets": list(WEEK_BUCKETS),
        "cells": cells,
        "min_apy": round(min_apy, 2),
        "max_apy": round(max_apy, 2),
        "monthly_rows": monthly_rows,
    }


def run_funding_backtest(
    exchange_client: ExchangeClient,
    symbol: str = "BTCUSDT",
    days: int = 180,
    capital_usdt: float = 10000.0,
    spot_fee_bps: float = 10.0,
    perp_fee_bps: float = 5.0,
    slippage_bps: float = 3.0,
    leverage: float = 1.0,
    auto_guard: bool = True,
    guard_window: int = 21,
    guard_threshold_bps: float = -0.25,
    force_offline: bool = False,
) -> Dict[str, Any]:
    """Run full 180-day real historical funding rate backtest with 3-way comparison."""
    sym = normalize_symbol(symbol)
    spec = PAIR_MAP[sym]

    if not math.isfinite(capital_usdt) or capital_usdt <= 0.0:
        raise ValueError("capital_usdt must be > 0.")
    if not math.isfinite(leverage) or leverage < 1.0 or leverage > 3.0:
        raise ValueError("leverage must be between 1.0 and 3.0.")
    if spot_fee_bps < 0.0 or perp_fee_bps < 0.0 or slippage_bps < 0.0:
        raise ValueError("Fee and slippage bps must be >= 0.")

    clamped_days = max(30, min(int(days), 180))
    clamped_window = max(3, min(int(guard_window), 60))

    funding_records, funding_source = exchange_client.fetch_historical_funding(
        symbol=sym, days=clamped_days, force_offline=force_offline
    )
    if len(funding_records) < 3:
        raise ValueError(f"Insufficient historical funding records for {sym}.")

    start_ms = int(funding_records[0]["fundingTime"])
    spot_map, spot_source = exchange_client.fetch_spot_klines_8h(
        symbol=sym,
        start_ms=start_ms,
        days=clamped_days,
        force_offline=force_offline or (funding_source == "offline_fallback"),
        funding_records=funding_records,
    )
    sorted_spot_ts = sorted(spot_map.keys())

    timestamps_ms: List[int] = []
    dates: List[str] = []
    rates: List[float] = []
    rates_bps: List[float] = []
    prices: List[float] = []

    last_valid_px = float(spec["fallback_price"])
    for rec in funding_records:
        ts = int(rec["fundingTime"])
        r = safe_float(rec.get("fundingRate"), 0.0)
        mp = safe_float(rec.get("markPrice"), 0.0)
        px = _match_spot_price(ts, spot_map, sorted_spot_ts, mp if mp > 0 else last_valid_px)
        if px <= 0:
            px = last_valid_px
        last_valid_px = px

        timestamps_ms.append(ts)
        dates.append(datetime.fromtimestamp(ts / 1000.0, tz=THAILAND_TZ).strftime("%Y-%m-%d %H:%M"))
        rates.append(r)
        rates_bps.append(round(r * 10000.0, 3))
        prices.append(round(px, spec["decimals"] + 2 if px < 10 else spec["decimals"]))

    always_on = _simulate_delta_neutral_leg(
        rates=rates,
        prices=prices,
        capital_usdt=capital_usdt,
        spot_fee_bps=spot_fee_bps,
        perp_fee_bps=perp_fee_bps,
        slippage_bps=slippage_bps,
        leverage=leverage,
        auto_guard=False,
    )
    guarded = _simulate_delta_neutral_leg(
        rates=rates,
        prices=prices,
        capital_usdt=capital_usdt,
        spot_fee_bps=spot_fee_bps,
        perp_fee_bps=perp_fee_bps,
        slippage_bps=slippage_bps,
        leverage=leverage,
        auto_guard=True,
        guard_window=clamped_window,
        guard_threshold_bps=guard_threshold_bps,
    )
    buy_hold = _simulate_buy_and_hold(
        prices=prices,
        capital_usdt=capital_usdt,
        spot_fee_bps=spot_fee_bps,
        slippage_bps=slippage_bps,
    )

    active = guarded if auto_guard else always_on
    total_settlements = len(rates)
    pos_settlements = sum(1 for r in rates if r > 0.0)
    zero_settlements = sum(1 for r in rates if r == 0.0)
    neg_settlements = total_settlements - pos_settlements - zero_settlements

    avg_rate = sum(rates) / total_settlements
    heatmap = _build_monthly_heatmap(timestamps_ms, rates)

    def _strip_curves(d: Dict[str, Any]) -> Dict[str, Any]:
        return {
            k: v
            for k, v in d.items()
            if k not in ("equity_curve", "cumulative_funding_curve", "in_position_flags")
        }

    return {
        "meta": {
            "symbol": sym,
            "base": spec["base"],
            "name": spec["name"],
            "days_requested": clamped_days,
            "actual_days": round(total_settlements / 3.0, 1),
            "settlements_count": total_settlements,
            "start_date": dates[0],
            "end_date": dates[-1],
            "funding_source": funding_source,
            "spot_source": spot_source,
            "capital_usdt": round(capital_usdt, 2),
            "leverage": round(leverage, 2),
            "spot_fee_bps": round(spot_fee_bps, 2),
            "perp_fee_bps": round(perp_fee_bps, 2),
            "slippage_bps": round(slippage_bps, 2),
            "auto_guard": bool(auto_guard),
            "guard_window": clamped_window,
            "guard_threshold_bps": round(guard_threshold_bps, 2),
        },
        "funding_stats": {
            "total_settlements": total_settlements,
            "positive_count": pos_settlements,
            "negative_count": neg_settlements,
            "zero_count": zero_settlements,
            "positive_pct": round((pos_settlements / total_settlements) * 100.0, 1),
            "negative_pct": round((neg_settlements / total_settlements) * 100.0, 1),
            "avg_rate_bps": round(avg_rate * 10000.0, 3),
            "raw_annualized_apy_pct": round(compute_annualized_apy(avg_rate, 8.0), 2),
            "max_rate_bps": round(max(rates) * 10000.0, 3),
            "min_rate_bps": round(min(rates) * 10000.0, 3),
        },
        "active_summary": _strip_curves(active),
        "comparison": {
            "always_on": _strip_curves(always_on),
            "guarded": _strip_curves(guarded),
            "buy_and_hold": _strip_curves(buy_hold),
            "alpha_vs_buy_hold_pct": round(
                active["net_roi_pct"] - buy_hold["net_roi_pct"], 2
            ),
            "guard_benefit_usdt": round(
                guarded["net_profit_usdt"] - always_on["net_profit_usdt"], 2
            ),
        },
        "monthly_heatmap": heatmap,
        "series": {
            "timestamps_ms": timestamps_ms,
            "dates": dates,
            "spot_prices": prices,
            "funding_rates_bps": rates_bps,
            "equity_active": active["equity_curve"],
            "equity_always_on": always_on["equity_curve"],
            "equity_guarded": guarded["equity_curve"],
            "equity_buy_hold": buy_hold["equity_curve"],
            "cumulative_funding_usdt": active["cumulative_funding_curve"],
            "in_position": active["in_position_flags"],
        },
    }
