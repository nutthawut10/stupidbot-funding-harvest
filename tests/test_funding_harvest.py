"""
Comprehensive Automated Test Suite for StupidBot Funding Harvest v1.0.

Covers:
  1. Symbol & exchange strict allowlist normalization (valid + injection rejection)
  2. Annualized APY & 7d/30d funding stability math
  3. Delta-Neutral Risk & Liquidation Guard math (1x/1.5x/2x/3x, 0% fee, negative funding)
  4. Real 180-Day Historical Funding Backtester math, zero-fee preservation, zero-lookahead Auto-Guard,
     short-leg liquidation stress, Buy & Hold comparison, and Monthly Heatmap matrix
  5. Frozen-safe PyInstaller path resolution (`BUNDLE_DIR == _MEIPASS` vs `RUNTIME_DIR == exe_parent`)
  6. SQLite Paper Portfolio CRUD + 8h funding accrual + persistence across restart
  7. Alert Watchlist CRUD + live evaluation + Webhook strict SSRF validation, secret masking & error scrubbing
  8. CSV Formula-Injection neutralization (`=`, `+`, `-`, `@`, leading space) & clean JSON export
  9. Strict Pydantic v2 NaN/Infinity rejection -> clean HTTP 422 (zero HTTP 500s)
 10. All FastAPI REST endpoints + HTML/static/brand serving + launcher port picker
 11. ExchangeClient resilience when an individual exchange fails
"""

from __future__ import annotations

import json
import math
import socket
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from engine.backtester import _simulate_delta_neutral_leg, run_funding_backtest
from engine.exchange_client import (
    ALL_SYMBOLS,
    EXCHANGES,
    ExchangeClient,
    compute_annualized_apy,
    compute_stability_metrics,
    normalize_exchange,
    normalize_symbol,
)
from engine.risk_guard import calculate_risk_guard
from engine.storage import (
    FundingHarvestStorage,
    mask_secret,
    resolve_app_paths,
    sanitize_csv_cell,
    scrub_sensitive_text,
    validate_webhook_target,
)
from launcher import pick_available_port


@pytest.fixture()
def offline_exchange() -> ExchangeClient:
    return ExchangeClient(prefer_offline=True)


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    app = create_app(db_path=tmp_path / "test_funding_harvest.db", prefer_offline=True)
    return TestClient(app)


# ------------------------------------------------------------------
# 1. Symbol & Exchange Allowlists
# ------------------------------------------------------------------
def test_symbol_and_exchange_allowlist() -> None:
    assert normalize_symbol("btc/usdt") == "BTCUSDT"
    assert normalize_symbol("  eth-usdt ") == "ETHUSDT"
    assert normalize_symbol("sol") == "SOLUSDT"
    assert normalize_symbol("SUI-USDT-SWAP") == "SUIUSDT"
    assert len(ALL_SYMBOLS) == 12

    for bad in ("FAKECOINUSDT", "../../../etc/passwd", "BTC;DROP TABLE", ""):
        with pytest.raises(ValueError):
            normalize_symbol(bad)

    assert normalize_exchange("BINANCE") == "binance"
    assert normalize_exchange(" bybit ") == "bybit"
    assert normalize_exchange("okx") == "okx"
    assert EXCHANGES == ("binance", "bybit", "okx")

    for bad_ex in ("ftx", "localhost", "../bin", ""):
        with pytest.raises(ValueError):
            normalize_exchange(bad_ex)


# ------------------------------------------------------------------
# 2. APY & 7d / 30d Stability Math
# ------------------------------------------------------------------
def test_apy_and_stability_math() -> None:
    # 0.01% (0.0001) per 8h -> 0.0001 * 3 * 365 * 100 = 10.95%
    assert compute_annualized_apy(0.0001, 8.0) == pytest.approx(10.95, abs=1e-6)
    assert compute_annualized_apy(-0.0002, 8.0) == pytest.approx(-21.90, abs=1e-6)
    assert compute_annualized_apy(0.0, 8.0) == 0.0

    # Constant positive 0.01% over 90 settlements -> 100% positive, 100.0 stability
    steady = compute_stability_metrics([0.0001] * 90)
    assert steady["avg_7d_apy"] == pytest.approx(10.95, abs=1e-2)
    assert steady["avg_30d_apy"] == pytest.approx(10.95, abs=1e-2)
    assert steady["positive_30d_pct"] == 100.0
    assert steady["stability_score"] == 100.0

    # Mostly negative & volatile -> low stability score
    volatile_neg = compute_stability_metrics([-0.0005, 0.0001, -0.0004] * 30)
    assert volatile_neg["avg_30d_apy"] < 0
    assert 0.0 <= volatile_neg["stability_score"] < 40.0


