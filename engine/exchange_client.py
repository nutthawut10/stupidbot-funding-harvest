"""
StupidBot Funding Harvest v1.1.0 — Live Multi-Exchange Funding Rate Scanner.

Concurrently fetches REAL public funding rates, next funding countdowns,
mark/index prices, spot-perp basis %, 24h volume, and open interest from:
  - Binance Futures (https://fapi.binance.com)
  - Bybit Linear    (https://api.bybit.com)
  - OKX Swap        (https://www.okx.com)

Features:
  - ZERO API Key required (100% public market endpoints)
  - Thread-safe 30-second TTL cache for live scanner + 5-minute TTL cache for 30d history
  - Resilient per-exchange timeout & graceful fallback (never crashes if 1+ exchange is slow)
  - Annualized APY (`rate * (24 / interval_h) * 365 * 100`), 7d & 30d avg stability score,
    and cross-exchange funding rate spread.
"""

from __future__ import annotations

import math
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

THAILAND_TZ = timezone(timedelta(hours=7))

EXCHANGES: Tuple[str, ...] = ("binance", "bybit", "okx")

EXCHANGE_LABELS: Dict[str, str] = {
    "binance": "Binance",
    "bybit": "Bybit",
    "okx": "OKX",
}

SUPPORTED_PAIRS: Tuple[Dict[str, Any], ...] = (
    {
        "symbol": "BTCUSDT",
        "base": "BTC",
        "name": "Bitcoin",
        "okx_id": "BTC-USDT-SWAP",
        "okx_index": "BTC-USDT",
        "decimals": 2,
        "fallback_price": 84500.0,
        "fallback_rate_8h": 0.000105,
        "fallback_oi_usd": 6_450_000_000.0,
        "fallback_vol_usd": 14_200_000_000.0,
    },
    {
        "symbol": "ETHUSDT",
        "base": "ETH",
        "name": "Ethereum",
        "okx_id": "ETH-USDT-SWAP",
        "okx_index": "ETH-USDT",
        "decimals": 2,
        "fallback_price": 2380.0,
        "fallback_rate_8h": 0.000118,
        "fallback_oi_usd": 3_820_000_000.0,
        "fallback_vol_usd": 9_150_000_000.0,
    },
    {
        "symbol": "SOLUSDT",
        "base": "SOL",
        "name": "Solana",
        "okx_id": "SOL-USDT-SWAP",
        "okx_index": "SOL-USDT",
        "decimals": 2,
        "fallback_price": 148.50,
        "fallback_rate_8h": 0.000142,
        "fallback_oi_usd": 1_940_000_000.0,
        "fallback_vol_usd": 4_650_000_000.0,
    },
    {
        "symbol": "BNBUSDT",
        "base": "BNB",
        "name": "BNB",
        "okx_id": "BNB-USDT-SWAP",
        "okx_index": "BNB-USDT",
        "decimals": 2,
        "fallback_price": 612.0,
        "fallback_rate_8h": 0.000095,
        "fallback_oi_usd": 680_000_000.0,
        "fallback_vol_usd": 1_240_000_000.0,
    },
    {
        "symbol": "XRPUSDT",
        "base": "XRP",
        "name": "XRP",
        "okx_id": "XRP-USDT-SWAP",
        "okx_index": "XRP-USDT",
        "decimals": 4,
        "fallback_price": 2.34,
        "fallback_rate_8h": 0.000135,
        "fallback_oi_usd": 1_520_000_000.0,
        "fallback_vol_usd": 3_480_000_000.0,
    },
    {
        "symbol": "DOGEUSDT",
        "base": "DOGE",
        "name": "Dogecoin",
        "okx_id": "DOGE-USDT-SWAP",
        "okx_index": "DOGE-USDT",
        "decimals": 5,
        "fallback_price": 0.184,
        "fallback_rate_8h": 0.000162,
        "fallback_oi_usd": 1_180_000_000.0,
        "fallback_vol_usd": 2_590_000_000.0,
    },
    {
        "symbol": "SUIUSDT",
        "base": "SUI",
        "name": "Sui",
        "okx_id": "SUI-USDT-SWAP",
        "okx_index": "SUI-USDT",
        "decimals": 4,
        "fallback_price": 2.86,
        "fallback_rate_8h": 0.000175,
        "fallback_oi_usd": 640_000_000.0,
        "fallback_vol_usd": 1_820_000_000.0,
    },
    {
        "symbol": "AVAXUSDT",
        "base": "AVAX",
        "name": "Avalanche",
        "okx_id": "AVAX-USDT-SWAP",
        "okx_index": "AVAX-USDT",
        "decimals": 2,
        "fallback_price": 22.40,
        "fallback_rate_8h": 0.000112,
        "fallback_oi_usd": 420_000_000.0,
        "fallback_vol_usd": 810_000_000.0,
    },
    {
        "symbol": "LINKUSDT",
        "base": "LINK",
        "name": "Chainlink",
        "okx_id": "LINK-USDT-SWAP",
        "okx_index": "LINK-USDT",
        "decimals": 3,
        "fallback_price": 15.80,
        "fallback_rate_8h": 0.000125,
        "fallback_oi_usd": 510_000_000.0,
        "fallback_vol_usd": 920_000_000.0,
    },
    {
        "symbol": "ADAUSDT",
        "base": "ADA",
        "name": "Cardano",
        "okx_id": "ADA-USDT-SWAP",
        "okx_index": "ADA-USDT",
        "decimals": 4,
        "fallback_price": 0.742,
        "fallback_rate_8h": 0.000108,
        "fallback_oi_usd": 630_000_000.0,
        "fallback_vol_usd": 1_190_000_000.0,
    },
    {
        "symbol": "NEARUSDT",
        "base": "NEAR",
        "name": "NEAR Protocol",
        "okx_id": "NEAR-USDT-SWAP",
        "okx_index": "NEAR-USDT",
        "decimals": 3,
        "fallback_price": 2.95,
        "fallback_rate_8h": 0.000088,
        "fallback_oi_usd": 240_000_000.0,
        "fallback_vol_usd": 460_000_000.0,
    },
    {
        "symbol": "LTCUSDT",
        "base": "LTC",
        "name": "Litecoin",
        "okx_id": "LTC-USDT-SWAP",
        "okx_index": "LTC-USDT",
        "decimals": 2,
        "fallback_price": 94.50,
        "fallback_rate_8h": -0.000025,
        "fallback_oi_usd": 380_000_000.0,
        "fallback_vol_usd": 690_000_000.0,
    },
)

