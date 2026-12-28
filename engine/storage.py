"""
StupidBot Funding Harvest v1.1.0 — Frozen-Safe SQLite Storage, Paper Portfolio,
Alert Watchlist, Secure Webhook Test, and Formula-Safe CSV/JSON Export.

Path Resolution Policy (Frozen-Safe from Day 1):
  - Read-only bundled assets (`static/`, `brand/`):
      `Path(sys._MEIPASS)` when frozen, else repository root.
  - Writable runtime files (`data/funding_harvest.db`):
      `Path(sys.executable).resolve().parent` when frozen, else repository root.
"""

from __future__ import annotations

from contextlib import contextmanager
import csv
import io
import json
import math
import re
import sqlite3
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from engine.exchange_client import (
    THAILAND_TZ,
    normalize_exchange,
    normalize_symbol,
)

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")

_DISCORD_WEBHOOK_RE = re.compile(
    r"^https://(?:ptb\.|canary\.)?(?:discord\.com|discordapp\.com)/api/(?:v\d+/)?webhooks/\d{15,22}/[A-Za-z0-9_\-]{30,120}/?$"
)
_TELEGRAM_TOKEN_RE = re.compile(r"^\d{6,14}:[A-Za-z0-9_\-]{20,64}$")
_TELEGRAM_CHAT_RE = re.compile(r"^-?\d{4,20}$|^@[A-Za-z0-9_]{4,40}$")

# Patterns scrubbed from any outgoing error string to prevent credential/URL leakage
_SCRUB_PATTERNS = (
    re.compile(r"https?://[^\s'\"<>]+", re.IGNORECASE),
    re.compile(r"\b\d{6,14}:[A-Za-z0-9_\-]{16,80}\b"),
    re.compile(r"bot\d{6,14}:[A-Za-z0-9_\-]+", re.IGNORECASE),
    re.compile(r"webhooks/\d+/[A-Za-z0-9_\-]+", re.IGNORECASE),
    re.compile(r"(?:token|secret|key|auth)[=:\s]+[^\s,;\"']+", re.IGNORECASE),
)


def resolve_app_paths(
    frozen: Optional[bool] = None,
    meipass: Optional[str | Path] = None,
    executable: Optional[str | Path] = None,
) -> Tuple[Path, Path]:
    """
    Resolve `(bundle_dir, runtime_dir)` safely for both Python source execution
    and PyInstaller standalone `.exe` execution.
    """
    is_frozen = bool(getattr(sys, "frozen", False)) if frozen is None else bool(frozen)
    if is_frozen:
        mp = meipass if meipass is not None else getattr(sys, "_MEIPASS", None)
        exe = executable if executable is not None else sys.executable
        runtime_dir = Path(exe).resolve().parent
        bundle_dir = Path(mp).resolve() if mp else runtime_dir
        return bundle_dir, runtime_dir

    repo_root = Path(__file__).resolve().parent.parent
    return repo_root, repo_root


BUNDLE_DIR, RUNTIME_DIR = resolve_app_paths()
STATIC_DIR = BUNDLE_DIR / "static"
BRAND_DIR = BUNDLE_DIR / "brand"
DEFAULT_DB_PATH = RUNTIME_DIR / "data" / "funding_harvest.db"


def sanitize_csv_cell(value: Any) -> str:
    """
    Neutralize CSV / Excel formula injection by prefixing dangerous leading
    characters (`=`, `+`, `-`, `@`, `\\t`, `\\r`) with a single quote `'`.
    """
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if not math.isfinite(float(value)):
            return "0"
        return str(value)
    text = str(value)
    stripped = text.lstrip(" ")
    if stripped and stripped[0] in _FORMULA_PREFIXES:
        return "'" + text
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def mask_secret(value: str, visible_prefix: int = 8, visible_suffix: int = 4) -> str:
    """Mask webhook URLs / bot tokens so raw secrets are never returned to the browser."""
    raw = (value or "").strip()
    if not raw:
        return ""
    if raw.startswith("https://") and "/webhooks/" in raw:
        parsed = urlparse(raw)
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 3:
            wh_id = parts[-2]
            tok = parts[-1]
            masked_tok = (tok[:4] + "****" + tok[-3:]) if len(tok) > 10 else "****"
            return f"https://{parsed.netloc}/api/webhooks/{wh_id[:6]}.../{masked_tok}"
        return f"https://{parsed.netloc}/api/webhooks/****"
    if len(raw) <= visible_prefix + visible_suffix:
        return "****"
    return f"{raw[:visible_prefix]}****{raw[-visible_suffix:]}"


