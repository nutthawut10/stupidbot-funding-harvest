"""
StupidBot Funding Harvest v1.1.0 — FastAPI Backend Application.

100% Free & Open-Source (MIT) Delta-Neutral Funding Rate Arbitrage Suite
by Stupid Bot (@nutthawut10). Works immediately with ZERO API Keys!

Endpoints:
  - GET    /                                    Swiss-Modern Light Web Dashboard
  - GET    /api/health                          Health & runtime paths status
  - GET    /api/scanner                         Live 3-Exchange Funding Scanner (Binance/Bybit/OKX)
  - POST   /api/backtest                        Real 180-Day Historical Funding Backtest (async thread)
  - POST   /api/risk-guard                      Delta-Neutral Position Splitter & Liquidation Guard
  - GET    /api/portfolio                       Paper Portfolio summary, positions, & accruals
  - POST   /api/portfolio/positions             Open Delta-Neutral paper position
  - POST   /api/portfolio/positions/{id}/accrue Accrue 1 simulated 8h funding settlement
  - POST   /api/portfolio/accrue-all            Accrue 8h funding across all open positions
  - POST   /api/portfolio/positions/{id}/close  Close open paper position
  - DELETE /api/portfolio/positions/{id}        Delete paper position
  - GET    /api/alerts                          List alert watchlist & live triggered alerts
  - POST   /api/alerts                          Create alert rule
  - PATCH  /api/alerts/{id}                     Toggle alert enabled/disabled
  - DELETE /api/alerts/{id}                     Delete alert rule
  - GET    /api/webhook                         Get masked webhook configuration
  - POST   /api/webhook                         Save validated webhook configuration
  - POST   /api/webhook/test                    Test Discord/Telegram webhook (URL/secret scrubbed)
  - GET    /api/export/positions.csv            Formula-safe CSV export of paper portfolio
  - GET    /api/export/scanner.csv              Formula-safe CSV export of live funding scanner
  - GET    /api/export/portfolio.json           Clean JSON export of portfolio & alerts
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from app.models import (
    AccrueSettlementRequest,
    BacktestRequest,
    ClosePositionRequest,
    CreateAlertRequest,
    OpenPositionRequest,
    RiskGuardRequest,
    ToggleAlertRequest,
    WebhookConfigRequest,
    WebhookTestRequest,
)
from engine.backtester import run_funding_backtest
from engine.exchange_client import (
    ALL_SYMBOLS,
    EXCHANGES,
    THAILAND_TZ,
    ExchangeClient,
    normalize_exchange,
    normalize_symbol,
)
from engine.risk_guard import calculate_risk_guard
from engine.storage import (
    BRAND_DIR,
    STATIC_DIR,
    FundingHarvestStorage,
    sanitize_csv_cell,
    scrub_sensitive_text,
)

APP_VERSION = "1.1.0"


class FundingAppState:
    def __init__(
        self,
        db_path: Optional[Path | str] = None,
        prefer_offline: bool = False,
    ) -> None:
        self.storage = FundingHarvestStorage(db_path=db_path)
        self.exchange = ExchangeClient(prefer_offline=prefer_offline)


def create_app(
    db_path: Optional[Path | str] = None,
    prefer_offline: Optional[bool] = None,
) -> FastAPI:
    offline_env = os.getenv("STUPIDBOT_OFFLINE", "0").strip().lower() in ("1", "true", "yes")
    use_offline = offline_env if prefer_offline is None else bool(prefer_offline)

    state = FundingAppState(db_path=db_path, prefer_offline=use_offline)

    app = FastAPI(
        title="StupidBot Funding Harvest",
        version=APP_VERSION,
        description="100% Free Open-Source (MIT) Delta-Neutral Funding Rate Arbitrage Suite by Stupid Bot (@nutthawut10)",
    )
    app.state.funding_state = state

    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"^https?://(127\.0\.0\.1|localhost)(:\d+)?$",
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        clean_errors = []
        for err in exc.errors():
            loc = ".".join(str(x) for x in err.get("loc", []))
            clean_errors.append(
                {
                    "field": loc,
                    "message": scrub_sensitive_text(str(err.get("msg", "Invalid input value"))),
                    "type": str(err.get("type", "validation_error")),
                }
            )
        return JSONResponse(
            status_code=422,
            content={
                "error": "Validation Error",
                "message": "ข้อมูลพารามิเตอร์ไม่ถูกต้อง กรุณาตรวจสอบค่าตัวเลข (ห้ามส่ง NaN, Infinity หรือค่านอกช่วงที่กำหนด)",
                "details": clean_errors,
            },
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={
                "error": "Bad Request",
                "detail": scrub_sensitive_text(str(exc)),
            },
        )

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    if BRAND_DIR.exists():
        app.mount("/brand", StaticFiles(directory=str(BRAND_DIR)), name="brand")

    def _validate_symbol(raw_symbol: str) -> str:
        try:
            return normalize_symbol(raw_symbol)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    def _validate_exchange(raw_exchange: str, allow_any: bool = False) -> str:
        if allow_any and (raw_exchange or "").strip().lower() == "any":
            return "any"
        try:
            return normalize_exchange(raw_exchange)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # Dashboard & Health
    # ------------------------------------------------------------------
    @app.get("/", include_in_schema=False)
    async def serve_dashboard() -> FileResponse:
        index_path = STATIC_DIR / "index.html"
        if not index_path.exists():
            raise HTTPException(status_code=404, detail="Dashboard index.html not found.")
        return FileResponse(
            str(index_path),
            media_type="text/html; charset=utf-8",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )

    @app.get("/api/health")
    async def api_health() -> Dict[str, Any]:
        return {
            "status": "ok",
            "app": "StupidBot Funding Harvest",
            "version": APP_VERSION,
            "supported_symbols": list(ALL_SYMBOLS),
            "exchanges": list(EXCHANGES),
            "db_path": str(state.storage.db_path),
            "prefer_offline": state.exchange.prefer_offline,
            "server_time": datetime.now(THAILAND_TZ).strftime("%Y-%m-%d %H:%M:%S ICT"),
        }

    # ------------------------------------------------------------------
    # 1. Live Multi-Exchange Funding Scanner
    # ------------------------------------------------------------------
    @app.get("/api/scanner")
    async def api_scanner(
        force_refresh: bool = Query(default=False),
        force_offline: bool = Query(default=False),
        exchange: Optional[str] = Query(default=None),
        search: str = Query(default="", max_length=40),
        sort_by: str = Query(
            default="best_apy_pct",
            pattern="^(best_apy_pct|avg_30d_apy|avg_7d_apy|stability_score|exchange_spread_apy_pct|total_oi_usd|total_volume_24h_usd|basis_pct|symbol)$",
        ),
        order: str = Query(default="desc", pattern="^(asc|desc)$"),
    ) -> Dict[str, Any]:
        if exchange is not None and exchange.strip().lower() not in ("", "all"):
            _validate_exchange(exchange)

        def _fetch() -> Dict[str, Any]:
            data = state.exchange.get_live_scanner(
                force_refresh=force_refresh, force_offline=force_offline
            )
            all_pairs = list(data["pairs"])
            triggered = state.storage.evaluate_alerts(all_pairs)

            filtered = all_pairs
            q = search.strip().upper()
            if q:
                filtered = [
                    p
                    for p in filtered
                    if q in p["symbol"] or q in p["base"] or q in p["name"].upper()
                ]
            if exchange and exchange.strip().lower() not in ("", "all"):
                ex_key = normalize_exchange(exchange)
                filtered = [p for p in filtered if p["exchanges"].get(ex_key, {}).get("available")]

            reverse = order == "desc"
            if sort_by == "symbol":
                filtered.sort(key=lambda r: r["symbol"], reverse=reverse)
            else:
                filtered.sort(key=lambda r: float(r.get(sort_by, 0.0)), reverse=reverse)

            out = dict(data)
            out["pairs"] = filtered
            out["triggered_alerts"] = triggered
            return out

        return await asyncio.to_thread(_fetch)

    # ------------------------------------------------------------------
    # 2. Real 180-Day Historical Funding Backtester
    # ------------------------------------------------------------------
    @app.post("/api/backtest")
    async def api_backtest(req: BacktestRequest) -> Dict[str, Any]:
        sym = _validate_symbol(req.symbol)
        try:
            return await asyncio.to_thread(
                run_funding_backtest,
                state.exchange,
                sym,
                req.days,
                req.capital_usdt,
                req.spot_fee_bps,
                req.perp_fee_bps,
                req.slippage_bps,
                req.leverage,
                req.auto_guard,
                req.guard_window,
                req.guard_threshold_bps,
                req.force_offline,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # 3. Delta-Neutral Risk & Liquidation Guard Calculator
    # ------------------------------------------------------------------
    @app.post("/api/risk-guard")
    async def api_risk_guard(req: RiskGuardRequest) -> Dict[str, Any]:
        sym = _validate_symbol(req.symbol)

        def _compute() -> Dict[str, Any]:
            snap = state.exchange.get_pair_snapshot(sym, force_offline=req.force_offline)
            px = req.entry_price if req.entry_price is not None else float(snap["mark_price"])
            if req.funding_rate_8h_pct is not None:
                rate_8h_pct = req.funding_rate_8h_pct
            else:
                # Default to live best 8h rate (or 30d avg if live is 0)
                live_pct = float(snap["best_funding_rate_pct"])
                rate_8h_pct = live_pct if live_pct != 0.0 else float(snap["avg_30d_rate"]) * 100.0
            res = calculate_risk_guard(
                symbol=sym,
                capital_usdt=req.capital_usdt,
                entry_price=px,
                leverage=req.leverage,
                funding_rate_8h_pct=rate_8h_pct,
                spot_fee_bps=req.spot_fee_bps,
                perp_fee_bps=req.perp_fee_bps,
                slippage_bps=req.slippage_bps,
                maintenance_margin_rate=req.maintenance_margin_rate,
            )
            res["market_snapshot"] = {
                "mark_price": snap["mark_price"],
                "best_exchange": snap["best_exchange"],
                "best_funding_rate_pct": snap["best_funding_rate_pct"],
                "best_apy_pct": snap["best_apy_pct"],
                "avg_30d_apy": snap["avg_30d_apy"],
            }
            return res

        try:
            return await asyncio.to_thread(_compute)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    # ------------------------------------------------------------------
    # 4. Persistent Paper Portfolio & Funding Accrual
    # ------------------------------------------------------------------
    @app.get("/api/portfolio")
    async def api_get_portfolio(
        status: Optional[str] = Query(default=None, pattern="^(open|closed)$"),
    ) -> Dict[str, Any]:
        def _load() -> Dict[str, Any]:
            return {
                "summary": state.storage.get_portfolio_summary(),
                "positions": state.storage.list_positions(status=status, limit=200),
                "accruals": state.storage.list_accruals(limit=80),
            }

        return await asyncio.to_thread(_load)

    @app.post("/api/portfolio/positions", status_code=201)
    async def api_open_position(req: OpenPositionRequest) -> Dict[str, Any]:
        sym = _validate_symbol(req.symbol)
        ex = _validate_exchange(req.exchange)

        def _create() -> Dict[str, Any]:
            if req.entry_price is not None:
                entry_px = req.entry_price
            else:
                snap = state.exchange.get_pair_snapshot(sym, force_offline=req.force_offline)
                ex_px = snap["exchanges"].get(ex, {}).get("mark_price")
                entry_px = float(ex_px) if ex_px else float(snap["mark_price"])
            pos = state.storage.open_position(
                symbol=sym,
                exchange=ex,
                capital_usdt=req.capital_usdt,
                entry_price=entry_px,
                leverage=req.leverage,
                spot_fee_bps=req.spot_fee_bps,
                perp_fee_bps=req.perp_fee_bps,
                slippage_bps=req.slippage_bps,
                label=req.label,
                notes=req.notes,
            )
            return {
                "position": pos,
                "summary": state.storage.get_portfolio_summary(),
            }

        try:
            return await asyncio.to_thread(_create)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/portfolio/positions/{position_id}/accrue")
    async def api_accrue_position(
        position_id: int, req: Optional[AccrueSettlementRequest] = None
    ) -> Dict[str, Any]:
        body = req if req is not None else AccrueSettlementRequest()

        def _accrue() -> Dict[str, Any]:
            pos = state.storage.get_position(position_id)
            if not pos:
                raise HTTPException(status_code=404, detail=f"Position {position_id} not found.")
            if pos["status"] != "open":
                raise HTTPException(status_code=400, detail=f"Position {position_id} is already closed.")

            rate = body.funding_rate
            mark_px = body.mark_price
            if rate is None or mark_px is None:
                snap = state.exchange.get_pair_snapshot(
                    pos["symbol"], force_offline=body.force_offline
                )
                ex_data = snap["exchanges"].get(pos["exchange"], {})
                if rate is None:
                    rate = (
                        float(ex_data["funding_rate"])
                        if ex_data.get("available") and ex_data.get("funding_rate") is not None
                        else float(snap["best_funding_rate"])
                    )
                if mark_px is None:
                    mark_px = (
                        float(ex_data["mark_price"])
                        if ex_data.get("available") and ex_data.get("mark_price")
                        else float(snap["mark_price"])
                    )

            updated_pos, accrual = state.storage.accrue_settlement(
                position_id=position_id,
                funding_rate=float(rate),
                mark_price=float(mark_px),
            )
            return {
                "position": updated_pos,
                "accrual": accrual,
                "summary": state.storage.get_portfolio_summary(),
            }

        try:
            return await asyncio.to_thread(_accrue)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/portfolio/accrue-all")
    async def api_accrue_all(
        force_offline: bool = Query(default=False),
    ) -> Dict[str, Any]:
        def _run() -> Dict[str, Any]:
            open_positions = state.storage.list_positions(status="open", limit=500)
            if not open_positions:
                return {
                    "settled_count": 0,
                    "total_payment_usdt": 0.0,
                    "accruals": [],
                    "summary": state.storage.get_portfolio_summary(),
                }
            scanner = state.exchange.get_live_scanner(force_offline=force_offline)
            by_sym = {p["symbol"]: p for p in scanner["pairs"]}
            accruals = []
            total_pay = 0.0
            for pos in open_positions:
                snap = by_sym.get(pos["symbol"])
                if not snap:
                    continue
                ex_obj = snap["exchanges"].get(pos["exchange"], {})
                rate = (
                    float(ex_obj["funding_rate"])
                    if ex_obj.get("available") and ex_obj.get("funding_rate") is not None
                    else float(snap["best_funding_rate"])
                )
                mark_px = (
                    float(ex_obj["mark_price"])
                    if ex_obj.get("available") and ex_obj.get("mark_price")
                    else float(snap["mark_price"])
                )
                _, entry = state.storage.accrue_settlement(pos["id"], rate, mark_px)
                accruals.append(entry)
                total_pay += entry["payment_usdt"]

            return {
                "settled_count": len(accruals),
                "total_payment_usdt": round(total_pay, 4),
                "accruals": accruals,
                "summary": state.storage.get_portfolio_summary(),
            }

        return await asyncio.to_thread(_run)

    @app.post("/api/portfolio/positions/{position_id}/close")
    async def api_close_position(
        position_id: int, req: Optional[ClosePositionRequest] = None
    ) -> Dict[str, Any]:
        body = req if req is not None else ClosePositionRequest()

        def _close() -> Dict[str, Any]:
            pos = state.storage.get_position(position_id)
            if not pos:
                raise HTTPException(status_code=404, detail=f"Position {position_id} not found.")
            if pos["status"] != "open":
                raise HTTPException(status_code=400, detail=f"Position {position_id} is already closed.")

            exit_px = body.exit_price
            if exit_px is None:
                snap = state.exchange.get_pair_snapshot(
                    pos["symbol"], force_offline=body.force_offline
                )
                ex_px = snap["exchanges"].get(pos["exchange"], {}).get("mark_price")
                exit_px = float(ex_px) if ex_px else float(snap["mark_price"])

            closed = state.storage.close_position(position_id, float(exit_px))
            return {
                "position": closed,
                "summary": state.storage.get_portfolio_summary(),
            }

        try:
            return await asyncio.to_thread(_close)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/portfolio/positions/{position_id}")
    async def api_delete_position(position_id: int) -> Dict[str, Any]:
        def _delete() -> Dict[str, Any]:
            deleted = state.storage.delete_position(position_id)
            if not deleted:
                raise HTTPException(status_code=404, detail=f"Position {position_id} not found.")
            return {
                "deleted": True,
                "id": position_id,
                "summary": state.storage.get_portfolio_summary(),
            }

        return await asyncio.to_thread(_delete)

    # ------------------------------------------------------------------
    # 5. Alert Watchlist & Masked Webhook Delivery
    # ------------------------------------------------------------------
    @app.get("/api/alerts")
    async def api_list_alerts(
        force_offline: bool = Query(default=False),
    ) -> Dict[str, Any]:
        def _load() -> Dict[str, Any]:
            scanner = state.exchange.get_live_scanner(force_offline=force_offline)
            triggered = state.storage.evaluate_alerts(scanner["pairs"])
            return {
                "alerts": state.storage.list_alerts(),
                "triggered": triggered,
                "webhook": state.storage.get_webhook_config(masked=True),
            }

        return await asyncio.to_thread(_load)

    @app.post("/api/alerts", status_code=201)
    async def api_create_alert(req: CreateAlertRequest) -> Dict[str, Any]:
        sym = _validate_symbol(req.symbol)
        ex = _validate_exchange(req.exchange, allow_any=True)
        try:
            created = await asyncio.to_thread(
                state.storage.create_alert,
                sym,
                ex,
                req.rule_type,
                req.threshold_apy_pct,
                req.notes,
            )
            return {"alert": created}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.patch("/api/alerts/{alert_id}")
    async def api_toggle_alert(alert_id: int, req: ToggleAlertRequest) -> Dict[str, Any]:
        updated = await asyncio.to_thread(state.storage.toggle_alert, alert_id, req.enabled)
        if not updated:
            raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")
        return {"alert": updated}

    @app.delete("/api/alerts/{alert_id}")
    async def api_delete_alert(alert_id: int) -> Dict[str, Any]:
        deleted = await asyncio.to_thread(state.storage.delete_alert, alert_id)
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")
        return {"deleted": True, "id": alert_id}

    @app.get("/api/webhook")
    async def api_get_webhook() -> Dict[str, Any]:
        cfg = await asyncio.to_thread(state.storage.get_webhook_config, True)
        return {"webhook": cfg}

    @app.post("/api/webhook")
    async def api_save_webhook(req: WebhookConfigRequest) -> Dict[str, Any]:
        try:
            saved = await asyncio.to_thread(
                state.storage.save_webhook_config,
                req.provider,
                req.webhook_url,
                req.telegram_bot_token,
                req.telegram_chat_id,
            )
            return {"webhook": saved}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=scrub_sensitive_text(str(exc))) from exc

    @app.post("/api/webhook/test")
    async def api_test_webhook(req: WebhookTestRequest) -> Dict[str, Any]:
        try:
            return await asyncio.to_thread(
                state.storage.test_webhook,
                req.provider,
                req.webhook_url,
                req.telegram_bot_token,
                req.telegram_chat_id,
                req.dry_run,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=scrub_sensitive_text(str(exc))) from exc

    # ------------------------------------------------------------------
    # 6. Formula-Safe CSV & Clean JSON Exports
    # ------------------------------------------------------------------
    @app.get("/api/export/positions.csv")
    async def api_export_positions_csv() -> Response:
        csv_body = await asyncio.to_thread(state.storage.export_positions_csv)
        return Response(
            content=csv_body.encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="stupidbot_funding_portfolio.csv"'
            },
        )

    @app.get("/api/export/scanner.csv")
    async def api_export_scanner_csv(
        force_offline: bool = Query(default=False),
    ) -> Response:
        def _build() -> str:
            scanner = state.exchange.get_live_scanner(force_offline=force_offline)
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(
                [
                    "Symbol",
                    "Mark_Price",
                    "Basis_Pct",
                    "Binance_APY_Pct",
                    "Bybit_APY_Pct",
                    "OKX_APY_Pct",
                    "Best_Exchange",
                    "Best_APY_Pct",
                    "Spread_APY_Pct",
                    "Avg_7d_APY_Pct",
                    "Avg_30d_APY_Pct",
                    "Stability_Score",
                    "Total_OI_USD",
                    "Total_Vol24h_USD",
                    "Signal",
                ]
            )
            for p in scanner["pairs"]:
                ex = p["exchanges"]
                writer.writerow(
                    [
                        sanitize_csv_cell(p["symbol"]),
                        sanitize_csv_cell(p["mark_price"]),
                        sanitize_csv_cell(p["basis_pct"]),
                        sanitize_csv_cell(ex["binance"]["apy_pct"] if ex["binance"]["available"] else ""),
                        sanitize_csv_cell(ex["bybit"]["apy_pct"] if ex["bybit"]["available"] else ""),
                        sanitize_csv_cell(ex["okx"]["apy_pct"] if ex["okx"]["available"] else ""),
                        sanitize_csv_cell(p["best_exchange"]),
                        sanitize_csv_cell(p["best_apy_pct"]),
                        sanitize_csv_cell(p["exchange_spread_apy_pct"]),
                        sanitize_csv_cell(p["avg_7d_apy"]),
                        sanitize_csv_cell(p["avg_30d_apy"]),
                        sanitize_csv_cell(p["stability_score"]),
                        sanitize_csv_cell(p["total_oi_usd"]),
                        sanitize_csv_cell(p["total_volume_24h_usd"]),
                        sanitize_csv_cell(p["signal"]),
                    ]
                )
            return "\ufeff" + buf.getvalue()

        csv_body = await asyncio.to_thread(_build)
        return Response(
            content=csv_body.encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="stupidbot_funding_scanner.csv"'
            },
        )

    @app.get("/api/export/portfolio.json")
    async def api_export_portfolio_json() -> Response:
        payload = await asyncio.to_thread(state.storage.export_portfolio_json)
        body = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False)
        return Response(
            content=body.encode("utf-8"),
            media_type="application/json; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="stupidbot_funding_portfolio.json"'
            },
        )

    return app


app = create_app()