PAIR_MAP: Dict[str, Dict[str, Any]] = {p["symbol"]: p for p in SUPPORTED_PAIRS}
ALL_SYMBOLS: Tuple[str, ...] = tuple(p["symbol"] for p in SUPPORTED_PAIRS)

_BASE_TO_SYMBOL: Dict[str, str] = {p["base"]: p["symbol"] for p in SUPPORTED_PAIRS}


def normalize_symbol(raw: str) -> str:
    """Strictly validate and normalize a symbol against the curated allowlist."""
    if not isinstance(raw, str):
        raise ValueError("Symbol must be a string.")
    cleaned = re.sub(r"[\s/\-_]+", "", raw.strip().upper())
    if cleaned in PAIR_MAP:
        return cleaned
    if cleaned in _BASE_TO_SYMBOL:
        return _BASE_TO_SYMBOL[cleaned]
    if cleaned.endswith("USDTSWAP") and cleaned[:-4] in PAIR_MAP:
        return cleaned[:-4]
    raise ValueError(
        f"Unsupported symbol '{raw}'. Allowed symbols: {', '.join(ALL_SYMBOLS)}."
    )


def normalize_exchange(raw: str) -> str:
    """Strictly validate an exchange identifier against the allowlist."""
    if not isinstance(raw, str):
        raise ValueError("Exchange must be a string.")
    cleaned = raw.strip().lower()
    if cleaned in EXCHANGES:
        return cleaned
    raise ValueError(
        f"Unsupported exchange '{raw}'. Allowed exchanges: {', '.join(EXCHANGES)}."
    )


def safe_float(val: Any, default: float = 0.0) -> float:
    try:
        num = float(val)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def safe_int(val: Any, default: int = 0) -> int:
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def compute_annualized_apy(rate: float, interval_hours: float = 8.0) -> float:
    """Convert periodic funding rate (decimal, e.g. 0.0001 = 0.01%) to annualized APY %."""
    if not math.isfinite(rate) or not math.isfinite(interval_hours) or interval_hours <= 0:
        return 0.0
    periods_per_day = 24.0 / interval_hours
    return rate * periods_per_day * 365.0 * 100.0


def compute_next_8h_settlement_ms(now_ms: Optional[int] = None) -> int:
    """Return the next UTC 00:00 / 08:00 / 16:00 (07:00 / 15:00 / 23:00 ICT) timestamp in ms."""
    ts_ms = int(time.time() * 1000) if now_ms is None else int(now_ms)
    eight_h_ms = 8 * 3600 * 1000
    return ((ts_ms // eight_h_ms) + 1) * eight_h_ms


def format_ict_time(ts_ms: int) -> str:
    if ts_ms <= 0:
        return "-"
    dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=THAILAND_TZ)
    return dt.strftime("%H:%M ICT")


def format_ict_datetime(ts_ms: int) -> str:
    if ts_ms <= 0:
        return "-"
    dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=THAILAND_TZ)
    return dt.strftime("%Y-%m-%d %H:%M ICT")


def compute_stability_metrics(rates: List[float]) -> Dict[str, float]:
    """
    Compute 7-day avg APY (21 settlements), 30-day avg APY (90 settlements),
    positive settlement %, and 0-100 stability score from chronological 8h rates.
    """
    clean = [float(r) for r in rates if math.isfinite(float(r))]
    if not clean:
        return {
            "avg_7d_rate": 0.0,
            "avg_7d_apy": 0.0,
            "avg_30d_rate": 0.0,
            "avg_30d_apy": 0.0,
            "positive_30d_pct": 0.0,
            "stability_score": 0.0,
        }
    window_30d = clean[-90:]
    window_7d = clean[-21:]

    avg_30d = sum(window_30d) / len(window_30d)
    avg_7d = sum(window_7d) / len(window_7d)
    pos_ratio = sum(1 for r in window_30d if r > 0.0) / len(window_30d)
    pos_pct = pos_ratio * 100.0

    # Standard deviation in bps (1 bps = 0.0001)
    mean_bps = avg_30d * 10000.0
    var_bps = sum(((r * 10000.0) - mean_bps) ** 2 for r in window_30d) / len(window_30d)
    std_bps = math.sqrt(max(0.0, var_bps))

    # Stability score: 65% weight on positive consistency + 35% weight on low rate volatility
    vol_score = max(0.0, 1.0 - (std_bps / 2.5)) * 35.0
    consistency_score = pos_ratio * 65.0
    if avg_30d <= 0.0:
        consistency_score *= 0.45
    stability = max(0.0, min(100.0, consistency_score + vol_score))

    return {
        "avg_7d_rate": round(avg_7d, 8),
        "avg_7d_apy": round(compute_annualized_apy(avg_7d, 8.0), 2),
        "avg_30d_rate": round(avg_30d, 8),
        "avg_30d_apy": round(compute_annualized_apy(avg_30d, 8.0), 2),
        "positive_30d_pct": round(pos_pct, 1),
        "stability_score": round(stability, 1),
    }