# ------------------------------------------------------------------
# 3. Delta-Neutral Risk & Liquidation Guard Math
# ------------------------------------------------------------------
def test_risk_guard_exact_position_split_and_liquidation() -> None:
    # 1x Safe: 50% Spot Long + 50% 1x Perp Short
    r1 = calculate_risk_guard(
        symbol="BTCUSDT",
        capital_usdt=10000.0,
        entry_price=100000.0,
        leverage=1.0,
        funding_rate_8h_pct=0.01,
        spot_fee_bps=10.0,
        perp_fee_bps=5.0,
        slippage_bps=3.0,
        maintenance_margin_rate=0.005,
    )
    sel1 = r1["selected"]
    assert sel1["spot_allocation_usdt"] == pytest.approx(5000.0, abs=1e-2)
    assert sel1["perp_collateral_usdt"] == pytest.approx(5000.0, abs=1e-2)
    assert sel1["spot_weight_pct"] == 50.0
    assert sel1["perp_weight_pct"] == 50.0
    # Liq = 100000 * (1 + 1/1) / 1.005 = 199004.98
    assert sel1["liquidation_price"] == pytest.approx(199004.98, abs=0.05)
    assert sel1["surge_buffer_pct"] == pytest.approx(99.0, abs=0.05)
    assert sel1["risk_tier"]["label"] == "SAFE 1x"
    # One-way = 10 + 5 + 2*3 = 21 bps -> Round-trip = 42 bps on $5000 notional = $21.00
    assert sel1["round_trip_cost_usdt"] == pytest.approx(21.0, abs=1e-2)
    # Daily funding = $5000 * 0.0001 * 3 = $1.50/day -> Break-even = 21 / 1.5 = 14.0 days
    assert sel1["break_even_days"] == pytest.approx(14.0, abs=1e-2)
    assert len(r1["tier_comparison"]) == 4

    # 2x Caution & 3x High Risk
    r2 = calculate_risk_guard("ETHUSDT", 12000.0, 2000.0, leverage=2.0, funding_rate_8h_pct=0.01)
    assert r2["selected"]["spot_allocation_usdt"] == pytest.approx(8000.0, abs=1e-2)
    assert r2["selected"]["perp_collateral_usdt"] == pytest.approx(4000.0, abs=1e-2)
    assert r2["selected"]["risk_tier"]["label"] == "CAUTION 2x"

    r3 = calculate_risk_guard("SOLUSDT", 10000.0, 100.0, leverage=3.0, funding_rate_8h_pct=0.01)
    assert r3["selected"]["spot_allocation_usdt"] == pytest.approx(7500.0, abs=1e-2)
    assert r3["selected"]["perp_collateral_usdt"] == pytest.approx(2500.0, abs=1e-2)
    assert r3["selected"]["risk_tier"]["label"] == "HIGH RISK 3x"
    assert r3["selected"]["surge_buffer_pct"] == pytest.approx(32.67, abs=0.05)
    # In stress scenarios, +35% move MUST trigger liquidation at 3x!
    move35 = [s for s in r3["stress_scenarios"] if s["move_pct"] == 35.0][0]
    assert move35["liquidated"] is True


def test_risk_guard_zero_fees_and_negative_funding() -> None:
    # 0 bps fee & slippage preserved strictly -> 0.0 cost & 0.0 break-even days
    zero_fee = calculate_risk_guard(
        symbol="BTCUSDT",
        capital_usdt=10000.0,
        entry_price=80000.0,
        leverage=1.0,
        funding_rate_8h_pct=0.01,
        spot_fee_bps=0.0,
        perp_fee_bps=0.0,
        slippage_bps=0.0,
    )
    assert zero_fee["selected"]["round_trip_cost_usdt"] == 0.0
    assert zero_fee["selected"]["break_even_days"] == 0.0

    # Negative funding -> break_even_days is None (no division by zero or negative days)
    neg_rate = calculate_risk_guard(
        symbol="BTCUSDT",
        capital_usdt=10000.0,
        entry_price=80000.0,
        leverage=1.0,
        funding_rate_8h_pct=-0.01,
        spot_fee_bps=10.0,
        perp_fee_bps=5.0,
        slippage_bps=3.0,
    )
    assert neg_rate["selected"]["break_even_days"] is None
    assert neg_rate["selected"]["daily_funding_usdt"] < 0