def scrub_sensitive_text(message: str) -> str:
    """Scrub URLs, tokens, and secrets from exception messages before returning to callers."""
    cleaned = str(message or "")
    for pat in _SCRUB_PATTERNS:
        cleaned = pat.sub("[REDACTED]", cleaned)
    return cleaned[:240]


def validate_webhook_target(
    provider: str,
    webhook_url: str = "",
    telegram_bot_token: str = "",
    telegram_chat_id: str = "",
) -> Tuple[str, str, str, str]:
    """
    Strictly validate webhook provider & destination to block SSRF to local/LAN hosts.
    """
    prov = (provider or "none").strip().lower()
    if prov not in ("none", "discord", "telegram"):
        raise ValueError("Webhook provider must be 'none', 'discord', or 'telegram'.")

    url = (webhook_url or "").strip()
    token = (telegram_bot_token or "").strip()
    chat_id = (telegram_chat_id or "").strip()

    if prov == "discord":
        if not url or not _DISCORD_WEBHOOK_RE.match(url):
            raise ValueError(
                "Invalid Discord webhook URL. Must match https://discord.com/api/webhooks/<id>/<token>."
            )
    elif prov == "telegram":
        if not token or not _TELEGRAM_TOKEN_RE.match(token):
            raise ValueError("Invalid Telegram Bot Token format.")
        if not chat_id or not _TELEGRAM_CHAT_RE.match(chat_id):
            raise ValueError("Invalid Telegram Chat ID (numeric ID or @channel).")

    return prov, url, token, chat_id