def generate_offline_funding_history(symbol: str, days: int = 180) -> List[Dict[str, Any]]:
    """
    Deterministic realistic 8-hour funding rate history used ONLY when
    `force_offline=True` or when live Binance API is completely unreachable.
    Includes realistic positive bull waves + realistic brief negative funding dips.
    """
    sym = normalize_symbol(symbol)
    spec = PAIR_MAP[sym]
    count = max(3, int(days) * 3)
    base_rate = float(spec["fallback_rate_8h"])
    base_price = float(spec["fallback_price"])
    seed = sum(ord(ch) * (i + 1) for i, ch in enumerate(sym))

    eight_h_ms = 8 * 3600 * 1000
    now_aligned = (int(time.time() * 1000) // eight_h_ms) * eight_h_ms
    start_ms = now_aligned - (count - 1) * eight_h_ms

    records: List[Dict[str, Any]] = []
    price = base_price * 1.12  # starts slightly higher so bear/choppy B&H comparison is realistic
    for idx in range(count):
        ts_ms = start_ms + idx * eight_h_ms
        t = idx / max(1, count - 1)
        # Multi-frequency deterministic cycle with 2 realistic negative-funding stress dips
        wave_a = math.sin(2.0 * math.pi * t * 3.0 + (seed % 7) * 0.4)
        wave_b = math.cos(2.0 * math.pi * t * 11.0 + (seed % 5) * 0.7)
        dip1 = -0.00024 * math.exp(-((t - 0.34) / 0.055) ** 2)
        dip2 = -0.00019 * math.exp(-((t - 0.74) / 0.048) ** 2)
        surge = 0.00014 * math.exp(-((t - 0.55) / 0.07) ** 2)

        raw_rate = (
            max(0.000045, base_rate)
            + 0.000055 * wave_a
            + 0.000025 * wave_b
            + dip1
            + dip2
            + surge
        )
        # Keep LTC slightly weaker in offline fallback for variety
        if base_rate < 0:
            raw_rate -= 0.00007
        rate = max(-0.00075, min(0.00085, raw_rate))

        # Realistic choppy spot price drift correlated gently with funding sentiment
        ret = -0.00028 + 0.0075 * math.sin(idx * 0.14 + seed * 0.01) + 0.0042 * math.cos(idx * 0.31 + seed * 0.03)
        if 0.28 < t < 0.42:
            ret -= 0.0042
        elif 0.68 < t < 0.80:
            ret -= 0.0031
        price = max(base_price * 0.35, price * (1.0 + ret))

        records.append(
            {
                "symbol": sym,
                "fundingTime": ts_ms,
                "fundingRate": round(rate, 8),
                "markPrice": round(price, spec["decimals"] + 2 if price < 10 else spec["decimals"]),
            }
        )
    return records


def generate_offline_spot_klines(symbol: str, funding_records: List[Dict[str, Any]]) -> Dict[int, float]:
    """Generate deterministic 8h spot close map aligned to funding timestamps."""
    sym = normalize_symbol(symbol)
    spec = PAIR_MAP[sym]
    decimals = spec["decimals"] + 2 if spec["fallback_price"] < 10 else spec["decimals"]
    out: Dict[int, float] = {}
    for rec in funding_records:
        ts = int(rec["fundingTime"])
        mp = safe_float(rec.get("markPrice"), spec["fallback_price"])
        out[ts] = round(mp * 0.9998, decimals)
    return out


class ExchangeClient:
    """
    Thread-safe live multi-exchange funding client (Binance, Bybit, OKX)
    with 30s scanner TTL cache and 5m historical stability cache.
    """

    def __init__(
        self,
        prefer_offline: bool = False,
        scanner_ttl_sec: float = 30.0,
        history_ttl_sec: float = 300.0,
        timeout_sec: float = 10.0,
    ) -> None:
        self.prefer_offline = bool(prefer_offline)
        self.scanner_ttl_sec = float(scanner_ttl_sec)
        self.history_ttl_sec = float(history_ttl_sec)
        self.timeout_sec = float(timeout_sec)

        self._lock = threading.RLock()
        self._scanner_cache: Optional[Tuple[float, Dict[str, Any]]] = None
        self._stability_cache: Dict[str, Tuple[float, Dict[str, float]]] = {}
        self._funding_hist_cache: Dict[Tuple[str, int], Tuple[float, List[Dict[str, Any]], str]] = {}
        self._spot_klines_cache: Dict[Tuple[str, int], Tuple[float, Dict[int, float], str]] = {}

        self._headers = {
            "User-Agent": "StupidBotFundingHarvest/1.1.0 (+https://github.com/nutthawut10/stupidbot-funding-harvest)",
            "Accept": "application/json",
        }

    def clear_cache(self) -> None:
        with self._lock:
            self._scanner_cache = None
            self._stability_cache.clear()
            self._funding_hist_cache.clear()
            self._spot_klines_cache.clear()

    # ------------------------------------------------------------------
    # Per-Exchange Live Fetchers (Resilient, Isolated Timeouts)
    # ------------------------------------------------------------------
    def _fetch_binance_live(self) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
        t0 = time.monotonic()
        result: Dict[str, Dict[str, Any]] = {}
        try:
            with httpx.Client(timeout=self.timeout_sec, headers=self._headers) as client:
                prem_resp = client.get("https://fapi.binance.com/fapi/v1/premiumIndex")
                prem_resp.raise_for_status()
                prem_list = prem_resp.json()

                tick_resp = client.get("https://fapi.binance.com/fapi/v1/ticker/24hr")
                tick_resp.raise_for_status()
                tick_map = {
                    str(item.get("symbol", "")): item
                    for item in tick_resp.json()
                    if isinstance(item, dict)
                }

                # Fetch Open Interest concurrently for our 12 allowlisted symbols
                oi_map: Dict[str, float] = {}

                def _get_oi(sym: str) -> Tuple[str, float]:
                    try:
                        r = client.get(
                            "https://fapi.binance.com/fapi/v1/openInterest",
                            params={"symbol": sym},
                            timeout=4.5,
                        )
                        if r.status_code == 200:
                            return sym, safe_float(r.json().get("openInterest"), 0.0)
                    except Exception:
                        pass
                    return sym, 0.0

                with ThreadPoolExecutor(max_workers=6) as pool:
                    for sym, oi_qty in pool.map(_get_oi, ALL_SYMBOLS):
                        oi_map[sym] = oi_qty

            prem_map = {
                str(item.get("symbol", "")): item
                for item in prem_list
                if isinstance(item, dict)
            }
            now_ms = int(time.time() * 1000)

            for spec in SUPPORTED_PAIRS:
                sym = spec["symbol"]
                p = prem_map.get(sym)
                if not p:
                    continue
                t = tick_map.get(sym, {})
                mark = safe_float(p.get("markPrice"), 0.0)
                idx = safe_float(p.get("indexPrice"), mark)
                if mark <= 0.0:
                    mark = idx
                if mark <= 0.0:
                    continue
                rate = safe_float(p.get("lastFundingRate"), 0.0)
                next_ms = safe_int(p.get("nextFundingTime"), compute_next_8h_settlement_ms(now_ms))
                basis_pct = ((mark - idx) / idx * 100.0) if idx > 0 else 0.0
                vol_usd = safe_float(t.get("quoteVolume"), 0.0)
                oi_usd = oi_map.get(sym, 0.0) * mark
                chg_pct = safe_float(t.get("priceChangePercent"), 0.0)

                result[sym] = {
                    "exchange": "binance",
                    "available": True,
                    "funding_rate": rate,
                    "funding_rate_pct": round(rate * 100.0, 5),
                    "funding_rate_bps": round(rate * 10000.0, 3),
                    "apy_pct": round(compute_annualized_apy(rate, 8.0), 2),
                    "interval_hours": 8.0,
                    "mark_price": mark,
                    "index_price": idx,
                    "basis_pct": round(basis_pct, 4),
                    "volume_24h_usd": round(vol_usd, 2),
                    "oi_usd": round(oi_usd, 2),
                    "change_24h_pct": round(chg_pct, 2),
                    "next_funding_ms": next_ms,
                    "countdown_sec": max(0, int((next_ms - now_ms) / 1000)),
                    "next_funding_ict": format_ict_time(next_ms),
                }

            latency_ms = int((time.monotonic() - t0) * 1000)
            return result, {
                "status": "online" if result else "degraded",
                "pairs": len(result),
                "latency_ms": latency_ms,
                "error": None if result else "Empty Binance payload",
            }
        except Exception as exc:
            return {}, {
                "status": "offline",
                "pairs": 0,
                "latency_ms": int((time.monotonic() - t0) * 1000),
                "error": f"Binance unavailable ({type(exc).__name__})",
            }

    def _fetch_bybit_live(self) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
        t0 = time.monotonic()
        result: Dict[str, Dict[str, Any]] = {}
        try:
            with httpx.Client(timeout=self.timeout_sec, headers=self._headers) as client:
                resp = client.get(
                    "https://api.bybit.com/v5/market/tickers",
                    params={"category": "linear"},
                )
                resp.raise_for_status()
                payload = resp.json()

            rows = payload.get("result", {}).get("list", [])
            by_sym = {
                str(item.get("symbol", "")): item
                for item in rows
                if isinstance(item, dict)
            }
            now_ms = int(time.time() * 1000)

            for spec in SUPPORTED_PAIRS:
                sym = spec["symbol"]
                item = by_sym.get(sym)
                if not item:
                    continue
                mark = safe_float(item.get("markPrice"), safe_float(item.get("lastPrice"), 0.0))
                idx = safe_float(item.get("indexPrice"), mark)
                if mark <= 0.0:
                    mark = idx
                if mark <= 0.0:
                    continue
                rate = safe_float(item.get("fundingRate"), 0.0)
                interval_h = safe_float(item.get("fundingIntervalHour"), 8.0)
                if interval_h <= 0:
                    interval_h = 8.0
                next_ms = safe_int(item.get("nextFundingTime"), compute_next_8h_settlement_ms(now_ms))
                basis_pct = ((mark - idx) / idx * 100.0) if idx > 0 else 0.0
                vol_usd = safe_float(item.get("turnover24h"), 0.0)
                oi_usd = safe_float(item.get("openInterestValue"), 0.0)
                chg_pct = safe_float(item.get("price24hPcnt"), 0.0) * 100.0

                result[sym] = {
                    "exchange": "bybit",
                    "available": True,
                    "funding_rate": rate,
                    "funding_rate_pct": round(rate * 100.0, 5),
                    "funding_rate_bps": round(rate * 10000.0, 3),
                    "apy_pct": round(compute_annualized_apy(rate, interval_h), 2),
                    "interval_hours": interval_h,
                    "mark_price": mark,
                    "index_price": idx,
                    "basis_pct": round(basis_pct, 4),
                    "volume_24h_usd": round(vol_usd, 2),
                    "oi_usd": round(oi_usd, 2),
                    "change_24h_pct": round(chg_pct, 2),
                    "next_funding_ms": next_ms,
                    "countdown_sec": max(0, int((next_ms - now_ms) / 1000)),
                    "next_funding_ict": format_ict_time(next_ms),
                }

            latency_ms = int((time.monotonic() - t0) * 1000)
            return result, {
                "status": "online" if result else "degraded",
                "pairs": len(result),
                "latency_ms": latency_ms,
                "error": None if result else "Empty Bybit payload",
            }
        except Exception as exc:
            return {}, {
                "status": "offline",
                "pairs": 0,
                "latency_ms": int((time.monotonic() - t0) * 1000),
                "error": f"Bybit unavailable ({type(exc).__name__})",
            }

    def _fetch_okx_live(self) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
        t0 = time.monotonic()
        result: Dict[str, Dict[str, Any]] = {}
        try:
            with httpx.Client(timeout=self.timeout_sec, headers=self._headers) as client:
                tick_resp = client.get(
                    "https://www.okx.com/api/v5/market/tickers",
                    params={"instType": "SWAP"},
                )
                tick_resp.raise_for_status()
                tick_map = {
                    str(item.get("instId", "")): item
                    for item in tick_resp.json().get("data", [])
                    if isinstance(item, dict)
                }

                oi_resp = client.get(
                    "https://www.okx.com/api/v5/public/open-interest",
                    params={"instType": "SWAP"},
                )
                oi_map: Dict[str, float] = {}
                if oi_resp.status_code == 200:
                    for item in oi_resp.json().get("data", []):
                        if isinstance(item, dict):
                            oi_map[str(item.get("instId", ""))] = safe_float(item.get("oiUsd"), 0.0)

                idx_map: Dict[str, float] = {}
                try:
                    idx_resp = client.get(
                        "https://www.okx.com/api/v5/market/index-tickers",
                        params={"quoteCcy": "USDT"},
                        timeout=5.0,
                    )
                    if idx_resp.status_code == 200:
                        for item in idx_resp.json().get("data", []):
                            if isinstance(item, dict):
                                idx_map[str(item.get("instId", ""))] = safe_float(item.get("idxPx"), 0.0)
                except Exception:
                    pass

                # Fetch funding rates concurrently for the 12 allowlisted SWAPs (4 workers avoids OKX 20/2s burst limit)
                fr_map: Dict[str, Dict[str, Any]] = {}

                def _get_fr(spec: Dict[str, Any]) -> Tuple[str, Optional[Dict[str, Any]]]:
                    for attempt in range(2):
                        try:
                            r = client.get(
                                "https://www.okx.com/api/v5/public/funding-rate",
                                params={"instId": spec["okx_id"]},
                                timeout=6.0,
                            )
                            if r.status_code == 200:
                                data = r.json().get("data", [])
                                if data and isinstance(data[0], dict):
                                    return spec["symbol"], data[0]
                            if r.status_code == 429 and attempt == 0:
                                time.sleep(0.35)
                                continue
                        except Exception:
                            if attempt == 0:
                                time.sleep(0.2)
                                continue
                    return spec["symbol"], None

                with ThreadPoolExecutor(max_workers=4) as pool:
                    for sym, fr_item in pool.map(_get_fr, SUPPORTED_PAIRS):
                        if fr_item is not None:
                            fr_map[sym] = fr_item

            now_ms = int(time.time() * 1000)

            for spec in SUPPORTED_PAIRS:
                sym = spec["symbol"]
                fr_item = fr_map.get(sym)
                t_item = tick_map.get(spec["okx_id"])
                if not fr_item or not t_item:
                    continue

                mark = safe_float(t_item.get("last"), 0.0)
                open24 = safe_float(t_item.get("open24h"), mark)
                idx = idx_map.get(spec["okx_index"], 0.0)
                if mark <= 0.0:
                    mark = idx
                if mark <= 0.0:
                    continue
                premium = safe_float(fr_item.get("premium"), 0.0)
                if idx <= 0 and mark > 0:
                    idx = mark / (1.0 + premium) if abs(premium) < 0.25 else mark

                rate = safe_float(fr_item.get("fundingRate"), 0.0)
                funding_time_ms = safe_int(fr_item.get("fundingTime"), 0)
                next_funding_ms = safe_int(fr_item.get("nextFundingTime"), 0)
                # OKX fundingTime is the upcoming settlement timestamp for the current period
                upcoming_ms = funding_time_ms if funding_time_ms > now_ms else (
                    next_funding_ms if next_funding_ms > now_ms else compute_next_8h_settlement_ms(now_ms)
                )
                interval_h = 8.0
                if next_funding_ms > funding_time_ms > 0:
                    diff_h = round((next_funding_ms - funding_time_ms) / 3_600_000.0, 2)
                    if 1.0 <= diff_h <= 24.0:
                        interval_h = diff_h

                basis_pct = ((mark - idx) / idx * 100.0) if idx > 0 else (premium * 100.0)
                vol_ccy = safe_float(t_item.get("volCcy24h"), 0.0)
                vol_usd = vol_ccy * mark
                oi_usd = oi_map.get(spec["okx_id"], 0.0)
                chg_pct = ((mark - open24) / open24 * 100.0) if open24 > 0 else 0.0

                result[sym] = {
                    "exchange": "okx",
                    "available": True,
                    "funding_rate": rate,
                    "funding_rate_pct": round(rate * 100.0, 5),
                    "funding_rate_bps": round(rate * 10000.0, 3),
                    "apy_pct": round(compute_annualized_apy(rate, interval_h), 2),
                    "interval_hours": interval_h,
                    "mark_price": mark,
                    "index_price": idx,
                    "basis_pct": round(basis_pct, 4),
                    "volume_24h_usd": round(vol_usd, 2),
                    "oi_usd": round(oi_usd, 2),
                    "change_24h_pct": round(chg_pct, 2),
                    "next_funding_ms": upcoming_ms,
                    "countdown_sec": max(0, int((upcoming_ms - now_ms) / 1000)),
                    "next_funding_ict": format_ict_time(upcoming_ms),
                }

            latency_ms = int((time.monotonic() - t0) * 1000)
            return result, {
                "status": "online" if result else "degraded",
                "pairs": len(result),
                "latency_ms": latency_ms,
                "error": None if result else "Empty OKX payload",
            }
        except Exception as exc:
            return {}, {
                "status": "offline",
                "pairs": 0,
                "latency_ms": int((time.monotonic() - t0) * 1000),
                "error": f"OKX unavailable ({type(exc).__name__})",
            }

    # ------------------------------------------------------------------
    # 7d / 30d Stability Score (Cached 5 min)
    # ------------------------------------------------------------------
    def _get_stability_for_symbol(
        self, symbol: str, force_offline: bool = False
    ) -> Dict[str, float]:
        sym = normalize_symbol(symbol)
        now = time.monotonic()
        if not force_offline and not self.prefer_offline:
            with self._lock:
                cached = self._stability_cache.get(sym)
                if cached and (now - cached[0]) < self.history_ttl_sec:
                    return dict(cached[1])

        if force_offline or self.prefer_offline:
            hist = generate_offline_funding_history(sym, days=30)
            return compute_stability_metrics([safe_float(x["fundingRate"]) for x in hist])

        try:
            with httpx.Client(timeout=self.timeout_sec, headers=self._headers) as client:
                r = client.get(
                    "https://fapi.binance.com/fapi/v1/fundingRate",
                    params={"symbol": sym, "limit": 90},
                )
                r.raise_for_status()
                items = r.json()
            rates = [safe_float(x.get("fundingRate")) for x in items if isinstance(x, dict)]
            if rates:
                metrics = compute_stability_metrics(rates)
                with self._lock:
                    self._stability_cache[sym] = (now, metrics)
                return dict(metrics)
        except Exception:
            pass

        hist = generate_offline_funding_history(sym, days=30)
        return compute_stability_metrics([safe_float(x["fundingRate"]) for x in hist])

    def _build_offline_scanner_payload(self, reason: str = "offline_mode") -> Dict[str, Any]:
        now_ms = int(time.time() * 1000)
        next_ms = compute_next_8h_settlement_ms(now_ms)
        countdown = max(0, int((next_ms - now_ms) / 1000))
        next_ict = format_ict_time(next_ms)

        rows: List[Dict[str, Any]] = []
        for idx, spec in enumerate(SUPPORTED_PAIRS):
            sym = spec["symbol"]
            base_rate = float(spec["fallback_rate_8h"])
            price = float(spec["fallback_price"])
            oi = float(spec["fallback_oi_usd"])
            vol = float(spec["fallback_vol_usd"])

            ex_offsets = {
                "binance": 0.0,
                "bybit": 0.000018 if idx % 2 == 0 else -0.000014,
                "okx": -0.000011 if idx % 3 == 0 else 0.000024,
            }
            ex_data: Dict[str, Dict[str, Any]] = {}
            for ex in EXCHANGES:
                r = base_rate + ex_offsets[ex]
                mark = price * (1.0 + r * 2.5)
                basis = ((mark - price) / price) * 100.0
                ex_data[ex] = {
                    "exchange": ex,
                    "available": True,
                    "funding_rate": round(r, 8),
                    "funding_rate_pct": round(r * 100.0, 5),
                    "funding_rate_bps": round(r * 10000.0, 3),
                    "apy_pct": round(compute_annualized_apy(r, 8.0), 2),
                    "interval_hours": 8.0,
                    "mark_price": round(mark, spec["decimals"] + 2 if mark < 10 else spec["decimals"]),
                    "index_price": price,
                    "basis_pct": round(basis, 4),
                    "volume_24h_usd": round(vol * (0.45 if ex == "binance" else 0.32 if ex == "bybit" else 0.23), 2),
                    "oi_usd": round(oi * (0.48 if ex == "binance" else 0.30 if ex == "bybit" else 0.22), 2),
                    "change_24h_pct": round(((idx % 5) - 2) * 1.15, 2),
                    "next_funding_ms": next_ms,
                    "countdown_sec": countdown,
                    "next_funding_ict": next_ict,
                }

            hist = generate_offline_funding_history(sym, days=30)
            stability = compute_stability_metrics([safe_float(x["fundingRate"]) for x in hist])
            rows.append(self._assemble_pair_row(spec, ex_data, stability))

        rows.sort(key=lambda r: r["best_apy_pct"], reverse=True)
        return self._finalize_scanner_response(
            rows=rows,
            exchange_health={
                ex: {"status": "offline_fallback", "pairs": len(rows), "latency_ms": 0, "error": reason}
                for ex in EXCHANGES
            },
            data_mode="offline_fallback",
            cache_hit=False,
        )

    def _assemble_pair_row(
        self,
        spec: Dict[str, Any],
        ex_data: Dict[str, Dict[str, Any]],
        stability: Dict[str, float],
    ) -> Dict[str, Any]:
        avail = [v for v in ex_data.values() if v.get("available")]
        if not avail:
            # Should not happen unless all exchanges missing for this symbol
            best_ex, worst_ex = "binance", "binance"
            best_rate = worst_rate = 0.0
            best_apy = worst_apy = 0.0
            avg_rate = avg_apy = 0.0
            mark = spec["fallback_price"]
            idx_px = spec["fallback_price"]
            basis_pct = 0.0
            total_vol = 0.0
            total_oi = 0.0
            chg_24h = 0.0
            next_ms = compute_next_8h_settlement_ms()
            countdown = max(0, int((next_ms - int(time.time() * 1000)) / 1000))
            next_ict = format_ict_time(next_ms)
        else:
            best_entry = max(avail, key=lambda x: x["apy_pct"])
            worst_entry = min(avail, key=lambda x: x["apy_pct"])
            best_ex = best_entry["exchange"]
            worst_ex = worst_entry["exchange"]
            best_rate = float(best_entry["funding_rate"])
            worst_rate = float(worst_entry["funding_rate"])
            best_apy = float(best_entry["apy_pct"])
            worst_apy = float(worst_entry["apy_pct"])
            avg_rate = sum(float(x["funding_rate"]) for x in avail) / len(avail)
            avg_apy = sum(float(x["apy_pct"]) for x in avail) / len(avail)

            ref = ex_data.get("binance") if ex_data.get("binance", {}).get("available") else avail[0]
            mark = float(ref["mark_price"])
            idx_px = float(ref["index_price"])
            basis_pct = float(ref["basis_pct"])
            total_vol = sum(float(x["volume_24h_usd"]) for x in avail)
            total_oi = sum(float(x["oi_usd"]) for x in avail)
            chg_24h = float(ref["change_24h_pct"])
            next_ms = int(ref["next_funding_ms"])
            countdown = int(ref["countdown_sec"])
            next_ict = str(ref["next_funding_ict"])

        spread_bps = round((best_rate - worst_rate) * 10000.0, 3)
        spread_apy = round(best_apy - worst_apy, 2)

        if best_apy < 0.0:
            signal = "NEGATIVE_WARN"
        elif best_apy >= 8.0 and stability["stability_score"] >= 55.0:
            signal = "HARVEST"
        else:
            signal = "NEUTRAL"

        # Fill missing exchanges cleanly with available=False
        normalized_ex: Dict[str, Dict[str, Any]] = {}
        for ex in EXCHANGES:
            if ex in ex_data and ex_data[ex].get("available"):
                normalized_ex[ex] = ex_data[ex]
            else:
                normalized_ex[ex] = {
                    "exchange": ex,
                    "available": False,
                    "funding_rate": None,
                    "funding_rate_pct": None,
                    "funding_rate_bps": None,
                    "apy_pct": None,
                    "interval_hours": 8.0,
                    "mark_price": None,
                    "index_price": None,
                    "basis_pct": None,
                    "volume_24h_usd": 0.0,
                    "oi_usd": 0.0,
                    "change_24h_pct": None,
                    "next_funding_ms": next_ms,
                    "countdown_sec": countdown,
                    "next_funding_ict": next_ict,
                }

        return {
            "symbol": spec["symbol"],
            "base": spec["base"],
            "name": spec["name"],
            "decimals": spec["decimals"],
            "mark_price": round(mark, spec["decimals"] + 2 if mark < 10 else spec["decimals"]),
            "index_price": round(idx_px, spec["decimals"] + 2 if idx_px < 10 else spec["decimals"]),
            "basis_pct": round(basis_pct, 4),
            "change_24h_pct": round(chg_24h, 2),
            "total_volume_24h_usd": round(total_vol, 2),
            "total_oi_usd": round(total_oi, 2),
            "exchanges": normalized_ex,
            "best_exchange": best_ex,
            "best_funding_rate": round(best_rate, 8),
            "best_funding_rate_pct": round(best_rate * 100.0, 5),
            "best_apy_pct": round(best_apy, 2),
            "worst_exchange": worst_ex,
            "worst_funding_rate": round(worst_rate, 8),
            "worst_apy_pct": round(worst_apy, 2),
            "avg_rate": round(avg_rate, 8),
            "avg_apy_pct": round(avg_apy, 2),
            "exchange_spread_bps": spread_bps,
            "exchange_spread_apy_pct": spread_apy,
            "avg_7d_rate": stability["avg_7d_rate"],
            "avg_7d_apy": stability["avg_7d_apy"],
            "avg_30d_rate": stability["avg_30d_rate"],
            "avg_30d_apy": stability["avg_30d_apy"],
            "positive_30d_pct": stability["positive_30d_pct"],
            "stability_score": stability["stability_score"],
            "next_funding_ms": next_ms,
            "countdown_sec": countdown,
            "next_funding_ict": next_ict,
            "signal": signal,
        }

    def _finalize_scanner_response(
        self,
        rows: List[Dict[str, Any]],
        exchange_health: Dict[str, Any],
        data_mode: str,
        cache_hit: bool,
    ) -> Dict[str, Any]:
        now_ms = int(time.time() * 1000)
        best_row = max(rows, key=lambda r: r["best_apy_pct"]) if rows else None
        max_spread_row = max(rows, key=lambda r: r["exchange_spread_apy_pct"]) if rows else None
        positive_pairs = sum(1 for r in rows if r["best_apy_pct"] > 0)
        avg_market_apy = (
            round(sum(r["avg_apy_pct"] for r in rows) / len(rows), 2) if rows else 0.0
        )
        next_ms = best_row["next_funding_ms"] if best_row else compute_next_8h_settlement_ms(now_ms)

        return {
            "data_mode": data_mode,
            "cache_hit": cache_hit,
            "cache_ttl_sec": int(self.scanner_ttl_sec),
            "updated_at": datetime.now(THAILAND_TZ).strftime("%Y-%m-%d %H:%M:%S ICT"),
            "updated_ts_ms": now_ms,
            "next_funding_ms": next_ms,
            "next_funding_ict": format_ict_time(next_ms),
            "countdown_sec": max(0, int((next_ms - now_ms) / 1000)),
            "exchange_health": exchange_health,
            "summary": {
                "pair_count": len(rows),
                "positive_pairs": positive_pairs,
                "negative_pairs": len(rows) - positive_pairs,
                "avg_market_apy_pct": avg_market_apy,
                "top_yield_symbol": best_row["symbol"] if best_row else "BTCUSDT",
                "top_yield_exchange": best_row["best_exchange"] if best_row else "binance",
                "top_yield_apy_pct": best_row["best_apy_pct"] if best_row else 0.0,
                "top_spread_symbol": max_spread_row["symbol"] if max_spread_row else "BTCUSDT",
                "top_spread_apy_pct": max_spread_row["exchange_spread_apy_pct"] if max_spread_row else 0.0,
                "online_exchanges": sum(
                    1 for h in exchange_health.values() if h.get("status") == "online"
                ),
            },
            "pairs": rows,
        }

    # ------------------------------------------------------------------
    # Public Scanner API
    # ------------------------------------------------------------------
    def get_live_scanner(
        self,
        force_refresh: bool = False,
        force_offline: bool = False,
    ) -> Dict[str, Any]:
        if force_offline or self.prefer_offline:
            return self._build_offline_scanner_payload(reason="offline_mode")

        now = time.monotonic()
        if not force_refresh:
            with self._lock:
                if self._scanner_cache is not None:
                    cached_ts, cached_data = self._scanner_cache
                    now_ms = int(time.time() * 1000)
                    next_ms = int(cached_data.get("next_funding_ms", 0))
                    if (now - cached_ts) < self.scanner_ttl_sec and (next_ms <= 0 or now_ms < next_ms):
                        # Update countdown dynamically on cache hit
                        out = dict(cached_data)
                        out["cache_hit"] = True
                        out["countdown_sec"] = max(
                            0, int((next_ms - now_ms) / 1000)
                        )
                        return out

        # Concurrently query Binance, Bybit, OKX + 30d stability stats
        ex_results: Dict[str, Dict[str, Dict[str, Any]]] = {}
        ex_health: Dict[str, Dict[str, Any]] = {}
        stability_map: Dict[str, Dict[str, float]] = {}

        with ThreadPoolExecutor(max_workers=10) as pool:
            f_bin = pool.submit(self._fetch_binance_live)
            f_byb = pool.submit(self._fetch_bybit_live)
            f_okx = pool.submit(self._fetch_okx_live)
            f_stab = {
                sym: pool.submit(self._get_stability_for_symbol, sym, False)
                for sym in ALL_SYMBOLS
            }

            ex_results["binance"], ex_health["binance"] = f_bin.result()
            ex_results["bybit"], ex_health["bybit"] = f_byb.result()
            ex_results["okx"], ex_health["okx"] = f_okx.result()

            for sym, fut in f_stab.items():
                try:
                    stability_map[sym] = fut.result()
                except Exception:
                    stability_map[sym] = compute_stability_metrics([])

        online_count = sum(1 for h in ex_health.values() if h.get("status") == "online")
        if online_count == 0:
            return self._build_offline_scanner_payload(reason="all_exchanges_unreachable")

        rows: List[Dict[str, Any]] = []
        for spec in SUPPORTED_PAIRS:
            sym = spec["symbol"]
            per_ex: Dict[str, Dict[str, Any]] = {}
            for ex in EXCHANGES:
                if sym in ex_results.get(ex, {}):
                    per_ex[ex] = ex_results[ex][sym]
            rows.append(self._assemble_pair_row(spec, per_ex, stability_map[sym]))

        rows.sort(key=lambda r: r["best_apy_pct"], reverse=True)
        mode = "live" if online_count == len(EXCHANGES) else "live_partial"
        payload = self._finalize_scanner_response(
            rows=rows,
            exchange_health=ex_health,
            data_mode=mode,
            cache_hit=False,
        )
        with self._lock:
            self._scanner_cache = (time.monotonic(), payload)
        return payload

    def get_pair_snapshot(
        self, symbol: str, force_offline: bool = False
    ) -> Dict[str, Any]:
        sym = normalize_symbol(symbol)
        scanner = self.get_live_scanner(force_offline=force_offline)
        for row in scanner["pairs"]:
            if row["symbol"] == sym:
                return row
        raise ValueError(f"Symbol {sym} not found in scanner.")

    # ------------------------------------------------------------------
    # Historical Funding + Spot Klines for 180-Day Backtester
    # ------------------------------------------------------------------
    def fetch_historical_funding(
        self,
        symbol: str,
        days: int = 180,
        force_offline: bool = False,
    ) -> Tuple[List[Dict[str, Any]], str]:
        """
        Fetch up to `days * 3` (max 540 for 180d) real 8-hour funding settlements
        from Binance Futures `/fapi/v1/fundingRate` with safe pagination & cache.
        """
        sym = normalize_symbol(symbol)
        clamped_days = max(30, min(int(days), 180))
        target_count = clamped_days * 3

        if force_offline or self.prefer_offline:
            return generate_offline_funding_history(sym, days=clamped_days), "offline_fallback"

        cache_key = (sym, clamped_days)
        now = time.monotonic()
        with self._lock:
            cached = self._funding_hist_cache.get(cache_key)
            if cached and (now - cached[0]) < self.history_ttl_sec:
                return list(cached[1]), cached[2]

        try:
            now_ms = int(time.time() * 1000)
            start_ms = now_ms - (clamped_days + 1) * 86400 * 1000
            records: List[Dict[str, Any]] = []
            cursor_start = start_ms

            with httpx.Client(timeout=10.0, headers=self._headers) as client:
                for _ in range(3):
                    resp = client.get(
                        "https://fapi.binance.com/fapi/v1/fundingRate",
                        params={
                            "symbol": sym,
                            "startTime": cursor_start,
                            "limit": 1000,
                        },
                    )
                    resp.raise_for_status()
                    batch = resp.json()
                    if not isinstance(batch, list) or not batch:
                        break
                    for item in batch:
                        if not isinstance(item, dict):
                            continue
                        ts = safe_int(item.get("fundingTime"), 0)
                        rate = safe_float(item.get("fundingRate"), 0.0)
                        mp = safe_float(item.get("markPrice"), 0.0)
                        if ts > 0:
                            records.append(
                                {
                                    "symbol": sym,
                                    "fundingTime": ts,
                                    "fundingRate": rate,
                                    "markPrice": mp,
                                }
                            )
                    last_ts = safe_int(batch[-1].get("fundingTime"), 0)
                    if len(batch) < 1000 or last_ts <= cursor_start or len(records) >= target_count:
                        break
                    cursor_start = last_ts + 1

            # Deduplicate & sort chronologically
            by_ts = {r["fundingTime"]: r for r in records}
            ordered = [by_ts[k] for k in sorted(by_ts.keys())]
            if len(ordered) > target_count:
                ordered = ordered[-target_count:]

            if len(ordered) >= 15:
                with self._lock:
                    self._funding_hist_cache[cache_key] = (now, ordered, "binance_live")
                return list(ordered), "binance_live"
        except Exception:
            pass

        fallback = generate_offline_funding_history(sym, days=clamped_days)
        return fallback, "offline_fallback"

    def fetch_spot_klines_8h(
        self,
        symbol: str,
        start_ms: int,
        days: int = 180,
        force_offline: bool = False,
        funding_records: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[Dict[int, float], str]:
        """
        Fetch real Binance Spot 8-hour klines (`/api/v3/klines?interval=8h`)
        so Buy & Hold Spot comparison uses exact real historical Spot prices.
        """
        sym = normalize_symbol(symbol)
        clamped_days = max(30, min(int(days), 180))

        if force_offline or self.prefer_offline:
            recs = funding_records or generate_offline_funding_history(sym, days=clamped_days)
            return generate_offline_spot_klines(sym, recs), "offline_fallback"

        cache_key = (sym, clamped_days)
        now = time.monotonic()
        with self._lock:
            cached = self._spot_klines_cache.get(cache_key)
            if cached and (now - cached[0]) < self.history_ttl_sec:
                return dict(cached[1]), cached[2]

        try:
            klines_map: Dict[int, float] = {}
            with httpx.Client(timeout=10.0, headers=self._headers) as client:
                resp = client.get(
                    "https://api.binance.com/api/v3/klines",
                    params={
                        "symbol": sym,
                        "interval": "8h",
                        "startTime": max(0, int(start_ms) - 8 * 3600 * 1000),
                        "limit": 1000,
                    },
                )
                resp.raise_for_status()
                raw = resp.json()
                if isinstance(raw, list):
                    eight_h_ms = 8 * 3600 * 1000
                    for candle in raw:
                        if isinstance(candle, list) and len(candle) >= 5:
                            open_ts = safe_int(candle[0], 0)
                            close_px = safe_float(candle[4], 0.0)
                            if open_ts > 0 and close_px > 0:
                                # Key candle close price by its exact 8h close boundary (zero lookahead)
                                klines_map[open_ts + eight_h_ms] = close_px

            if len(klines_map) >= 15:
                with self._lock:
                    self._spot_klines_cache[cache_key] = (now, klines_map, "binance_spot_live")
                return dict(klines_map), "binance_spot_live"
        except Exception:
            pass

        recs = funding_records or generate_offline_funding_history(sym, days=clamped_days)
        return generate_offline_spot_klines(sym, recs), "offline_fallback"