# ------------------------------------------------------------------
# 4. 180-Day Historical Backtester & Zero-Lookahead Auto-Guard
# ------------------------------------------------------------------
def test_backtest_180d_offline_full_structure_and_zero_fee(
    offline_exchange: ExchangeClient,
) -> None:
    res = run_funding_backtest(
        offline_exchange,
        symbol="BTCUSDT",
        days=180,
        capital_usdt=10000.0,
        spot_fee_bps=10.0,
        perp_fee_bps=5.0,
        slippage_bps=3.0,
        leverage=1.0,
        auto_guard=True,
        force_offline=True,
    )
    assert res["meta"]["settlements_count"] == 540
    assert len(res["series"]["equity_guarded"]) == 540
    assert len(res["series"]["equity_always_on"]) == 540
    assert len(res["series"]["equity_buy_hold"]) == 540
    assert len(res["monthly_heatmap"]["months"]) >= 5
    assert len(res["monthly_heatmap"]["cells"]) >= 20
    assert math.isfinite(res["active_summary"]["net_profit_usdt"])
    assert math.isfinite(res["active_summary"]["annualized_apy_pct"])
    assert res["active_summary"]["total_fees_usdt"] > 0

    # 0 bps fee backtest MUST have exact 0.0 fees
    res_zero = run_funding_backtest(
        offline_exchange,
        symbol="ETHUSDT",
        days=90,
        capital_usdt=10000.0,
        spot_fee_bps=0.0,
        perp_fee_bps=0.0,
        slippage_bps=0.0,
        leverage=1.0,
        auto_guard=False,
        force_offline=True,
    )
    assert res_zero["active_summary"]["total_fees_usdt"] == 0.0
    assert res_zero["active_summary"]["break_even_days"] == 0.0


def test_auto_guard_zero_lookahead_protects_against_sustained_negative_funding() -> None:
    # 60 positive settlements, then 120 deep negative settlements, then 60 positive
    rates = ([0.00015] * 60) + ([-0.00060] * 120) + ([0.00015] * 60)
    prices = [50000.0] * len(rates)

    always_on = _simulate_delta_neutral_leg(
        rates, prices, 10000.0, 10.0, 5.0, 3.0, leverage=1.0, auto_guard=False
    )
    guarded = _simulate_delta_neutral_leg(
        rates, prices, 10000.0, 10.0, 5.0, 3.0, leverage=1.0, auto_guard=True, guard_window=6
    )
    assert guarded["guard_switches"] >= 2
    assert guarded["final_equity_usdt"] > always_on["final_equity_usdt"]
    assert guarded["max_drawdown_pct"] < always_on["max_drawdown_pct"]


def test_backtest_detects_short_liquidation_at_3x_surge() -> None:
    # Price surges +50% in a short squeeze -> 3x short (liq +32.67%) MUST record liquidation
    rates = [0.0001] * 30
    prices = [100.0 + i * 2.0 for i in range(30)]  # 100 -> 158 (+58%)
    sim_3x = _simulate_delta_neutral_leg(
        rates, prices, 10000.0, 10.0, 5.0, 3.0, leverage=3.0, auto_guard=False
    )
    sim_1x = _simulate_delta_neutral_leg(
        rates, prices, 10000.0, 10.0, 5.0, 3.0, leverage=1.0, auto_guard=False
    )
    assert sim_3x["liquidation_events"] >= 1
    assert sim_1x["liquidation_events"] == 0