class FundingHarvestStorage:
    """Thread-safe SQLite store for Paper Positions, Accrual Ledger, Alerts, & Webhooks."""

    def __init__(self, db_path: Optional[Path | str] = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        """Thread-safe SQLite session that commits/rolls back AND always closes the handle."""
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    yield conn
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self._session() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS paper_positions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    label TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    exchange TEXT NOT NULL,
                    capital_usdt REAL NOT NULL,
                    leverage REAL NOT NULL,
                    spot_allocation_usdt REAL NOT NULL,
                    perp_collateral_usdt REAL NOT NULL,
                    notional_usdt REAL NOT NULL,
                    coin_qty REAL NOT NULL,
                    entry_price REAL NOT NULL,
                    spot_fee_bps REAL NOT NULL,
                    perp_fee_bps REAL NOT NULL,
                    slippage_bps REAL NOT NULL,
                    entry_fee_usdt REAL NOT NULL,
                    accrued_funding_usdt REAL NOT NULL DEFAULT 0.0,
                    settlements_count INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'open',
                    exit_price REAL,
                    exit_fee_usdt REAL NOT NULL DEFAULT 0.0,
                    realized_net_pnl_usdt REAL,
                    notes TEXT NOT NULL DEFAULT '',
                    opened_at TEXT NOT NULL,
                    closed_at TEXT,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_positions_status ON paper_positions(status, id DESC);

                CREATE TABLE IF NOT EXISTS funding_accruals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    position_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    exchange TEXT NOT NULL,
                    funding_rate REAL NOT NULL,
                    payment_usdt REAL NOT NULL,
                    mark_price REAL NOT NULL,
                    settled_at TEXT NOT NULL,
                    FOREIGN KEY(position_id) REFERENCES paper_positions(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_accruals_pos ON funding_accruals(position_id, id DESC);

                CREATE TABLE IF NOT EXISTS alert_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    exchange TEXT NOT NULL,
                    rule_type TEXT NOT NULL,
                    threshold_apy_pct REAL NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    notes TEXT NOT NULL DEFAULT '',
                    last_triggered_at TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_alerts_enabled ON alert_rules(enabled, id DESC);

                CREATE TABLE IF NOT EXISTS webhook_settings (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    provider TEXT NOT NULL DEFAULT 'none',
                    webhook_url TEXT NOT NULL DEFAULT '',
                    telegram_bot_token TEXT NOT NULL DEFAULT '',
                    telegram_chat_id TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _now_ict() -> str:
        return datetime.now(THAILAND_TZ).strftime("%Y-%m-%d %H:%M:%S ICT")

    # ------------------------------------------------------------------
    # Paper Positions CRUD & 8-Hour Funding Accrual
    # ------------------------------------------------------------------
    @staticmethod
    def _position_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        cap = float(row["capital_usdt"])
        accrued = float(row["accrued_funding_usdt"])
        entry_fee = float(row["entry_fee_usdt"])
        exit_fee = float(row["exit_fee_usdt"])
        status = str(row["status"])
        if status == "closed" and row["realized_net_pnl_usdt"] is not None:
            net_pnl = float(row["realized_net_pnl_usdt"])
        else:
            # Mark-to-market unrealized net PnL (accrued funding minus entry fee paid)
            net_pnl = accrued - entry_fee
        roi_pct = (net_pnl / cap * 100.0) if cap > 0 else 0.0

        return {
            "id": int(row["id"]),
            "label": str(row["label"]),
            "symbol": str(row["symbol"]),
            "exchange": str(row["exchange"]),
            "capital_usdt": round(cap, 2),
            "leverage": round(float(row["leverage"]), 2),
            "spot_allocation_usdt": round(float(row["spot_allocation_usdt"]), 2),
            "perp_collateral_usdt": round(float(row["perp_collateral_usdt"]), 2),
            "notional_usdt": round(float(row["notional_usdt"]), 2),
            "coin_qty": round(float(row["coin_qty"]), 6),
            "entry_price": float(row["entry_price"]),
            "spot_fee_bps": round(float(row["spot_fee_bps"]), 2),
            "perp_fee_bps": round(float(row["perp_fee_bps"]), 2),
            "slippage_bps": round(float(row["slippage_bps"]), 2),
            "entry_fee_usdt": round(entry_fee, 4),
            "accrued_funding_usdt": round(accrued, 4),
            "settlements_count": int(row["settlements_count"]),
            "status": status,
            "exit_price": float(row["exit_price"]) if row["exit_price"] is not None else None,
            "exit_fee_usdt": round(exit_fee, 4),
            "net_pnl_usdt": round(net_pnl, 4),
            "net_roi_pct": round(roi_pct, 3),
            "notes": str(row["notes"]),
            "opened_at": str(row["opened_at"]),
            "closed_at": str(row["closed_at"]) if row["closed_at"] else None,
            "updated_at": str(row["updated_at"]),
        }

    def open_position(
        self,
        symbol: str,
        exchange: str,
        capital_usdt: float,
        entry_price: float,
        leverage: float = 1.0,
        spot_fee_bps: float = 10.0,
        perp_fee_bps: float = 5.0,
        slippage_bps: float = 3.0,
        label: str = "",
        notes: str = "",
    ) -> Dict[str, Any]:
        sym = normalize_symbol(symbol)
        ex = normalize_exchange(exchange)
        if capital_usdt <= 0 or entry_price <= 0 or leverage < 1.0 or leverage > 3.0:
            raise ValueError("Invalid position parameters.")

        notional = capital_usdt * (leverage / (leverage + 1.0))
        spot_alloc = notional
        perp_col = capital_usdt - spot_alloc
        coin_qty = notional / entry_price
        one_way_rate = (spot_fee_bps + perp_fee_bps + 2.0 * slippage_bps) / 10000.0
        entry_fee = notional * one_way_rate

        clean_label = (label or "").strip()[:100] or f"{sym} {ex.upper()} {leverage:.1f}x"
        clean_notes = (notes or "").strip()[:400]
        now = self._now_ict()

        with self._session() as conn:
            cur = conn.execute(
                """
                INSERT INTO paper_positions (
                    label, symbol, exchange, capital_usdt, leverage,
                    spot_allocation_usdt, perp_collateral_usdt, notional_usdt, coin_qty,
                    entry_price, spot_fee_bps, perp_fee_bps, slippage_bps, entry_fee_usdt,
                    accrued_funding_usdt, settlements_count, status, notes, opened_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0.0, 0, 'open', ?, ?, ?)
                """,
                (
                    clean_label,
                    sym,
                    ex,
                    capital_usdt,
                    leverage,
                    spot_alloc,
                    perp_col,
                    notional,
                    coin_qty,
                    entry_price,
                    spot_fee_bps,
                    perp_fee_bps,
                    slippage_bps,
                    entry_fee,
                    clean_notes,
                    now,
                    now,
                ),
            )
            pos_id = int(cur.lastrowid)
            row = conn.execute("SELECT * FROM paper_positions WHERE id = ?", (pos_id,)).fetchone()
            return self._position_row_to_dict(row)

    def list_positions(self, status: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 500))
        with self._session() as conn:
            if status in ("open", "closed"):
                rows = conn.execute(
                    "SELECT * FROM paper_positions WHERE status = ? ORDER BY id DESC LIMIT ?",
                    (status, safe_limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM paper_positions ORDER BY CASE WHEN status='open' THEN 0 ELSE 1 END, id DESC LIMIT ?",
                    (safe_limit,),
                ).fetchall()
            return [self._position_row_to_dict(r) for r in rows]

    def get_position(self, position_id: int) -> Optional[Dict[str, Any]]:
        with self._session() as conn:
            row = conn.execute(
                "SELECT * FROM paper_positions WHERE id = ?", (int(position_id),)
            ).fetchone()
            return self._position_row_to_dict(row) if row else None

    def accrue_settlement(
        self,
        position_id: int,
        funding_rate: float,
        mark_price: float,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Accrue one 8-hour simulated funding settlement on an open paper position."""
        if not math.isfinite(funding_rate) or not math.isfinite(mark_price) or mark_price <= 0:
            raise ValueError("funding_rate and mark_price must be finite (mark_price > 0).")
        now = self._now_ict()

        with self._session() as conn:
            row = conn.execute(
                "SELECT * FROM paper_positions WHERE id = ?", (int(position_id),)
            ).fetchone()
            if not row:
                raise KeyError(f"Position {position_id} not found.")
            if str(row["status"]) != "open":
                raise ValueError(f"Position {position_id} is already closed.")

            notional = float(row["notional_usdt"])
            payment = notional * float(funding_rate)
            new_accrued = float(row["accrued_funding_usdt"]) + payment
            new_count = int(row["settlements_count"]) + 1

            conn.execute(
                """
                UPDATE paper_positions
                SET accrued_funding_usdt = ?, settlements_count = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_accrued, new_count, now, int(position_id)),
            )
            cur = conn.execute(
                """
                INSERT INTO funding_accruals (
                    position_id, symbol, exchange, funding_rate, payment_usdt, mark_price, settled_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    int(position_id),
                    str(row["symbol"]),
                    str(row["exchange"]),
                    float(funding_rate),
                    payment,
                    float(mark_price),
                    now,
                ),
            )
            accrual_id = int(cur.lastrowid)
            updated_row = conn.execute(
                "SELECT * FROM paper_positions WHERE id = ?", (int(position_id),)
            ).fetchone()

            accrual_entry = {
                "id": accrual_id,
                "position_id": int(position_id),
                "symbol": str(row["symbol"]),
                "exchange": str(row["exchange"]),
                "funding_rate": round(float(funding_rate), 8),
                "funding_rate_pct": round(float(funding_rate) * 100.0, 5),
                "payment_usdt": round(payment, 4),
                "mark_price": float(mark_price),
                "settled_at": now,
            }
            return self._position_row_to_dict(updated_row), accrual_entry

    def close_position(self, position_id: int, exit_price: float) -> Dict[str, Any]:
        if not math.isfinite(exit_price) or exit_price <= 0:
            raise ValueError("exit_price must be a finite number > 0.")
        now = self._now_ict()

        with self._session() as conn:
            row = conn.execute(
                "SELECT * FROM paper_positions WHERE id = ?", (int(position_id),)
            ).fetchone()
            if not row:
                raise KeyError(f"Position {position_id} not found.")
            if str(row["status"]) != "open":
                raise ValueError(f"Position {position_id} is already closed.")

            notional = float(row["notional_usdt"])
            one_way_rate = (
                float(row["spot_fee_bps"])
                + float(row["perp_fee_bps"])
                + 2.0 * float(row["slippage_bps"])
            ) / 10000.0
            exit_fee = notional * one_way_rate
            realized_net = (
                float(row["accrued_funding_usdt"])
                - float(row["entry_fee_usdt"])
                - exit_fee
            )

            conn.execute(
                """
                UPDATE paper_positions
                SET status = 'closed', exit_price = ?, exit_fee_usdt = ?,
                    realized_net_pnl_usdt = ?, closed_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (float(exit_price), exit_fee, realized_net, now, now, int(position_id)),
            )
            updated = conn.execute(
                "SELECT * FROM paper_positions WHERE id = ?", (int(position_id),)
            ).fetchone()
            return self._position_row_to_dict(updated)

    def delete_position(self, position_id: int) -> bool:
        with self._session() as conn:
            cur = conn.execute(
                "DELETE FROM paper_positions WHERE id = ?", (int(position_id),)
            )
            return cur.rowcount > 0

    def list_accruals(
        self, position_id: Optional[int] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 500))
        with self._session() as conn:
            if position_id is not None:
                rows = conn.execute(
                    "SELECT * FROM funding_accruals WHERE position_id = ? ORDER BY id DESC LIMIT ?",
                    (int(position_id), safe_limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM funding_accruals ORDER BY id DESC LIMIT ?",
                    (safe_limit,),
                ).fetchall()
            return [
                {
                    "id": int(r["id"]),
                    "position_id": int(r["position_id"]),
                    "symbol": str(r["symbol"]),
                    "exchange": str(r["exchange"]),
                    "funding_rate": round(float(r["funding_rate"]), 8),
                    "funding_rate_pct": round(float(r["funding_rate"]) * 100.0, 5),
                    "payment_usdt": round(float(r["payment_usdt"]), 4),
                    "mark_price": float(r["mark_price"]),
                    "settled_at": str(r["settled_at"]),
                }
                for r in rows
            ]

    def get_portfolio_summary(self) -> Dict[str, Any]:
        positions = self.list_positions(limit=500)
        open_pos = [p for p in positions if p["status"] == "open"]
        closed_pos = [p for p in positions if p["status"] == "closed"]

        active_capital = sum(p["capital_usdt"] for p in open_pos)
        active_notional = sum(p["notional_usdt"] for p in open_pos)
        total_accrued = sum(p["accrued_funding_usdt"] for p in positions)
        total_fees = sum(p["entry_fee_usdt"] + p["exit_fee_usdt"] for p in positions)
        total_net_pnl = sum(p["net_pnl_usdt"] for p in positions)
        total_settlements = sum(p["settlements_count"] for p in positions)

        return {
            "open_count": len(open_pos),
            "closed_count": len(closed_pos),
            "total_count": len(positions),
            "active_capital_usdt": round(active_capital, 2),
            "active_notional_usdt": round(active_notional, 2),
            "total_accrued_funding_usdt": round(total_accrued, 4),
            "total_fees_usdt": round(total_fees, 4),
            "total_net_pnl_usdt": round(total_net_pnl, 4),
            "total_settlements": total_settlements,
        }

    # ------------------------------------------------------------------
    # Alert Watchlist CRUD & Live Scanner Evaluation
    # ------------------------------------------------------------------
    @staticmethod
    def _alert_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": int(row["id"]),
            "symbol": str(row["symbol"]),
            "exchange": str(row["exchange"]),
            "rule_type": str(row["rule_type"]),
            "threshold_apy_pct": round(float(row["threshold_apy_pct"]), 2),
            "enabled": bool(row["enabled"]),
            "notes": str(row["notes"]),
            "last_triggered_at": str(row["last_triggered_at"]) if row["last_triggered_at"] else None,
            "created_at": str(row["created_at"]),
        }

    def create_alert(
        self,
        symbol: str,
        exchange: str,
        rule_type: str,
        threshold_apy_pct: float,
        notes: str = "",
    ) -> Dict[str, Any]:
        sym = normalize_symbol(symbol)
        ex_clean = (exchange or "any").strip().lower()
        if ex_clean != "any":
            ex_clean = normalize_exchange(ex_clean)
        if rule_type not in ("high_apy", "negative_funding"):
            raise ValueError("rule_type must be 'high_apy' or 'negative_funding'.")
        if not math.isfinite(threshold_apy_pct):
            raise ValueError("threshold_apy_pct must be finite.")

        now = self._now_ict()
        with self._session() as conn:
            cur = conn.execute(
                """
                INSERT INTO alert_rules (
                    symbol, exchange, rule_type, threshold_apy_pct, enabled, notes, created_at
                )
                VALUES (?, ?, ?, ?, 1, ?, ?)
                """,
                (sym, ex_clean, rule_type, float(threshold_apy_pct), (notes or "").strip()[:300], now),
            )
            aid = int(cur.lastrowid)
            row = conn.execute("SELECT * FROM alert_rules WHERE id = ?", (aid,)).fetchone()
            return self._alert_row_to_dict(row)

    def list_alerts(self) -> List[Dict[str, Any]]:
        with self._session() as conn:
            rows = conn.execute("SELECT * FROM alert_rules ORDER BY id DESC").fetchall()
            return [self._alert_row_to_dict(r) for r in rows]

    def toggle_alert(self, alert_id: int, enabled: bool) -> Optional[Dict[str, Any]]:
        with self._session() as conn:
            cur = conn.execute(
                "UPDATE alert_rules SET enabled = ? WHERE id = ?",
                (1 if enabled else 0, int(alert_id)),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM alert_rules WHERE id = ?", (int(alert_id),)).fetchone()
            return self._alert_row_to_dict(row)

    def delete_alert(self, alert_id: int) -> bool:
        with self._session() as conn:
            cur = conn.execute("DELETE FROM alert_rules WHERE id = ?", (int(alert_id),))
            return cur.rowcount > 0

    def evaluate_alerts(self, scanner_pairs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Evaluate enabled alert rules against current scanner data."""
        by_sym = {p["symbol"]: p for p in scanner_pairs}
        rules = self.list_alerts()
        triggered: List[Dict[str, Any]] = []
        now = self._now_ict()

        for rule in rules:
            if not rule["enabled"]:
                continue
            pair = by_sym.get(rule["symbol"])
            if not pair:
                continue

            if rule["exchange"] == "any":
                current_apy = (
                    pair["best_apy_pct"]
                    if rule["rule_type"] == "high_apy"
                    else pair["worst_apy_pct"]
                )
                matched_ex = (
                    pair["best_exchange"]
                    if rule["rule_type"] == "high_apy"
                    else pair["worst_exchange"]
                )
            else:
                ex_obj = pair["exchanges"].get(rule["exchange"], {})
                if not ex_obj.get("available"):
                    continue
                current_apy = float(ex_obj["apy_pct"])
                matched_ex = rule["exchange"]

            hit = False
            if rule["rule_type"] == "high_apy" and current_apy >= rule["threshold_apy_pct"]:
                hit = True
            elif rule["rule_type"] == "negative_funding" and current_apy <= rule["threshold_apy_pct"]:
                hit = True

            if hit:
                with self._session() as conn:
                    conn.execute(
                        "UPDATE alert_rules SET last_triggered_at = ? WHERE id = ?",
                        (now, rule["id"]),
                    )
                triggered.append(
                    {
                        "alert_id": rule["id"],
                        "symbol": rule["symbol"],
                        "exchange": matched_ex,
                        "rule_type": rule["rule_type"],
                        "threshold_apy_pct": rule["threshold_apy_pct"],
                        "current_apy_pct": round(current_apy, 2),
                        "triggered_at": now,
                    }
                )
        return triggered

    # ------------------------------------------------------------------
    # Optional Discord / Telegram Webhook Config & Masked Safe Test
    # ------------------------------------------------------------------
    def get_webhook_config(self, masked: bool = True) -> Dict[str, Any]:
        with self._session() as conn:
            row = conn.execute("SELECT * FROM webhook_settings WHERE id = 1").fetchone()
            if not row:
                return {
                    "provider": "none",
                    "configured": False,
                    "webhook_url_masked": "",
                    "telegram_token_masked": "",
                    "telegram_chat_id": "",
                    "updated_at": None,
                }
            url = str(row["webhook_url"])
            tok = str(row["telegram_bot_token"])
            chat = str(row["telegram_chat_id"])
            prov = str(row["provider"])
            configured = (prov == "discord" and bool(url)) or (
                prov == "telegram" and bool(tok) and bool(chat)
            )
            base = {
                "provider": prov,
                "configured": configured,
                "webhook_url_masked": mask_secret(url),
                "telegram_token_masked": mask_secret(tok, 6, 4),
                "telegram_chat_id": chat,
                "updated_at": str(row["updated_at"]),
            }
            if not masked:
                base["webhook_url_raw"] = url
                base["telegram_bot_token_raw"] = tok
            return base

    def save_webhook_config(
        self,
        provider: str,
        webhook_url: str = "",
        telegram_bot_token: str = "",
        telegram_chat_id: str = "",
    ) -> Dict[str, Any]:
        # Preserve an already-saved Telegram bot token when updating only chat_id
        effective_token = (telegram_bot_token or "").strip()
        if (provider or "").strip().lower() == "telegram" and not effective_token:
            existing = self.get_webhook_config(masked=False)
            if existing.get("telegram_bot_token_raw"):
                effective_token = str(existing["telegram_bot_token_raw"])

        prov, url, tok, chat = validate_webhook_target(
            provider, webhook_url, effective_token, telegram_chat_id
        )
        now = self._now_ict()
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO webhook_settings (id, provider, webhook_url, telegram_bot_token, telegram_chat_id, updated_at)
                VALUES (1, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    provider = excluded.provider,
                    webhook_url = excluded.webhook_url,
                    telegram_bot_token = excluded.telegram_bot_token,
                    telegram_chat_id = excluded.telegram_chat_id,
                    updated_at = excluded.updated_at
                """,
                (prov, url, tok, chat, now),
            )
        return self.get_webhook_config(masked=True)

    def test_webhook(
        self,
        provider: Optional[str] = None,
        webhook_url: Optional[str] = None,
        telegram_bot_token: Optional[str] = None,
        telegram_chat_id: Optional[str] = None,
        dry_run: bool = False,
    ) -> Dict[str, Any]:
        """
        Test Discord or Telegram alert delivery with strict SSRF validation
        and complete secret/URL scrubbing on any error response.
        """
        saved = self.get_webhook_config(masked=False)
        prov = (provider if provider is not None else saved.get("provider", "none")).strip().lower()
        url = webhook_url if (webhook_url is not None and webhook_url.strip()) else saved.get("webhook_url_raw", "")
        tok = (
            telegram_bot_token
            if (telegram_bot_token is not None and telegram_bot_token.strip())
            else saved.get("telegram_bot_token_raw", "")
        )
        chat = (
            telegram_chat_id
            if (telegram_chat_id is not None and telegram_chat_id.strip())
            else saved.get("telegram_chat_id", "")
        )

        if prov == "none":
            raise ValueError("Please select Discord or Telegram before running a webhook test.")

        prov, url, tok, chat = validate_webhook_target(prov, url, tok, chat)
        msg_text = (
            "[StupidBot Funding Harvest v1.1.0] Test Alert OK — "
            f"Connected at {self._now_ict()} (Zero Trading API Keys)"
        )

        if dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "provider": prov,
                "target_masked": mask_secret(url) if prov == "discord" else f"Telegram chat {chat}",
                "message": "Webhook format validated (dry-run mode).",
            }

        try:
            with httpx.Client(timeout=8.0) as client:
                if prov == "discord":
                    resp = client.post(url, json={"content": msg_text})
                else:
                    tg_endpoint = f"https://api.telegram.org/bot{tok}/sendMessage"
                    resp = client.post(
                        tg_endpoint,
                        json={"chat_id": chat, "text": msg_text},
                    )

            if 200 <= resp.status_code < 300:
                return {
                    "ok": True,
                    "dry_run": False,
                    "provider": prov,
                    "status_code": resp.status_code,
                    "target_masked": mask_secret(url) if prov == "discord" else f"Telegram chat {chat}",
                    "message": "Test notification delivered successfully.",
                }
            return {
                "ok": False,
                "dry_run": False,
                "provider": prov,
                "status_code": resp.status_code,
                "target_masked": mask_secret(url) if prov == "discord" else f"Telegram chat {chat}",
                "message": f"Remote webhook rejected request (HTTP {resp.status_code}). Check target credentials.",
            }
        except Exception as exc:
            return {
                "ok": False,
                "dry_run": False,
                "provider": prov,
                "status_code": 0,
                "target_masked": mask_secret(url) if prov == "discord" else f"Telegram chat {chat}",
                "message": f"Webhook delivery failed: {scrub_sensitive_text(type(exc).__name__)}",
            }

    # ------------------------------------------------------------------
    # Formula-Safe CSV & Clean JSON Exports
    # ------------------------------------------------------------------
    def export_positions_csv(self) -> str:
        positions = self.list_positions(limit=500)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "ID",
                "Label",
                "Symbol",
                "Exchange",
                "Status",
                "Capital_USDT",
                "Leverage",
                "Spot_Allocation_USDT",
                "Perp_Collateral_USDT",
                "Notional_USDT",
                "Entry_Price",
                "Exit_Price",
                "Accrued_Funding_USDT",
                "Entry_Fee_USDT",
                "Exit_Fee_USDT",
                "Net_PnL_USDT",
                "Net_ROI_Pct",
                "Settlements",
                "Notes",
                "Opened_At",
                "Closed_At",
            ]
        )
        for p in positions:
            writer.writerow(
                [
                    sanitize_csv_cell(p["id"]),
                    sanitize_csv_cell(p["label"]),
                    sanitize_csv_cell(p["symbol"]),
                    sanitize_csv_cell(p["exchange"]),
                    sanitize_csv_cell(p["status"]),
                    sanitize_csv_cell(p["capital_usdt"]),
                    sanitize_csv_cell(p["leverage"]),
                    sanitize_csv_cell(p["spot_allocation_usdt"]),
                    sanitize_csv_cell(p["perp_collateral_usdt"]),
                    sanitize_csv_cell(p["notional_usdt"]),
                    sanitize_csv_cell(p["entry_price"]),
                    sanitize_csv_cell(p["exit_price"] if p["exit_price"] is not None else ""),
                    sanitize_csv_cell(p["accrued_funding_usdt"]),
                    sanitize_csv_cell(p["entry_fee_usdt"]),
                    sanitize_csv_cell(p["exit_fee_usdt"]),
                    sanitize_csv_cell(p["net_pnl_usdt"]),
                    sanitize_csv_cell(p["net_roi_pct"]),
                    sanitize_csv_cell(p["settlements_count"]),
                    sanitize_csv_cell(p["notes"]),
                    sanitize_csv_cell(p["opened_at"]),
                    sanitize_csv_cell(p["closed_at"] or ""),
                ]
            )
        return "\ufeff" + buf.getvalue()

    def export_portfolio_json(self) -> Dict[str, Any]:
        return {
            "app": "StupidBot Funding Harvest",
            "version": "1.1.0",
            "exported_at": self._now_ict(),
            "summary": self.get_portfolio_summary(),
            "positions": self.list_positions(limit=500),
            "accruals": self.list_accruals(limit=500),
            "alerts": self.list_alerts(),
            "webhook": self.get_webhook_config(masked=True),
        }
