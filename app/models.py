"""
StupidBot Funding Harvest v1.1.0 — Strict Pydantic v2 Request Models.

Enforces `ConfigDict(allow_inf_nan=False)` across every model so NaN/Infinity
inputs are rejected cleanly with HTTP 422 (zero HTTP 500s), while `0.0` fees
and slippage are explicitly allowed and preserved.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class BacktestRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    symbol: str = Field(default="BTCUSDT", min_length=2, max_length=24)
    days: int = Field(default=180, ge=30, le=180)
    capital_usdt: float = Field(default=10000.0, gt=0.0, le=100_000_000.0)
    spot_fee_bps: float = Field(default=10.0, ge=0.0, le=500.0)
    perp_fee_bps: float = Field(default=5.0, ge=0.0, le=500.0)
    slippage_bps: float = Field(default=3.0, ge=0.0, le=500.0)
    leverage: float = Field(default=1.0, ge=1.0, le=3.0)
    auto_guard: bool = Field(default=True)
    guard_window: int = Field(default=21, ge=3, le=60)
    guard_threshold_bps: float = Field(default=-0.25, ge=-50.0, le=50.0)
    force_offline: bool = Field(default=False)


class RiskGuardRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    symbol: str = Field(default="BTCUSDT", min_length=2, max_length=24)
    capital_usdt: float = Field(default=10000.0, gt=0.0, le=100_000_000.0)
    entry_price: Optional[float] = Field(default=None, gt=0.0, le=100_000_000.0)
    leverage: float = Field(default=1.0, ge=1.0, le=3.0)
    funding_rate_8h_pct: Optional[float] = Field(default=None, ge=-5.0, le=5.0)
    spot_fee_bps: float = Field(default=10.0, ge=0.0, le=500.0)
    perp_fee_bps: float = Field(default=5.0, ge=0.0, le=500.0)
    slippage_bps: float = Field(default=3.0, ge=0.0, le=500.0)
    maintenance_margin_rate: float = Field(default=0.005, ge=0.001, le=0.20)
    force_offline: bool = Field(default=False)


class OpenPositionRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    symbol: str = Field(default="BTCUSDT", min_length=2, max_length=24)
    exchange: str = Field(default="binance", min_length=2, max_length=20)
    capital_usdt: float = Field(default=5000.0, gt=0.0, le=100_000_000.0)
    leverage: float = Field(default=1.0, ge=1.0, le=3.0)
    entry_price: Optional[float] = Field(default=None, gt=0.0, le=100_000_000.0)
    spot_fee_bps: float = Field(default=10.0, ge=0.0, le=500.0)
    perp_fee_bps: float = Field(default=5.0, ge=0.0, le=500.0)
    slippage_bps: float = Field(default=3.0, ge=0.0, le=500.0)
    label: str = Field(default="", max_length=100)
    notes: str = Field(default="", max_length=400)
    force_offline: bool = Field(default=False)


class AccrueSettlementRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    funding_rate: Optional[float] = Field(default=None, ge=-0.05, le=0.05)
    mark_price: Optional[float] = Field(default=None, gt=0.0, le=100_000_000.0)
    force_offline: bool = Field(default=False)


class ClosePositionRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    exit_price: Optional[float] = Field(default=None, gt=0.0, le=100_000_000.0)
    force_offline: bool = Field(default=False)


class CreateAlertRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    symbol: str = Field(default="BTCUSDT", min_length=2, max_length=24)
    exchange: str = Field(default="any", min_length=2, max_length=20)
    rule_type: Literal["high_apy", "negative_funding"] = Field(default="high_apy")
    threshold_apy_pct: float = Field(default=12.0, ge=-500.0, le=5000.0)
    notes: str = Field(default="", max_length=300)


class ToggleAlertRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    enabled: bool


class WebhookConfigRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    provider: Literal["none", "discord", "telegram"] = Field(default="none")
    webhook_url: str = Field(default="", max_length=400)
    telegram_bot_token: str = Field(default="", max_length=200)
    telegram_chat_id: str = Field(default="", max_length=60)


class WebhookTestRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="ignore")

    provider: Optional[Literal["none", "discord", "telegram"]] = Field(default=None)
    webhook_url: Optional[str] = Field(default=None, max_length=400)
    telegram_bot_token: Optional[str] = Field(default=None, max_length=200)
    telegram_chat_id: Optional[str] = Field(default=None, max_length=60)
    dry_run: bool = Field(default=False)