# ------------------------------------------------------------------
# 5. Frozen Path Resolution
# ------------------------------------------------------------------
def test_frozen_path_resolution_separates_meipass_and_runtime(tmp_path: Path) -> None:
    meipass_dir = tmp_path / "_MEI99999"
    exe_dir = tmp_path / "AppFolder"
    fake_exe = exe_dir / "StupidBot_Funding_Harvest.exe"

    bundle_dir, runtime_dir = resolve_app_paths(
        frozen=True, meipass=meipass_dir, executable=fake_exe
    )
    assert bundle_dir == meipass_dir.resolve()
    assert runtime_dir == exe_dir.resolve()
    assert (runtime_dir / "data" / "funding_harvest.db").parent != bundle_dir

    # Non-frozen mode points both to repo root
    src_bundle, src_runtime = resolve_app_paths(frozen=False)
    assert src_bundle == src_runtime
    assert (src_bundle / "launcher.py").exists()


# ------------------------------------------------------------------
# 6. SQLite Persistence, CSV Formula Injection & Webhook Security
# ------------------------------------------------------------------
def test_sqlite_portfolio_persistence_and_csv_injection(tmp_path: Path) -> None:
    db_file = tmp_path / "data" / "funding_harvest.db"
    store = FundingHarvestStorage(db_path=db_file)

    pos = store.open_position(
        symbol="BTCUSDT",
        exchange="binance",
        capital_usdt=10000.0,
        entry_price=80000.0,
        leverage=1.0,
        spot_fee_bps=10.0,
        perp_fee_bps=5.0,
        slippage_bps=3.0,
        label='=CMD|" /C calc"!A0',
        notes="  +SUM(A1:A5) <script>alert(1)</script>",
    )
    assert pos["status"] == "open"
    assert pos["notional_usdt"] == 5000.0

    updated, accrual = store.accrue_settlement(pos["id"], funding_rate=0.0002, mark_price=81000.0)
    assert accrual["payment_usdt"] == pytest.approx(1.0, abs=1e-4)
    assert updated["settlements_count"] == 1
    assert updated["accrued_funding_usdt"] == pytest.approx(1.0, abs=1e-4)

    closed = store.close_position(pos["id"], exit_price=81500.0)
    assert closed["status"] == "closed"
    assert closed["exit_fee_usdt"] == pytest.approx(closed["entry_fee_usdt"], abs=1e-4)

    # Verify persistence after re-opening DB handle
    store2 = FundingHarvestStorage(db_path=db_file)
    reloaded = store2.get_position(pos["id"])
    assert reloaded is not None
    assert reloaded["status"] == "closed"
    assert reloaded["settlements_count"] == 1

    # CSV Formula Injection neutralization
    csv_text = store2.export_positions_csv()
    assert "'=CMD|" in csv_text
    assert "'+SUM(A1:A5)" in csv_text

    assert sanitize_csv_cell("=1+1") == "'=1+1"
    assert sanitize_csv_cell("+cmd") == "'+cmd"
    assert sanitize_csv_cell("-2+3") == "'-2+3"
    assert sanitize_csv_cell("@SUM(1,2)") == "'@SUM(1,2)"
    assert sanitize_csv_cell("  =HYPERLINK()") == "'  =HYPERLINK()"
    assert sanitize_csv_cell(123.45) == "123.45"


def test_webhook_validation_masking_and_ssrf_block(tmp_path: Path) -> None:
    store = FundingHarvestStorage(db_path=tmp_path / "wh.db")

    # Block SSRF to localhost / LAN / non-official hosts
    for bad_url in (
        "http://127.0.0.1:8040/api/health",
        "https://192.168.0.43:8765/run",
        "https://169.254.169.254/latest/meta-data",
        "https://evil.example.com/api/webhooks/123/abc",
        "http://discord.com/api/webhooks/123456789012345678/abcdefghij1234567890abcdefghij12345",
    ):
        with pytest.raises(ValueError):
            validate_webhook_target("discord", webhook_url=bad_url)

    valid_discord = (
        "https://discord.com/api/webhooks/123456789012345678/"
        "AbCdEfGhIjKlMnOpQrStUvWxYz0123456789_secretTokenXYZ"
    )
    saved = store.save_webhook_config(provider="discord", webhook_url=valid_discord)
    assert saved["configured"] is True
    assert "secretTokenXYZ" not in saved["webhook_url_masked"]
    assert "****" in saved["webhook_url_masked"]

    # Dry-run webhook test passes and never leaks raw token
    res = store.test_webhook(dry_run=True)
    assert res["ok"] is True
    assert "secretTokenXYZ" not in json.dumps(res)

    # Error scrubbing strips URLs & Telegram tokens
    scrubbed = scrub_sensitive_text(
        f"Failed posting to {valid_discord} with bot12345678:AAH_secret_telegram_token_999"
    )
    assert "secretTokenXYZ" not in scrubbed
    assert "AAH_secret_telegram_token_999" not in scrubbed
    assert "[REDACTED]" in scrubbed
    assert "****" in mask_secret("12345678:AAH_secret_telegram_token_999")


