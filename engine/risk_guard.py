"""
StupidBot Funding Harvest v1.1.0 — Delta-Neutral Risk & Liquidation Guard Calculator.

Exact institutional Cash-and-Carry position sizing:
  - Total Capital C splits into:
      Spot Long Notional    N = C * L / (L + 1)
      Perp Short Collateral M = C / (L + 1) = N / L
    where L in [1.0, 3.0] is short-leg isolated leverage.
    At L = 1.0 -> exact 50.0% Spot Long + 50.0% 1x Perp Short (Delta = 0).
  - Isolated Short-Leg Liquidation Price:
      P_liq = P_entry * (1 + 1 / L) / (1 + MMR)
  - Price Surge Buffer % before liquidation:
      Buffer % = (P_liq / P_entry - 1) * 100
  - Break-Even Days to recover round-trip entry + exit fees & slippage.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from engine.exchange_client import PAIR_MAP, normalize_symbol

DEFAULT_MMR = 0.005  # 0.5% standard Tier-1 USDT-M perpetual maintenance margin rate
PRESET_LEVERAGES = (1.0, 1.5, 2.0, 3.0)
STRESS_MOVES_PCT = (-30.0, -15.0, 0.0, 20.0, 35.0, 50.0, 75.0, 100.0)


def classify_risk_tier(leverage: float) -> Dict[str, str]:
    if leverage <= 1.25:
        return {
            "code": "SAFE_1X",
            "label": "SAFE 1x",
            "label_th": "ปลอดภัย (SAFE 1x)",
            "severity": "safe",
            "guidance_th": "บัฟเฟอร์ราคาพุ่ง ~99% ทน Short Squeeze รุนแรงได้ เหมาะสำหรับถือรับ Funding ระยะยาว",
            "guidance_en": "~99% upside buffer absorbs severe short squeezes. Ideal for long-term cash-and-carry.",
        }
    if leverage <= 2.25:
        return {
            "code": "CAUTION_2X",
            "label": "CAUTION 2x",
            "label_th": "ระมัดระวัง (CAUTION 2x)",
            "severity": "caution",
            "guidance_th": "ได้ผลตอบแทนต่อทุนสูงขึ้น แต่ต้องตั้งแจ้งเตือนเติม Margin หากราคาพุ่งเกิน +30%",
            "guidance_en": "Higher capital efficiency, but requires active margin rebalance alerts if price rallies > +30%.",
        }
    return {
        "code": "HIGH_RISK_3X",
        "label": "HIGH RISK 3x",
        "label_th": "เสี่ยงสูง (HIGH RISK 3x)",
        "severity": "danger",
        "guidance_th": "บัฟเฟอร์ขา Short แคบมาก (~32.7%) เสี่ยงโดน Liquidate ขา Short ระหว่าง Short Squeeze แม้มูลค่าพอร์ตรวมไม่ขาดทุน!",
        "guidance_en": "Tight short liquidation buffer (~32.7%). High risk of short-leg liquidation during violent squeezes.",
    }


def compute_leverage_profile(
    capital_usdt: float,
    entry_price: float,
    leverage: float,
    funding_rate_8h_pct: float,
    spot_fee_bps: float,
    perp_fee_bps: float,
    slippage_bps: float,
    maintenance_margin_rate: float = DEFAULT_MMR,
    price_decimals: int = 2,
) -> Dict[str, Any]:
    notional_usdt = capital_usdt * (leverage / (leverage + 1.0))
    spot_allocation_usdt = notional_usdt
    perp_collateral_usdt = capital_usdt - spot_allocation_usdt
    coin_qty = notional_usdt / entry_price

    liq_price = entry_price * (1.0 + (1.0 / leverage)) / (1.0 + maintenance_margin_rate)
    surge_buffer_pct = ((liq_price / entry_price) - 1.0) * 100.0
    rebalance_trigger_pct = surge_buffer_pct * 0.65
    rebalance_trigger_price = entry_price * (1.0 + rebalance_trigger_pct / 100.0)

    one_way_bps = spot_fee_bps + perp_fee_bps + (2.0 * slippage_bps)
    round_trip_bps = 2.0 * one_way_bps
    round_trip_cost_usdt = notional_usdt * (round_trip_bps / 10000.0)
    round_trip_cost_pct_capital = (round_trip_cost_usdt / capital_usdt) * 100.0

    rate_decimal = funding_rate_8h_pct / 100.0
    payment_per_8h_usdt = notional_usdt * rate_decimal
    daily_funding_usdt = payment_per_8h_usdt * 3.0
    monthly_funding_usdt = daily_funding_usdt * 30.0
    annual_gross_usdt = daily_funding_usdt * 365.0
    annual_net_usdt = annual_gross_usdt - round_trip_cost_usdt

    gross_apy_pct = (annual_gross_usdt / capital_usdt) * 100.0
    net_apy_pct = (annual_net_usdt / capital_usdt) * 100.0

    if round_trip_cost_usdt <= 0.0:
        break_even_days: Optional[float] = 0.0
    elif daily_funding_usdt <= 0.0:
        break_even_days = None
    else:
        break_even_days = round(round_trip_cost_usdt / daily_funding_usdt, 2)

    tier = classify_risk_tier(leverage)
    px_dec = price_decimals + 2 if entry_price < 10 else price_decimals

    return {
        "leverage": round(leverage, 2),
        "spot_allocation_usdt": round(spot_allocation_usdt, 2),
        "perp_collateral_usdt": round(perp_collateral_usdt, 2),
        "notional_usdt": round(notional_usdt, 2),
        "spot_weight_pct": round((spot_allocation_usdt / capital_usdt) * 100.0, 2),
        "perp_weight_pct": round((perp_collateral_usdt / capital_usdt) * 100.0, 2),
        "capital_efficiency_pct": round((notional_usdt / capital_usdt) * 100.0, 2),
        "coin_qty": round(coin_qty, 6),
        "entry_price": round(entry_price, px_dec),
        "liquidation_price": round(liq_price, px_dec),
        "surge_buffer_pct": round(surge_buffer_pct, 2),
        "rebalance_trigger_price": round(rebalance_trigger_price, px_dec),
        "rebalance_trigger_pct": round(rebalance_trigger_pct, 2),
        "one_way_cost_bps": round(one_way_bps, 2),
        "round_trip_cost_bps": round(round_trip_bps, 2),
        "round_trip_cost_usdt": round(round_trip_cost_usdt, 2),
        "round_trip_cost_pct_capital": round(round_trip_cost_pct_capital, 4),
        "payment_per_8h_usdt": round(payment_per_8h_usdt, 4),
        "daily_funding_usdt": round(daily_funding_usdt, 2),
        "monthly_funding_usdt": round(monthly_funding_usdt, 2),
        "annual_gross_usdt": round(annual_gross_usdt, 2),
        "annual_net_usdt": round(annual_net_usdt, 2),
        "gross_apy_pct": round(gross_apy_pct, 2),
        "net_apy_pct": round(net_apy_pct, 2),
        "break_even_days": break_even_days,
        "risk_tier": tier,
    }


def calculate_risk_guard(
    symbol: str,
    capital_usdt: float,
    entry_price: float,
    leverage: float = 1.0,
    funding_rate_8h_pct: float = 0.01,
    spot_fee_bps: float = 10.0,
    perp_fee_bps: float = 5.0,
    slippage_bps: float = 3.0,
    maintenance_margin_rate: float = DEFAULT_MMR,
) -> Dict[str, Any]:
    """Full Delta-Neutral Risk & Liquidation Guard analysis with tier table & stress test."""
    sym = normalize_symbol(symbol)
    spec = PAIR_MAP[sym]

    for name, val in (
        ("capital_usdt", capital_usdt),
        ("entry_price", entry_price),
        ("leverage", leverage),
        ("funding_rate_8h_pct", funding_rate_8h_pct),
        ("spot_fee_bps", spot_fee_bps),
        ("perp_fee_bps", perp_fee_bps),
        ("slippage_bps", slippage_bps),
        ("maintenance_margin_rate", maintenance_margin_rate),
    ):
        if not math.isfinite(float(val)):
            raise ValueError(f"{name} must be a finite number.")

    if capital_usdt <= 0.0:
        raise ValueError("capital_usdt must be > 0.")
    if entry_price <= 0.0:
        raise ValueError("entry_price must be > 0.")
    if leverage < 1.0 or leverage > 3.0:
        raise ValueError("leverage must be between 1.0 and 3.0.")
    if spot_fee_bps < 0.0 or perp_fee_bps < 0.0 or slippage_bps < 0.0:
        raise ValueError("Fee and slippage bps must be >= 0.")
    if maintenance_margin_rate < 0.001 or maintenance_margin_rate >= 0.25:
        raise ValueError("maintenance_margin_rate must be between 0.001 and 0.25.")

    decimals = int(spec["decimals"])
    px_dec = decimals + 2 if entry_price < 10 else decimals

    selected = compute_leverage_profile(
        capital_usdt=capital_usdt,
        entry_price=entry_price,
        leverage=leverage,
        funding_rate_8h_pct=funding_rate_8h_pct,
        spot_fee_bps=spot_fee_bps,
        perp_fee_bps=perp_fee_bps,
        slippage_bps=slippage_bps,
        maintenance_margin_rate=maintenance_margin_rate,
        price_decimals=decimals,
    )

    tier_comparison = [
        compute_leverage_profile(
            capital_usdt=capital_usdt,
            entry_price=entry_price,
            leverage=lev,
            funding_rate_8h_pct=funding_rate_8h_pct,
            spot_fee_bps=spot_fee_bps,
            perp_fee_bps=perp_fee_bps,
            slippage_bps=slippage_bps,
            maintenance_margin_rate=maintenance_margin_rate,
            price_decimals=decimals,
        )
        for lev in PRESET_LEVERAGES
    ]

    # Price Stress-Test Table for selected leverage
    qty = selected["notional_usdt"] / entry_price
    perp_col = selected["perp_collateral_usdt"]
    liq_px = selected["liquidation_price"]

    stress_rows: List[Dict[str, Any]] = []
    for move_pct in STRESS_MOVES_PCT:
        new_px = entry_price * (1.0 + move_pct / 100.0)
        spot_pnl = qty * (new_px - entry_price)
        perp_pnl = qty * (entry_price - new_px)
        perp_equity = perp_col + perp_pnl
        maint_req = maintenance_margin_rate * qty * new_px
        liquidated = new_px >= liq_px or perp_equity <= maint_req
        margin_ratio_pct = (
            max(0.0, (perp_equity / (qty * new_px)) * 100.0) if (qty * new_px) > 0 else 0.0
        )
        # If liquidated, user loses the short collateral & incurs ~1.5% forced close slippage risk
        net_delta_pnl = (spot_pnl + perp_pnl) if not liquidated else (spot_pnl - perp_col)
        stress_rows.append(
            {
                "move_pct": move_pct,
                "simulated_price": round(new_px, px_dec),
                "spot_pnl_usdt": round(spot_pnl, 2),
                "perp_pnl_usdt": round(perp_pnl, 2),
                "net_delta_pnl_usdt": round(net_delta_pnl, 2),
                "perp_equity_usdt": round(max(0.0, perp_equity), 2),
                "margin_ratio_pct": round(margin_ratio_pct, 2),
                "liquidated": bool(liquidated),
            }
        )

    return {
        "symbol": sym,
        "base": spec["base"],
        "name": spec["name"],
        "capital_usdt": round(capital_usdt, 2),
        "funding_rate_8h_pct": round(funding_rate_8h_pct, 5),
        "funding_raw_apy_pct": round(funding_rate_8h_pct * 3.0 * 365.0, 2),
        "maintenance_margin_rate_pct": round(maintenance_margin_rate * 100.0, 3),
        "fees": {
            "spot_fee_bps": round(spot_fee_bps, 2),
            "perp_fee_bps": round(perp_fee_bps, 2),
            "slippage_bps": round(slippage_bps, 2),
        },
        "selected": selected,
        "tier_comparison": tier_comparison,
        "stress_scenarios": stress_rows,
    }