# ------------------------------------------------------------------
# 7. FastAPI REST Endpoints, Security (NaN -> 422, Bad Symbol -> 400)
# ------------------------------------------------------------------
def test_api_endpoints_and_security_hardening(client: TestClient) -> None:
    # Dashboard & Health
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "StupidBot Funding Harvest" in r_home.text
    assert "/static/vendor/echarts.min.js" in r_home.text

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    # Static font & brand assets served
    assert client.get("/static/fonts/Prompt-Regular.ttf").status_code == 200
    assert client.get("/brand/stupidbot-logo.svg").status_code == 200

    # Live Scanner (offline mode in test fixture)
    r_scan = client.get("/api/scanner")
    assert r_scan.status_code == 200
    scan_data = r_scan.json()
    assert len(scan_data["pairs"]) == 12
    assert "exchange_health" in scan_data

    # Invalid exchange in scanner -> 400
    assert client.get("/api/scanner?exchange=evil_ex").status_code == 400

    # Backtest endpoint + 0 bps preservation
    r_bt = client.post(
        "/api/backtest",
        json={
            "symbol": "BTCUSDT",
            "days": 90,
            "capital_usdt": 10000,
            "spot_fee_bps": 0,
            "perp_fee_bps": 0,
            "slippage_bps": 0,
            "leverage": 1.0,
            "auto_guard": True,
        },
    )
    assert r_bt.status_code == 200
    assert r_bt.json()["active_summary"]["total_fees_usdt"] == 0.0

    # NaN / Infinity rejection -> MUST return clean HTTP 422 (never HTTP 500!)
    r_nan = client.post(
        "/api/backtest",
        content='{"symbol":"BTCUSDT","capital_usdt":NaN}',
        headers={"Content-Type": "application/json"},
    )
    assert r_nan.status_code == 422

    r_inf = client.post(
        "/api/risk-guard",
        content='{"symbol":"BTCUSDT","capital_usdt":Infinity}',
        headers={"Content-Type": "application/json"},
    )
    assert r_inf.status_code == 422

    # Invalid symbol -> clean HTTP 400
    r_bad_sym = client.post("/api/risk-guard", json={"symbol": "DOESNOTEXIST", "capital_usdt": 1000})
    assert r_bad_sym.status_code == 400

    # Portfolio full REST lifecycle
    r_open = client.post(
        "/api/portfolio/positions",
        json={
            "symbol": "ETHUSDT",
            "exchange": "bybit",
            "capital_usdt": 4000,
            "leverage": 1.0,
            "spot_fee_bps": 0,
            "perp_fee_bps": 0,
            "slippage_bps": 0,
            "label": "=1+1 Test Position",
        },
    )
    assert r_open.status_code == 201
    pos_id = r_open.json()["position"]["id"]
    assert r_open.json()["position"]["entry_fee_usdt"] == 0.0

    r_acc = client.post(f"/api/portfolio/positions/{pos_id}/accrue", json={})
    assert r_acc.status_code == 200
    assert r_acc.json()["position"]["settlements_count"] == 1

    r_all = client.post("/api/portfolio/accrue-all")
    assert r_all.status_code == 200
    assert r_all.json()["settled_count"] == 1

    r_csv = client.get("/api/export/positions.csv")
    assert r_csv.status_code == 200
    assert "'=1+1 Test Position" in r_csv.text

    r_scan_csv = client.get("/api/export/scanner.csv")
    assert r_scan_csv.status_code == 200
    assert "BTCUSDT" in r_scan_csv.text

    r_json = client.get("/api/export/portfolio.json")
    assert r_json.status_code == 200
    assert r_json.json()["summary"]["open_count"] == 1

    r_close = client.post(f"/api/portfolio/positions/{pos_id}/close", json={})
    assert r_close.status_code == 200
    assert r_close.json()["position"]["status"] == "closed"

    assert client.delete(f"/api/portfolio/positions/{pos_id}").status_code == 200
    assert client.delete(f"/api/portfolio/positions/{pos_id}").status_code == 404

    # Alerts CRUD + evaluation
    r_al = client.post(
        "/api/alerts",
        json={
            "symbol": "SUIUSDT",
            "exchange": "any",
            "rule_type": "high_apy",
            "threshold_apy_pct": 1.0,
            "notes": "Test high APY rule",
        },
    )
    assert r_al.status_code == 201
    al_id = r_al.json()["alert"]["id"]

    r_al_list = client.get("/api/alerts")
    assert r_al_list.status_code == 200
    assert len(r_al_list.json()["triggered"]) >= 1

    assert client.patch(f"/api/alerts/{al_id}", json={"enabled": False}).status_code == 200
    assert client.delete(f"/api/alerts/{al_id}").status_code == 200
    assert client.delete(f"/api/alerts/{al_id}").status_code == 404

    # Webhook REST validation
    assert (
        client.post(
            "/api/webhook",
            json={"provider": "discord", "webhook_url": "http://127.0.0.1:8040/x"},
        ).status_code
        == 400
    )
    r_wh_test = client.post(
        "/api/webhook/test",
        json={
            "provider": "telegram",
            "telegram_bot_token": "123456789:ABCDEFGHIJKLMNOPQRSTUVWXYZ12345",
            "telegram_chat_id": "-1001234567890",
            "dry_run": True,
        },
    )
    assert r_wh_test.status_code == 200
    assert r_wh_test.json()["ok"] is True


# ------------------------------------------------------------------
# 8. Exchange Resilience & Launcher Port Finder
# ------------------------------------------------------------------
def test_exchange_client_survives_partial_exchange_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    ec = ExchangeClient(prefer_offline=False)
    # Simulate Bybit & OKX failing while Binance returns valid live-like data
    fake_bin = {
        "BTCUSDT": {
            "exchange": "binance",
            "available": True,
            "funding_rate": 0.0001,
            "funding_rate_pct": 0.01,
            "funding_rate_bps": 1.0,
            "apy_pct": 10.95,
            "interval_hours": 8.0,
            "mark_price": 85000.0,
            "index_price": 84990.0,
            "basis_pct": 0.0118,
            "volume_24h_usd": 1e10,
            "oi_usd": 5e9,
            "change_24h_pct": 1.2,
            "next_funding_ms": 1800000000000,
            "countdown_sec": 3600,
            "next_funding_ict": "15:00 ICT",
        }
    }
    monkeypatch.setattr(
        ec,
        "_fetch_binance_live",
        lambda: (fake_bin, {"status": "online", "pairs": 1, "latency_ms": 50, "error": None}),
    )
    monkeypatch.setattr(
        ec,
        "_fetch_bybit_live",
        lambda: ({}, {"status": "offline", "pairs": 0, "latency_ms": 8000, "error": "Timeout"}),
    )
    monkeypatch.setattr(
        ec,
        "_fetch_okx_live",
        lambda: ({}, {"status": "offline", "pairs": 0, "latency_ms": 8000, "error": "Timeout"}),
    )
    monkeypatch.setattr(
        ec,
        "_get_stability_for_symbol",
        lambda sym, force_offline=False: compute_stability_metrics([0.0001] * 30),
    )

    out = ec.get_live_scanner(force_refresh=True)
    assert out["data_mode"] == "live_partial"
    assert out["summary"]["online_exchanges"] == 1
    btc = [p for p in out["pairs"] if p["symbol"] == "BTCUSDT"][0]
    assert btc["exchanges"]["binance"]["available"] is True
    assert btc["exchanges"]["bybit"]["available"] is False
    assert btc["best_apy_pct"] == pytest.approx(10.95, abs=1e-2)


def test_launcher_port_picker_skips_occupied_port() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        busy_port = s.getsockname()[1]
        s.listen(1)
        chosen = pick_available_port("127.0.0.1", preferred_port=busy_port, fallback_end=busy_port + 5)
        assert chosen != busy_port
        assert busy_port < chosen <= busy_port + 5
