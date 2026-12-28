/* ==========================================================================
   StupidBot Funding Harvest v1.0 — Swiss-Modern Light Interactive Frontend
   - 100% escapeHtml() on dynamic DOM content (0 Stored XSS)
   - Strict parseNumOrDefault() (never falsy || overwriting 0% fee!)
   - 6 Diverse ECharts Visualizations using bundled local 'Prompt' font
   - Full Thai / English i18n toggle
   ========================================================================== */

(() => {
  "use strict";

  const FONT_FAMILY = "'Prompt', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
  const COLORS = {
    cobalt: "#1E40AF",
    cobaltSoft: "#60A5FA",
    pos: "#047857",
    neg: "#B91C1C",
    warn: "#B45309",
    slate: "#475569",
    muted: "#6B7280",
    border: "#E5E7EB",
    gridLine: "#F1F5F9",
    text: "#111827",
  };

  const SYMBOLS = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT",
    "XRPUSDT", "DOGEUSDT", "SUIUSDT", "AVAXUSDT",
    "LINKUSDT", "ADAUSDT", "NEARUSDT", "LTCUSDT",
  ];

  const I18N = {
    th: {
      nav_scanner: "สแกน Funding",
      nav_scanner_short: "สแกน",
      nav_backtest: "Backtest 180 วัน",
      nav_backtest_short: "Backtest",
      nav_risk: "Risk & Liquidation",
      nav_risk_short: "Risk",
      nav_portfolio: "Paper Portfolio",
      nav_portfolio_short: "พอร์ต",
      nav_alerts: "แจ้งเตือน",
      nav_alerts_short: "แจ้งเตือน",
      scanner_title: "สแกน Funding Rate แบบเรียลไทม์ 3 กระดาน",
      scanner_sub: "เปรียบเทียบ Binance Futures, Bybit Linear และ OKX Swap โดยไม่ต้องใส่ API Key · รอบจ่ายทุก 8 ชม. (07:00 / 15:00 / 23:00 ICT)",
      btn_refresh: "รีเฟรชข้อมูล",
      kpi_top_yield: "APY สูงสุดตอนนี้",
      kpi_avg_apy: "APY เฉลี่ยทั้งตลาด",
      kpi_top_spread: "ส่วนต่างข้ามกระดานสูงสุด",
      kpi_countdown: "นับถอยหลังรอบจ่าย Funding",
      chart_top_yield_title: "อันดับ Yield สูงสุด (APY ปัจจุบัน vs เฉลี่ย 30 วัน)",
      chart_ex_compare_title: "เปรียบเทียบ APY 3 กระดาน (Binance · Bybit · OKX)",
      ph_search_coin: "ค้นหาเหรียญ เช่น BTC, SOL, SUI...",
      filter_all: "ทั้งหมด",
      filter_open: "เปิดอยู่",
      filter_closed: "ปิดแล้ว",
      label_sort: "เรียงตาม",
      sort_best_apy: "Best APY %",
      sort_30d_apy: "เฉลี่ย 30 วัน",
      sort_stability: "ความสม่ำเสมอ",
      sort_spread: "ส่วนต่างข้ามกระดาน",
      sort_oi: "Open Interest",
      sort_vol: "Volume 24h",
      th_pair: "คู่เหรียญ",
      th_price_basis: "Mark / Basis",
      th_best_spread: "Best / Spread",
      th_avg_7_30: "7d / 30d APY",
      th_stability: "ความเสถียร",
      th_oi_vol: "OI / Vol 24h",
      th_action: "เครื่องมือ",
      bt_title: "ทดสอบย้อนหลัง 180 วัน (Real Binance Funding History)",
      bt_sub: "จำลอง Cash-and-Carry (Spot Long + Perp Short) จากสถิติรอบ 8 ชม. จริงสูงสุด 540 รอบ พร้อมค่าธรรมเนียมและ Auto-Guard",
      label_symbol: "เหรียญ",
      label_days: "ระยะเวลา",
      label_capital: "เงินทุน (USDT)",
      label_leverage: "Leverage ขา Short",
      label_spot_fee: "Spot Fee (bps)",
      label_perp_fee: "Perp Fee (bps)",
      label_slippage: "Slippage (bps)",
      label_auto_guard: "Auto-Guard กัน Funding ติดลบ",
      guard_on: "เปิด Auto-Guard",
      guard_off: "ปิด (Always-On)",
      btn_run_bt: "รัน Backtest",
      bt_kpi_profit: "กำไรสุทธิ (Net Profit)",
      bt_kpi_apy: "ผลตอบแทนต่อปี (Net APY)",
      bt_kpi_fees: "ค่าธรรมเนียมรวม / คืนทุน",
      bt_kpi_dd: "Max Drawdown / รอบบวก",
      chart_equity_title: "เส้นมูลค่าพอร์ต 180 วัน: Delta-Neutral (Auto-Guard / Always-On) vs Buy & Hold",
      chart_heatmap_title: "Heatmap ผลตอบแทน Funding รายเดือน × รายสัปดาห์ (APY %)",
      chart_heatmap_note: "เขียว: รับดอกเบี้ย · แดง: จ่ายดอกเบี้ย",
      chart_donut_title: "สัดส่วนรอบ Funding บวก vs ลบ",
      bt_compare_title: "ตารางเปรียบเทียบกลยุทธ์ 3 รูปแบบ (ข้อมูลชุดเดียวกัน 100%)",
      th_strategy: "กลยุทธ์",
      th_final_eq: "มูลค่าสุดท้าย",
      th_net_profit: "กำไร/ขาดทุนสุทธิ",
      th_roi: "ROI %",
      th_fees: "ค่าธรรมเนียม",
      th_notes: "รายละเอียด",
      risk_title: "คำนวณแบ่งทุน & ป้องกันพอร์ตแตก (Liquidation Guard)",
      risk_sub: "คำนวณสัดส่วน Spot Long vs Perp Short Collateral, ราคาบังคับขายขา Short และจำนวนวันคืนทุนค่าธรรมเนียม",
      btn_open_from_risk: "เปิด Paper Position จากสูตรนี้",
      risk_params_title: "พารามิเตอร์โพสิชัน",
      label_lev_preset: "ระดับ Leverage ขา Short",
      label_lev_exact: "Leverage (1.0 - 3.0)",
      label_entry_price: "ราคาเข้า (USDT)",
      label_rate_8h: "Funding Rate / 8 ชม. (%)",
      btn_calculate: "คำนวณความเสี่ยง",
      btn_use_live: "ใช้ราคาล่าสุด",
      risk_est_net_apy: "คาดการณ์ Net APY",
      risk_kpi_spot: "ฝั่ง Spot Long",
      risk_kpi_perp: "หลักประกัน Perp Short",
      risk_kpi_liq: "ราคาแตกขา Short (Liq)",
      risk_kpi_be: "วันคืนทุนค่าธรรมเนียม",
      chart_gauge_title: "มาตรวัดระยะปลอดภัยขา Short (Price Surge Buffer %)",
      risk_tiers_title: "เปรียบเทียบ 1x vs 1.5x vs 2x vs 3x",
      risk_stress_title: "ทดสอบราคาพุ่ง/ร่วง (Stress Test)",
      th_liq_px: "ราคา Liq",
      th_buffer: "บัฟเฟอร์",
      th_tier: "ระดับเสี่ยง",
      th_price_move: "ราคาเปลี่ยน",
      th_sim_px: "ราคาจำลอง",
      th_status: "สถานะ",
      port_title: "พอร์ตจำลอง Delta-Neutral (SQLite Persistent)",
      port_sub: "เปิด/ปิดโพสิชันจำลอง กดรับรอบ Funding ทุก 8 ชม. ตามเรตจริง และส่งออกข้อมูล CSV / JSON ได้ทันที",
      btn_accrue_all: "รับรอบ Funding +8 ชม. (ทั้งหมด)",
      port_kpi_active: "ทุนกำลังทำงาน (Open)",
      port_kpi_accrued: "Funding สะสมรวม",
      port_kpi_fees: "ค่าธรรมเนียมรวม",
      port_kpi_net: "กำไร/ขาดทุนสุทธิ (Net PnL)",
      port_open_title: "เปิดโพสิชันจำลองใหม่ (Delta-Neutral)",
      label_exchange: "กระดาน",
      label_pos_name: "ชื่อโน้ต/แผน",
      btn_open_pos: "เปิดโพสิชัน",
      port_list_title: "รายการโพสิชันจำลอง",
      th_label_pair: "แผน / เหรียญ",
      th_exchange: "กระดาน",
      th_capital_lev: "ทุน / Lev",
      th_entry_px: "ราคาเข้า",
      th_accrued: "Funding สะสม",
      th_net_pnl: "Net PnL",
      port_ledger_title: "ประวัติรับ/จ่าย Funding 8 ชม. ล่าสุด",
      th_time: "เวลา (ICT)",
      th_payment: "ยอดรับ/จ่าย (USDT)",
      alerts_title: "ตั้งเตือน Funding Rate & Webhook",
      alerts_sub: "เฝ้าจับจังหวะ APY สูง หรือเตือนทันทีเมื่อ Funding พลิกติดลบ พร้อมทดสอบส่ง Discord / Telegram แบบปลอดภัย",
      alerts_triggered_title: "กฎแจ้งเตือนที่ตรงเงื่อนไขตอนนี้",
      alerts_rules_title: "สร้างกฎเฝ้าระวัง (Watchlist)",
      ex_any: "ทุกกระดาน (Best/Worst)",
      label_rule_type: "เงื่อนไข",
      rule_high_apy: "High APY (>= เกณฑ์ %)",
      rule_neg: "Negative Funding (<= เกณฑ์ %)",
      label_threshold: "เกณฑ์ APY (%)",
      label_notes: "บันทึกเพิ่มเติม",
      btn_add_alert: "เพิ่มกฎแจ้งเตือน",
      webhook_title: "เชื่อมต่อ Webhook (Discord / Telegram)",
      webhook_security_note: "ระบบอนุญาตเฉพาะ HTTPS ทางการของ Discord และ Telegram เท่านั้น ปิดกั้น SSRF และซ่อน Token/URL ในทุกคำตอบและข้อความผิดพลาด",
      label_provider: "ผู้ให้บริการ",
      prov_none: "ปิดการใช้งาน",
      btn_save_webhook: "บันทึกการตั้งค่า",
      btn_test_webhook: "ส่งทดสอบจริง",
      btn_validate_webhook: "ตรวจรูปแบบ",
      footer_disclaimer: "เพื่อการศึกษาและจำลองกลยุทธ์เท่านั้น ไม่ใช่คำแนะนำการลงทุน · ไม่ต้องใช้ Trading API Key",
      about_callout: "ทำงานทันทีโดยไม่ต้องเชื่อมต่อ Exchange API Key ดึงข้อมูลสาธารณะจริงจาก Binance Futures, Bybit Linear และ OKX Swap พร้อมฐานข้อมูล SQLite บนเครื่องของคุณเอง",
      btn_close: "ปิด",
      days_30: "30 วัน (90 รอบ)",
      days_90: "90 วัน (270 รอบ)",
      days_180: "180 วัน (540 รอบ)",
      ph_port_label: "เช่น BTC 1x Carry",
      ph_alert_notes: "เช่น รอจังหวะเปิด 1x Carry",
    },
    en: {
      nav_scanner: "Funding Scanner",
      nav_scanner_short: "Scanner",
      nav_backtest: "180D Backtest",
      nav_backtest_short: "Backtest",
      nav_risk: "Risk & Liquidation",
      nav_risk_short: "Risk",
      nav_portfolio: "Paper Portfolio",
      nav_portfolio_short: "Portfolio",
      nav_alerts: "Alerts",
      nav_alerts_short: "Alerts",
      scanner_title: "Live 3-Exchange Funding Rate Scanner",
      scanner_sub: "Compare Binance Futures, Bybit Linear, and OKX Swap with zero API keys · 8h settlements (07:00 / 15:00 / 23:00 ICT)",
      btn_refresh: "Refresh Live",
      kpi_top_yield: "Top Live APY",
      kpi_avg_apy: "Market Avg APY",
      kpi_top_spread: "Widest Cross-Ex Spread",
      kpi_countdown: "Next Funding Settlement",
      chart_top_yield_title: "Top Yield Ranking (Live Best APY vs 30-Day Avg)",
      chart_ex_compare_title: "Multi-Exchange APY Comparison (Binance · Bybit · OKX)",
      ph_search_coin: "Filter pair e.g. BTC, SOL, SUI...",
      filter_all: "All",
      filter_open: "Open",
      filter_closed: "Closed",
      label_sort: "Sort by",
      sort_best_apy: "Best APY %",
      sort_30d_apy: "30-Day Avg APY",
      sort_stability: "Stability Score",
      sort_spread: "Cross-Ex Spread",
      sort_oi: "Open Interest",
      sort_vol: "24h Volume",
      th_pair: "Pair",
      th_price_basis: "Mark / Basis",
      th_best_spread: "Best / Spread",
      th_avg_7_30: "7d / 30d APY",
      th_stability: "Stability",
      th_oi_vol: "OI / 24h Vol",
      th_action: "Actions",
      bt_title: "180-Day Historical Funding Backtester (Binance Live Data)",
      bt_sub: "Simulates Delta-Neutral Cash-and-Carry across up to 540 real 8h settlements with exact fee/slippage bps & zero-lookahead Auto-Guard",
      label_symbol: "Symbol",
      label_days: "Window",
      label_capital: "Capital (USDT)",
      label_leverage: "Short Leverage",
      label_spot_fee: "Spot Fee (bps)",
      label_perp_fee: "Perp Fee (bps)",
      label_slippage: "Slippage (bps)",
      label_auto_guard: "Negative-Funding Auto-Guard",
      guard_on: "Auto-Guard ON",
      guard_off: "Always-On (OFF)",
      btn_run_bt: "Run Backtest",
      bt_kpi_profit: "Net Profit",
      bt_kpi_apy: "Annualized Net APY",
      bt_kpi_fees: "Total Fees / Break-Even",
      bt_kpi_dd: "Max Drawdown / Positive %",
      chart_equity_title: "180-Day Equity Curve: Delta-Neutral (Auto-Guard / Always-On) vs Buy & Hold",
      chart_heatmap_title: "Monthly × Weekly Funding Yield Heatmap (APY %)",
      chart_heatmap_note: "Emerald: Positive Yield · Crimson: Negative Funding",
      chart_donut_title: "Positive vs Negative Settlements",
      bt_compare_title: "3-Strategy Apples-to-Apples Comparison",
      th_strategy: "Strategy",
      th_final_eq: "Final Equity",
      th_net_profit: "Net PnL",
      th_roi: "ROI %",
      th_fees: "Total Fees",
      th_notes: "Notes",
      risk_title: "Delta-Neutral Position Splitter & Liquidation Guard",
      risk_sub: "Exact Spot Long vs Perp Short Collateral sizing, Short-Leg Liquidation Price, Surge Buffer %, and Break-Even Days",
      btn_open_from_risk: "Open Paper Position",
      risk_params_title: "Position Parameters",
      label_lev_preset: "Short Leverage Tier",
      label_lev_exact: "Leverage (1.0 - 3.0)",
      label_entry_price: "Entry Price (USDT)",
      label_rate_8h: "Assumed 8h Funding (%)",
      btn_calculate: "Calculate Risk",
      btn_use_live: "Use Live Price",
      risk_est_net_apy: "Est. Net APY",
      risk_kpi_spot: "Spot Long Leg",
      risk_kpi_perp: "Perp Short Collateral",
      risk_kpi_liq: "Short Liq Price",
      risk_kpi_be: "Fee Break-Even Days",
      chart_gauge_title: "Short-Leg Liquidation Surge Buffer Gauge (%)",
      risk_tiers_title: "Leverage Comparison (1x · 1.5x · 2x · 3x)",
      risk_stress_title: "Price Shock Stress Test",
      th_liq_px: "Liq Price",
      th_buffer: "Buffer",
      th_tier: "Risk Tier",
      th_price_move: "Spot Move",
      th_sim_px: "Simulated Price",
      th_status: "Status",
      port_title: "Persistent Paper Portfolio (SQLite)",
      port_sub: "Open/close Delta-Neutral paper positions, accrue simulated 8h funding at live rates, and export clean CSV/JSON",
      btn_accrue_all: "Accrue +8h Funding (All Open)",
      port_kpi_active: "Active Capital (Open)",
      port_kpi_accrued: "Total Accrued Funding",
      port_kpi_fees: "Total Fees Paid",
      port_kpi_net: "Total Net PnL",
      port_open_title: "Open New Delta-Neutral Paper Position",
      label_exchange: "Exchange",
      label_pos_name: "Position Label",
      btn_open_pos: "Open Position",
      port_list_title: "Paper Positions",
      th_label_pair: "Label / Pair",
      th_exchange: "Exchange",
      th_capital_lev: "Capital / Lev",
      th_entry_px: "Entry Price",
      th_accrued: "Accrued Funding",
      th_net_pnl: "Net PnL",
      port_ledger_title: "Recent 8-Hour Funding Accrual Ledger",
      th_time: "Settled (ICT)",
      th_payment: "Payment (USDT)",
      alerts_title: "Funding Alert Watchlist & Webhook",
      alerts_sub: "Track High APY entries or Negative Funding flip warnings with safe Discord/Telegram webhook testing",
      alerts_triggered_title: "Currently Triggered Alert Rules",
      alerts_rules_title: "Create Watchlist Alert Rule",
      ex_any: "Any Exchange (Best/Worst)",
      label_rule_type: "Condition",
      rule_high_apy: "High APY (>= threshold %)",
      rule_neg: "Negative Funding (<= threshold %)",
      label_threshold: "APY Threshold (%)",
      label_notes: "Notes",
      btn_add_alert: "Add Alert Rule",
      webhook_title: "Webhook Delivery (Discord / Telegram)",
      webhook_security_note: "Strictly allows official Discord and Telegram HTTPS endpoints only. Blocks SSRF and scrubs URLs/tokens from all responses and errors.",
      label_provider: "Provider",
      prov_none: "Disabled",
      btn_save_webhook: "Save Config",
      btn_test_webhook: "Send Live Test",
      btn_validate_webhook: "Validate Format",
      footer_disclaimer: "Educational & simulation tool only. Not financial advice · Zero Trading API Keys required.",
      about_callout: "Works immediately with zero exchange API keys. Streams real public funding data from Binance Futures, Bybit Linear, and OKX Swap with local SQLite storage.",
      btn_close: "Close",
      days_30: "30 Days (90x)",
      days_90: "90 Days (270x)",
      days_180: "180 Days (540x)",
      ph_port_label: "e.g. BTC 1x Carry",
      ph_alert_notes: "e.g. Watch for 1x Carry entry",
    },
  };

  // ------------------------------------------------------------------
  // Security & Formatting Helpers
  // ------------------------------------------------------------------
  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /** Strict numeric parser that NEVER treats 0 as falsy! */
  function parseNumOrDefault(raw, fallback) {
    if (raw === null || raw === undefined) return fallback;
    const str = String(raw).trim();
    if (str === "") return fallback;
    const n = Number(str);
    return Number.isFinite(n) ? n : fallback;
  }

  function parseOptionalNum(raw) {
    if (raw === null || raw === undefined) return null;
    const str = String(raw).trim();
    if (str === "") return null;
    const n = Number(str);
    return Number.isFinite(n) ? n : null;
  }

  function fmtUsd(val, decimals = 2) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const sign = n < 0 ? "-" : "";
    return `${sign}$${Math.abs(n).toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })}`;
  }

  function fmtSignedUsd(val, decimals = 2) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const sign = n > 0 ? "+" : n < 0 ? "-" : "";
    return `${sign}$${Math.abs(n).toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    })}`;
  }

  function fmtPrice(val, decimals = 2) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const d = n < 1 ? Math.max(decimals, 4) : n < 10 ? Math.max(decimals, 3) : decimals;
    return `$${n.toLocaleString("en-US", {
      minimumFractionDigits: d,
      maximumFractionDigits: d,
    })}`;
  }

  function fmtPct(val, decimals = 2, signed = true) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const sign = signed && n > 0 ? "+" : "";
    return `${sign}${n.toFixed(decimals)}%`;
  }

  function fmtCompactUsd(val) {
    const n = Number(val);
    if (!Number.isFinite(n) || n <= 0) return "$0";
    if (n >= 1e9) return `$${(n / 1e9).toFixed(2)}B`;
    if (n >= 1e6) return `$${(n / 1e6).toFixed(1)}M`;
    if (n >= 1e3) return `$${(n / 1e3).toFixed(0)}K`;
    return `$${n.toFixed(0)}`;
  }

  function pnlClass(val) {
    const n = Number(val);
    if (!Number.isFinite(n) || n === 0) return "";
    return n > 0 ? "pos-text" : "neg-text";
  }

  function fmtCountdown(sec) {
    const s = Math.max(0, Math.floor(sec));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const r = s % 60;
    return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
  }

  // ------------------------------------------------------------------
  // Global App State
  // ------------------------------------------------------------------
  const state = {
    lang: "th",
    activeTab: "scanner",
    scannerData: null,
    scannerExFilter: "all",
    scannerSort: "best_apy_pct",
    scannerSearch: "",
    nextFundingMs: 0,
    backtestData: null,
    riskData: null,
    portfolioData: null,
    portfolioFilter: "all",
    alertsData: null,
    charts: {},
    toastTimer: null,
  };

  function $(id) {
    return document.getElementById(id);
  }

  function showToast(msg) {
    const el = $("toastBanner");
    if (!el) return;
    el.textContent = String(msg || "");
    el.classList.add("show");
    if (state.toastTimer) clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => el.classList.remove("show"), 3200);
  }

  async function apiFetch(url, options = {}) {
    const resp = await fetch(url, options);
    const contentType = resp.headers.get("content-type") || "";
    let body = null;
    if (contentType.includes("application/json")) {
      body = await resp.json();
    } else {
      body = await resp.text();
    }
    if (!resp.ok) {
      const detail =
        (body && (body.detail || body.message || body.error)) ||
        `HTTP ${resp.status}`;
      throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }
    return body;
  }

  function getOrInitChart(id) {
    const dom = $(id);
    if (!dom || typeof window.echarts === "undefined") return null;
    if (state.charts[id]) {
      return state.charts[id];
    }
    const inst = window.echarts.init(dom, null, { renderer: "canvas" });
    state.charts[id] = inst;
    return inst;
  }

  function resizeAllCharts() {
    Object.values(state.charts).forEach((inst) => {
      try {
        if (inst && !inst.isDisposed()) inst.resize();
      } catch (_) {}
    });
  }

  // ------------------------------------------------------------------
  // i18n
  // ------------------------------------------------------------------
  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.th[key] || key;
  }

  function applyLanguage(lang) {
    state.lang = lang === "en" ? "en" : "th";
    document.documentElement.lang = state.lang;
    document.querySelectorAll(".lang-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.lang === state.lang);
    });
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (key) el.textContent = t(key);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const key = el.getAttribute("data-i18n-placeholder");
      if (key) el.setAttribute("placeholder", t(key));
    });
    updateAutoGuardLabel();
    // Re-render active sections to reflect language strings
    if (state.scannerData) renderScanner(state.scannerData);
    if (state.backtestData) renderBacktest(state.backtestData);
    if (state.riskData) renderRiskGuard(state.riskData);
    if (state.portfolioData) renderPortfolio(state.portfolioData);
    if (state.alertsData) renderAlerts(state.alertsData);
  }

  function updateAutoGuardLabel() {
    const cb = $("btAutoGuard");
    const lbl = $("btAutoGuardLabel");
    if (cb && lbl) {
      lbl.textContent = cb.checked ? t("guard_on") : t("guard_off");
    }
  }

  // ------------------------------------------------------------------
  // Navigation & Tab Switching
  // ------------------------------------------------------------------
  function switchTab(tabId) {
    state.activeTab = tabId;
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tabId);
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabId}`);
    });

    // Lazy-load tab data on first visit
    if (tabId === "backtest" && !state.backtestData) {
      runBacktest();
    } else if (tabId === "risk" && !state.riskData) {
      runRiskGuard(true);
    } else if (tabId === "portfolio" && !state.portfolioData) {
      loadPortfolio();
    } else if (tabId === "alerts" && !state.alertsData) {
      loadAlerts();
    }

    setTimeout(resizeAllCharts, 40);
  }

  function populateSymbolSelects() {
    ["btSymbol", "riskSymbol", "portSymbol", "alertSymbol"].forEach((id) => {
      const sel = $(id);
      if (!sel) return;
      sel.innerHTML = SYMBOLS.map(
        (sym) => `<option value="${escapeHtml(sym)}">${escapeHtml(sym.replace("USDT", " / USDT"))}</option>`
      ).join("");
    });
  }

  // ------------------------------------------------------------------
  // TAB 1: LIVE MULTI-EXCHANGE SCANNER
  // ------------------------------------------------------------------
  async function loadScanner(forceRefresh = false) {
    const btn = $("scannerRefreshBtn");
    if (btn) btn.disabled = true;
    try {
      const params = new URLSearchParams({
        force_refresh: forceRefresh ? "true" : "false",
        sort_by: state.scannerSort,
        order: "desc",
      });
      const data = await apiFetch(`/api/scanner?${params.toString()}`);
      state.scannerData = data;
      state.nextFundingMs = Number(data.next_funding_ms || 0);
      renderScanner(data);
      updateNavAlertBadge(data.triggered_alerts || []);
      if (forceRefresh) {
        showToast(state.lang === "th" ? "อัปเดตข้อมูล Funding Rate 3 กระดานแล้ว" : "Updated live 3-exchange funding rates");
      }
    } catch (err) {
      showToast(`Scanner Error: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function renderScanner(data) {
    const s = data.summary || {};
    const pairs = Array.isArray(data.pairs) ? data.pairs : [];

    // Topbar API status indicator
    const dot = $("dataStatusDot");
    const statusText = $("dataStatusText");
    if (dot && statusText) {
      dot.className = "status-dot";
      if (data.data_mode === "live") {
        statusText.textContent = "Live 3/3";
      } else if (data.data_mode === "live_partial") {
        dot.classList.add("partial");
        statusText.textContent = `Live ${s.online_exchanges || 0}/3`;
      } else {
        dot.classList.add("offline");
        statusText.textContent = "Offline Fallback";
      }
    }

    // KPI Cards
    const topYieldEl = $("kpiTopYield");
    topYieldEl.textContent = fmtPct(s.top_yield_apy_pct, 2);
    topYieldEl.className = `kpi-value num ${pnlClass(s.top_yield_apy_pct)}`;
    $("kpiTopYieldSub").textContent = `${s.top_yield_symbol || "—"} · ${String(s.top_yield_exchange || "").toUpperCase()}`;

    const avgEl = $("kpiAvgApy");
    avgEl.textContent = fmtPct(s.avg_market_apy_pct, 2);
    avgEl.className = `kpi-value num ${pnlClass(s.avg_market_apy_pct)}`;
    $("kpiPosRatio").textContent =
      state.lang === "th"
        ? `บวก ${s.positive_pairs || 0} / ${s.pair_count || 0} คู่`
        : `${s.positive_pairs || 0} / ${s.pair_count || 0} pairs positive`;

    $("kpiTopSpread").textContent = fmtPct(s.top_spread_apy_pct, 2, false);
    $("kpiTopSpreadSub").textContent = `${s.top_spread_symbol || "—"} (Max - Min APY)`;
    $("kpiNextTime").textContent = `${data.next_funding_ict || "—"} (8h Cycle)`;
    $("scannerUpdatedTag").textContent = `${data.updated_at || ""}`;

    // Exchange health badges
    const healthEl = $("exchangeHealthBadges");
    if (healthEl && data.exchange_health) {
      healthEl.innerHTML = ["binance", "bybit", "okx"]
        .map((ex) => {
          const h = data.exchange_health[ex] || {};
          const st = h.status || "offline";
          const cls = st === "online" ? "" : st === "offline_fallback" ? "fallback" : "offline";
          const ms = st === "online" ? ` ${h.latency_ms}ms` : "";
          return `<span class="ex-badge ${cls}"><span class="dot"></span>${escapeHtml(ex.toUpperCase())}${escapeHtml(ms)}</span>`;
        })
        .join("");
    }

    // Filter + Sort for table display
    const q = state.scannerSearch.trim().toUpperCase();
    const filtered = pairs.filter((p) => {
      if (q && !p.symbol.includes(q) && !p.base.includes(q) && !p.name.toUpperCase().includes(q)) {
        return false;
      }
      if (state.scannerExFilter !== "all") {
        const exObj = p.exchanges && p.exchanges[state.scannerExFilter];
        if (!exObj || !exObj.available) return false;
      }
      return true;
    });

    filtered.sort((a, b) => Number(b[state.scannerSort] || 0) - Number(a[state.scannerSort] || 0));

    // Render Table
    const tbody = $("scannerTableBody");
    if (!filtered.length) {
      tbody.innerHTML = `<tr><td colspan="10" class="empty-cell">${escapeHtml(
        state.lang === "th" ? "ไม่พบคู่เหรียญที่ค้นหา" : "No matching pairs"
      )}</td></tr>`;
    } else {
      tbody.innerHTML = filtered
        .map((p) => {
          const fmtExCell = (exKey) => {
            const obj = p.exchanges[exKey];
            if (!obj || !obj.available) return `<td class="num-col muted-note">—</td>`;
            const cls = pnlClass(obj.apy_pct);
            return `<td class="num-col ${cls}"><span class="rate-bold">${escapeHtml(fmtPct(obj.apy_pct, 2))}</span><span class="sub-val">${escapeHtml(fmtPct(obj.funding_rate_pct, 4))}</span></td>`;
          };
          const stabW = Math.max(0, Math.min(100, Number(p.stability_score || 0)));
          return `
            <tr>
              <td>
                <div class="pair-cell">
                  <span class="pair-sym">${escapeHtml(p.base)}/USDT</span>
                  <span class="pair-name">${escapeHtml(p.name)}</span>
                </div>
              </td>
              <td class="num-col">
                <span>${escapeHtml(fmtPrice(p.mark_price, p.decimals))}</span>
                <span class="sub-val ${pnlClass(p.basis_pct)}">${escapeHtml(fmtPct(p.basis_pct, 3))}</span>
              </td>
              ${fmtExCell("binance")}
              ${fmtExCell("bybit")}
              ${fmtExCell("okx")}
              <td class="num-col">
                <span class="rate-bold ${pnlClass(p.best_apy_pct)}">${escapeHtml(fmtPct(p.best_apy_pct, 2))}</span>
                <span class="sub-val">${escapeHtml(p.best_exchange.toUpperCase())} · Δ${escapeHtml(p.exchange_spread_apy_pct.toFixed(1))}%</span>
              </td>
              <td class="num-col">
                <span class="${pnlClass(p.avg_7d_apy)}">${escapeHtml(fmtPct(p.avg_7d_apy, 1))}</span>
                <span class="sub-val ${pnlClass(p.avg_30d_apy)}">30d: ${escapeHtml(fmtPct(p.avg_30d_apy, 1))}</span>
              </td>
              <td class="num-col">
                <div class="stability-wrap">
                  <div class="stability-bar"><div class="stability-fill" style="width:${stabW}%"></div></div>
                  <span>${escapeHtml(Number(p.stability_score).toFixed(0))}</span>
                </div>
              </td>
              <td class="num-col">
                <span>${escapeHtml(fmtCompactUsd(p.total_oi_usd))}</span>
                <span class="sub-val">${escapeHtml(fmtCompactUsd(p.total_volume_24h_usd))}</span>
              </td>
              <td class="action-col">
                <div class="row-actions">
                  <button class="btn btn-outline btn-xs" data-act="bt" data-sym="${escapeHtml(p.symbol)}" type="button">BT</button>
                  <button class="btn btn-outline btn-xs" data-act="risk" data-sym="${escapeHtml(p.symbol)}" type="button">Risk</button>
                  <button class="btn btn-primary btn-xs" data-act="paper" data-sym="${escapeHtml(p.symbol)}" data-ex="${escapeHtml(p.best_exchange)}" type="button">+Paper</button>
                </div>
              </td>
            </tr>
          `;
        })
        .join("");
    }

    renderScannerCharts(pairs);
  }

  function renderScannerCharts(pairs) {
    const topYield = [...pairs].sort((a, b) => b.best_apy_pct - a.best_apy_pct).slice(0, 10);

    // Chart 1: Top Yield Ranking Bar (Live Best APY vs 30-Day Avg APY)
    const c1 = getOrInitChart("chartScannerYield");
    if (c1) {
      c1.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            trigger: "axis",
            axisPointer: { type: "shadow" },
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
          },
          legend: {
            top: 0,
            right: 4,
            itemWidth: 10,
            itemHeight: 10,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 11.5, color: COLORS.muted },
          },
          grid: { left: 46, right: 14, top: 30, bottom: 28 },
          xAxis: {
            type: "category",
            data: topYield.map((p) => p.base),
            axisLine: { lineStyle: { color: COLORS.border } },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: 11.5, color: COLORS.slate },
          },
          yAxis: {
            type: "value",
            axisLabel: {
              fontFamily: FONT_FAMILY,
              fontSize: 11,
              color: COLORS.muted,
              formatter: "{value}%",
            },
            splitLine: { lineStyle: { color: COLORS.gridLine } },
          },
          series: [
            {
              name: state.lang === "th" ? "Best APY ล่าสุด" : "Live Best APY",
              type: "bar",
              barMaxWidth: 18,
              data: topYield.map((p) => ({
                value: p.best_apy_pct,
                itemStyle: {
                  color: p.best_apy_pct >= 0 ? COLORS.cobalt : COLORS.neg,
                  borderRadius: p.best_apy_pct >= 0 ? [3, 3, 0, 0] : [0, 0, 3, 3],
                },
              })),
            },
            {
              name: state.lang === "th" ? "เฉลี่ย 30 วัน" : "30D Avg APY",
              type: "bar",
              barMaxWidth: 14,
              data: topYield.map((p) => p.avg_30d_apy),
              itemStyle: { color: "#94A3B8", borderRadius: [3, 3, 0, 0] },
            },
          ],
        },
        true
      );
    }

    // Chart 2: Multi-Exchange Comparison Grouped Bar (Binance vs Bybit vs OKX)
    const topEx = [...pairs].sort((a, b) => b.total_oi_usd - a.total_oi_usd).slice(0, 8);
    const c2 = getOrInitChart("chartScannerExchanges");
    if (c2) {
      const getVal = (p, ex) =>
        p.exchanges[ex] && p.exchanges[ex].available ? p.exchanges[ex].apy_pct : 0;
      c2.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            trigger: "axis",
            axisPointer: { type: "shadow" },
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
          },
          legend: {
            top: 0,
            right: 4,
            itemWidth: 10,
            itemHeight: 10,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 11.5, color: COLORS.muted },
          },
          grid: { left: 46, right: 14, top: 30, bottom: 28 },
          xAxis: {
            type: "category",
            data: topEx.map((p) => p.base),
            axisLine: { lineStyle: { color: COLORS.border } },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: 11.5, color: COLORS.slate },
          },
          yAxis: {
            type: "value",
            axisLabel: {
              fontFamily: FONT_FAMILY,
              fontSize: 11,
              color: COLORS.muted,
              formatter: "{value}%",
            },
            splitLine: { lineStyle: { color: COLORS.gridLine } },
          },
          series: [
            {
              name: "Binance",
              type: "bar",
              barMaxWidth: 12,
              itemStyle: { color: COLORS.cobalt, borderRadius: [3, 3, 0, 0] },
              data: topEx.map((p) => getVal(p, "binance")),
            },
            {
              name: "Bybit",
              type: "bar",
              barMaxWidth: 12,
              itemStyle: { color: COLORS.pos, borderRadius: [3, 3, 0, 0] },
              data: topEx.map((p) => getVal(p, "bybit")),
            },
            {
              name: "OKX",
              type: "bar",
              barMaxWidth: 12,
              itemStyle: { color: "#64748B", borderRadius: [3, 3, 0, 0] },
              data: topEx.map((p) => getVal(p, "okx")),
            },
          ],
        },
        true
      );
    }
  }

  // ------------------------------------------------------------------
  // TAB 2: 180-DAY HISTORICAL FUNDING BACKTESTER
  // ------------------------------------------------------------------
  async function runBacktest() {
    const btn = $("btRunBtn");
    if (btn) btn.disabled = true;
    try {
      const payload = {
        symbol: $("btSymbol").value,
        days: parseNumOrDefault($("btDays").value, 180),
        capital_usdt: parseNumOrDefault($("btCapital").value, 10000),
        leverage: parseNumOrDefault($("btLeverage").value, 1.0),
        spot_fee_bps: parseNumOrDefault($("btSpotFee").value, 10),
        perp_fee_bps: parseNumOrDefault($("btPerpFee").value, 5),
        slippage_bps: parseNumOrDefault($("btSlippage").value, 3),
        auto_guard: Boolean($("btAutoGuard").checked),
      };
      const data = await apiFetch("/api/backtest", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      state.backtestData = data;
      renderBacktest(data);
    } catch (err) {
      showToast(`Backtest Error: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function renderBacktest(data) {
    const meta = data.meta;
    const active = data.active_summary;
    const stats = data.funding_stats;
    const cmp = data.comparison;

    $("btSourceTag").textContent =
      meta.funding_source === "binance_live"
        ? `Binance Live · ${meta.settlements_count} settlements`
        : `Offline Fallback · ${meta.settlements_count} settlements`;

    const npEl = $("btNetProfit");
    npEl.textContent = fmtSignedUsd(active.net_profit_usdt, 2);
    npEl.className = `kpi-value num ${pnlClass(active.net_profit_usdt)}`;
    $("btNetRoi").textContent = `ROI ${fmtPct(active.net_roi_pct, 2)} · Final ${fmtUsd(active.final_equity_usdt)}`;

    const apyEl = $("btNetApy");
    apyEl.textContent = fmtPct(active.annualized_apy_pct, 2);
    apyEl.className = `kpi-value num ${pnlClass(active.annualized_apy_pct)}`;
    $("btAlphaBh").textContent = `vs Buy&Hold: ${fmtPct(cmp.alpha_vs_buy_hold_pct, 2)} alpha`;

    $("btTotalFees").textContent = fmtUsd(active.total_fees_usdt, 2);
    $("btBreakEven").textContent =
      active.break_even_days === null
        ? state.lang === "th" ? "ไม่คืนทุน (Funding รวมติดลบ)" : "N/A (negative net funding)"
        : state.lang === "th"
          ? `คืนทุนค่าธรรมเนียม ~${active.break_even_days} วัน`
          : `Break-even ~${active.break_even_days} days`;

    $("btMaxDd").textContent = `-${Number(active.max_drawdown_pct).toFixed(2)}%`;
    $("btPosPct").textContent =
      state.lang === "th"
        ? `รอบบวก ${stats.positive_pct}% (${stats.positive_count}/${stats.total_settlements})`
        : `${stats.positive_pct}% positive (${stats.positive_count}/${stats.total_settlements})`;

    $("btDateRangeMeta").textContent = `${meta.symbol} · ${meta.start_date} → ${meta.end_date}`;
    $("btSettlementsCount").textContent = `${stats.total_settlements} × 8h`;

    // 3-Strategy Comparison Table
    const rows = [
      {
        name:
          state.lang === "th"
            ? `Delta-Neutral Auto-Guard (${meta.leverage}x)${meta.auto_guard ? " [เลือกอยู่]" : ""}`
            : `Delta-Neutral Auto-Guard (${meta.leverage}x)${meta.auto_guard ? " [Active]" : ""}`,
        s: cmp.guarded,
        note: `In-market ${cmp.guarded.in_market_pct}% · Switches ${cmp.guarded.guard_switches}${cmp.guarded.liquidation_events ? ` · Liq ${cmp.guarded.liquidation_events}` : ""}`,
      },
      {
        name:
          state.lang === "th"
            ? `Delta-Neutral Always-On (${meta.leverage}x)${!meta.auto_guard ? " [เลือกอยู่]" : ""}`
            : `Delta-Neutral Always-On (${meta.leverage}x)${!meta.auto_guard ? " [Active]" : ""}`,
        s: cmp.always_on,
        note: `In-market 100% · Gross ${fmtSignedUsd(cmp.always_on.gross_funding_usdt)}${cmp.always_on.liquidation_events ? ` · Liq ${cmp.always_on.liquidation_events}` : ""}`,
      },
      {
        name: state.lang === "th" ? "Buy & Hold Spot (ถือเหรียญ 100%)" : "Buy & Hold Spot (100% Long)",
        s: cmp.buy_and_hold,
        note: `Spot ${fmtPct(cmp.buy_and_hold.spot_price_change_pct, 2)} (${fmtPrice(cmp.buy_and_hold.start_price)} → ${fmtPrice(cmp.buy_and_hold.end_price)})`,
      },
    ];

    $("btCompareBody").innerHTML = rows
      .map(
        (r) => `
      <tr>
        <td><strong>${escapeHtml(r.name)}</strong></td>
        <td class="num-col">${escapeHtml(fmtUsd(r.s.final_equity_usdt))}</td>
        <td class="num-col ${pnlClass(r.s.net_profit_usdt)}"><strong>${escapeHtml(fmtSignedUsd(r.s.net_profit_usdt))}</strong></td>
        <td class="num-col ${pnlClass(r.s.net_roi_pct)}">${escapeHtml(fmtPct(r.s.net_roi_pct, 2))}</td>
        <td class="num-col ${pnlClass(r.s.annualized_apy_pct)}">${escapeHtml(fmtPct(r.s.annualized_apy_pct, 2))}</td>
        <td class="num-col">${escapeHtml(fmtUsd(r.s.total_fees_usdt))}</td>
        <td class="num-col neg-text">-${escapeHtml(Number(r.s.max_drawdown_pct).toFixed(2))}%</td>
        <td class="muted-note">${escapeHtml(r.note)}</td>
      </tr>
    `
      )
      .join("");

    renderBacktestCharts(data);
  }

  function renderBacktestCharts(data) {
    const ser = data.series;
    const hm = data.monthly_heatmap;
    const stats = data.funding_stats;
    const shortDates = ser.dates.map((d) => d.slice(0, 10));

    // Chart 3: Equity Curve vs Buy & Hold Line Chart
    const cEq = getOrInitChart("chartBacktestEquity");
    if (cEq) {
      cEq.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            trigger: "axis",
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
          },
          legend: {
            top: 0,
            right: 8,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 11.5, color: COLORS.slate },
          },
          grid: { left: 64, right: 16, top: 34, bottom: 28 },
          xAxis: {
            type: "category",
            data: shortDates,
            boundaryGap: false,
            axisLine: { lineStyle: { color: COLORS.border } },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: 11, color: COLORS.muted },
          },
          yAxis: {
            type: "value",
            scale: true,
            axisLabel: {
              fontFamily: FONT_FAMILY,
              fontSize: 11,
              color: COLORS.muted,
              formatter: (v) => `$${Number(v).toLocaleString("en-US", { maximumFractionDigits: 0 })}`,
            },
            splitLine: { lineStyle: { color: COLORS.gridLine } },
          },
          series: [
            {
              name: "Auto-Guard DN",
              type: "line",
              showSymbol: false,
              lineStyle: { width: 2.4, color: COLORS.cobalt },
              itemStyle: { color: COLORS.cobalt },
              data: ser.equity_guarded,
            },
            {
              name: "Always-On DN",
              type: "line",
              showSymbol: false,
              lineStyle: { width: 2, color: COLORS.pos },
              itemStyle: { color: COLORS.pos },
              data: ser.equity_always_on,
            },
            {
              name: "Buy & Hold Spot",
              type: "line",
              showSymbol: false,
              lineStyle: { width: 1.6, type: "dashed", color: "#64748B" },
              itemStyle: { color: "#64748B" },
              data: ser.equity_buy_hold,
            },
          ],
        },
        true
      );
    }

    // Chart 4: Monthly Funding Heatmap
    const cHm = getOrInitChart("chartBacktestHeatmap");
    if (cHm) {
      const bound = Math.max(15, Math.abs(hm.max_apy || 15), Math.abs(hm.min_apy || 15));
      const matrix = hm.cells.map((c) => [c.bucket_idx, c.month_idx, c.apy_pct]);
      cHm.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            position: "top",
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
            formatter: (p) => {
              const cell = hm.cells.find(
                (c) => c.bucket_idx === p.data[0] && c.month_idx === p.data[1]
              );
              if (!cell) return "";
              return `<strong>${escapeHtml(cell.month)} · ${escapeHtml(cell.bucket)}</strong><br/>APY: ${fmtPct(cell.apy_pct, 2)}<br/>Avg 8h: ${cell.avg_rate_bps} bps (${cell.count} settles)`;
            },
          },
          grid: { left: 68, right: 16, top: 12, bottom: 44 },
          xAxis: {
            type: "category",
            data: hm.buckets,
            splitArea: { show: true },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: 11, color: COLORS.slate },
          },
          yAxis: {
            type: "category",
            data: hm.months,
            splitArea: { show: true },
            axisLabel: { fontFamily: FONT_FAMILY, fontSize: 11, color: COLORS.slate },
          },
          visualMap: {
            min: -bound,
            max: bound,
            calculable: false,
            orient: "horizontal",
            left: "center",
            bottom: 0,
            itemWidth: 12,
            itemHeight: 110,
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 10.5, color: COLORS.muted },
            inRange: {
              color: ["#B91C1C", "#FCA5A5", "#F3F4F6", "#A7F3D0", "#047857"],
            },
          },
          series: [
            {
              name: "Funding APY %",
              type: "heatmap",
              data: matrix,
              label: {
                show: true,
                fontFamily: FONT_FAMILY,
                fontSize: 10.5,
                formatter: (p) => `${Number(p.data[2]).toFixed(1)}%`,
              },
              itemStyle: { borderColor: "#FFFFFF", borderWidth: 2, borderRadius: 3 },
            },
          ],
        },
        true
      );
    }

    // Chart 5: Positive vs Negative Settlement Donut
    const cDonut = getOrInitChart("chartBacktestDonut");
    if (cDonut) {
      cDonut.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          tooltip: {
            trigger: "item",
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 12 },
            formatter: "{b}: {c} ({d}%)",
          },
          legend: {
            bottom: 4,
            left: "center",
            textStyle: { fontFamily: FONT_FAMILY, fontSize: 11.5, color: COLORS.slate },
          },
          series: [
            {
              name: "Settlements",
              type: "pie",
              radius: ["52%", "76%"],
              center: ["50%", "44%"],
              avoidLabelOverlap: true,
              itemStyle: { borderColor: "#FFFFFF", borderWidth: 2, borderRadius: 4 },
              label: {
                show: true,
                position: "center",
                formatter: () => `${stats.positive_pct}%\n${state.lang === "th" ? "รอบบวก" : "Positive"}`,
                fontFamily: FONT_FAMILY,
                fontSize: 15,
                fontWeight: 700,
                color: COLORS.text,
              },
              data: [
                {
                  value: stats.positive_count,
                  name: state.lang === "th" ? "รับดอกเบี้ย (+)" : "Positive (+)",
                  itemStyle: { color: COLORS.pos },
                },
                {
                  value: stats.negative_count,
                  name: state.lang === "th" ? "จ่ายดอกเบี้ย (-)" : "Negative (-)",
                  itemStyle: { color: COLORS.neg },
                },
                ...(stats.zero_count > 0
                  ? [
                      {
                        value: stats.zero_count,
                        name: "0%",
                        itemStyle: { color: "#CBD5E1" },
                      },
                    ]
                  : []),
              ],
            },
          ],
        },
        true
      );
    }
  }

  // ------------------------------------------------------------------
  // TAB 3: RISK & LIQUIDATION GUARD CALCULATOR
  // ------------------------------------------------------------------
  async function runRiskGuard(useLiveDefaults = false) {
    const btn = $("riskCalcBtn");
    if (btn) btn.disabled = true;
    try {
      const payload = {
        symbol: $("riskSymbol").value,
        capital_usdt: parseNumOrDefault($("riskCapital").value, 10000),
        leverage: parseNumOrDefault($("riskLeverage").value, 1.0),
        entry_price: useLiveDefaults ? null : parseOptionalNum($("riskEntryPrice").value),
        funding_rate_8h_pct: useLiveDefaults ? null : parseOptionalNum($("riskRate8h").value),
        spot_fee_bps: parseNumOrDefault($("riskSpotFee").value, 10),
        perp_fee_bps: parseNumOrDefault($("riskPerpFee").value, 5),
        slippage_bps: parseNumOrDefault($("riskSlippage").value, 3),
      };
      const data = await apiFetch("/api/risk-guard", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      state.riskData = data;
      if (useLiveDefaults) {
        $("riskEntryPrice").value = data.selected.entry_price;
        $("riskRate8h").value = data.funding_rate_8h_pct;
      }
      renderRiskGuard(data);
    } catch (err) {
      showToast(`Risk Guard Error: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  function renderRiskGuard(data) {
    const sel = data.selected;
    const tier = sel.risk_tier;
    const snap = data.market_snapshot || {};

    $("riskLiveMeta").textContent = `${data.symbol} · Live ${fmtPrice(snap.mark_price || sel.entry_price)}`;

    const banner = $("riskTierBanner");
    banner.className = `card risk-tier-banner tier-${tier.severity}`;
    $("riskTierPill").textContent = state.lang === "th" ? tier.label_th : tier.label;
    $("riskTierDesc").textContent = state.lang === "th" ? tier.guidance_th : tier.guidance_en;

    const apyEl = $("riskEstNetApy");
    apyEl.textContent = fmtPct(sel.net_apy_pct, 2);
    apyEl.className = `kpi-value num ${pnlClass(sel.net_apy_pct)}`;

    $("riskSpotAlloc").textContent = fmtUsd(sel.spot_allocation_usdt, 2);
    $("riskSpotSub").textContent = `${sel.spot_weight_pct}% · ${sel.coin_qty} ${data.base}`;

    $("riskPerpAlloc").textContent = fmtUsd(sel.perp_collateral_usdt, 2);
    $("riskPerpSub").textContent = `${sel.perp_weight_pct}% (${sel.leverage}x Short)`;

    $("riskLiqPrice").textContent = fmtPrice(sel.liquidation_price);
    $("riskSurgeBuffer").textContent = `+${sel.surge_buffer_pct}% ${state.lang === "th" ? "ก่อนแตก" : "surge buffer"}`;

    $("riskBreakEven").textContent =
      sel.break_even_days === null
        ? "∞"
        : `${sel.break_even_days} ${state.lang === "th" ? "วัน" : "days"}`;
    $("riskRtFee").textContent = `${state.lang === "th" ? "ค่าธรรมเนียมไป-กลับ" : "Round-trip"} ${fmtUsd(sel.round_trip_cost_usdt)}`;
    $("riskRebalanceTrigger").textContent = `${state.lang === "th" ? "จุดเตือนเติม Margin" : "Rebalance alert"}: ${fmtPrice(sel.rebalance_trigger_price)} (+${sel.rebalance_trigger_pct}%)`;

    // Tier Comparison Table
    $("riskTierTableBody").innerHTML = data.tier_comparison
      .map((row) => {
        const pillCls =
          row.risk_tier.severity === "safe"
            ? "pill-safe"
            : row.risk_tier.severity === "caution"
              ? "pill-caution"
              : "pill-danger";
        return `
          <tr>
            <td><strong>${escapeHtml(row.leverage)}x</strong></td>
            <td class="num-col">${escapeHtml(row.spot_weight_pct)}% / ${escapeHtml(row.perp_weight_pct)}%</td>
            <td class="num-col neg-text">${escapeHtml(fmtPrice(row.liquidation_price))}</td>
            <td class="num-col">+${escapeHtml(row.surge_buffer_pct)}%</td>
            <td class="num-col ${pnlClass(row.net_apy_pct)}">${escapeHtml(fmtPct(row.net_apy_pct, 2))}</td>
            <td><span class="pill ${pillCls}">${escapeHtml(row.risk_tier.label)}</span></td>
          </tr>
        `;
      })
      .join("");

    // Stress Test Table
    $("riskStressTableBody").innerHTML = data.stress_scenarios
      .map((row) => {
        const stBadge = row.liquidated
          ? `<span class="pill pill-danger">LIQUIDATED</span>`
          : `<span class="pill pill-safe">${escapeHtml(state.lang === "th" ? "ปลอดภัย" : "SAFE")}</span>`;
        return `
          <tr>
            <td class="num"><strong>${escapeHtml(fmtPct(row.move_pct, 0))}</strong></td>
            <td class="num-col">${escapeHtml(fmtPrice(row.simulated_price))}</td>
            <td class="num-col ${pnlClass(row.spot_pnl_usdt)}">${escapeHtml(fmtSignedUsd(row.spot_pnl_usdt, 0))}</td>
            <td class="num-col ${pnlClass(row.perp_pnl_usdt)}">${escapeHtml(fmtSignedUsd(row.perp_pnl_usdt, 0))}</td>
            <td class="num-col ${pnlClass(row.net_delta_pnl_usdt)}"><strong>${escapeHtml(fmtSignedUsd(row.net_delta_pnl_usdt, 0))}</strong></td>
            <td>${stBadge}</td>
          </tr>
        `;
      })
      .join("");

    // Chart 6: Liquidation Buffer Gauge
    const cGauge = getOrInitChart("chartRiskGauge");
    if (cGauge) {
      const bufVal = Math.min(100, Math.max(0, Number(sel.surge_buffer_pct || 0)));
      cGauge.setOption(
        {
          textStyle: { fontFamily: FONT_FAMILY, color: COLORS.text },
          series: [
            {
              type: "gauge",
              startAngle: 185,
              endAngle: -5,
              min: 0,
              max: 100,
              center: ["50%", "54%"],
              radius: "88%",
              axisLine: {
                lineStyle: {
                  width: 15,
                  color: [
                    [0.38, COLORS.neg],
                    [0.65, COLORS.warn],
                    [1, COLORS.pos],
                  ],
                },
              },
              pointer: {
                width: 4,
                length: "48%",
                itemStyle: { color: COLORS.text },
              },
              axisTick: { distance: -15, length: 5, lineStyle: { color: "#FFFFFF", width: 1 } },
              splitLine: { distance: -15, length: 15, lineStyle: { color: "#FFFFFF", width: 2 } },
              axisLabel: {
                color: COLORS.muted,
                distance: 20,
                fontSize: 11,
                fontFamily: FONT_FAMILY,
                formatter: "{value}%",
              },
              detail: {
                valueAnimation: true,
                formatter: (v) => `+${Number(v).toFixed(1)}%`,
                color: COLORS.text,
                fontFamily: FONT_FAMILY,
                fontSize: 22,
                fontWeight: 700,
                offsetCenter: [0, "40%"],
              },
              title: {
                offsetCenter: [0, "65%"],
                fontSize: 12,
                fontFamily: FONT_FAMILY,
                color: COLORS.muted,
              },
              data: [
                {
                  value: bufVal,
                  name: state.lang === "th" ? "ระยะราคาพุ่งก่อนขา Short แตก" : "Short Surge Buffer",
                },
              ],
            },
          ],
        },
        true
      );
    }
  }

  // ------------------------------------------------------------------
  // TAB 4: PAPER PORTFOLIO (SQLite)
  // ------------------------------------------------------------------
  async function loadPortfolio() {
    try {
      const data = await apiFetch("/api/portfolio");
      state.portfolioData = data;
      renderPortfolio(data);
    } catch (err) {
      showToast(`Portfolio Error: ${err.message}`);
    }
  }

  function renderPortfolio(data) {
    const s = data.summary || {};
    const positions = (data.positions || []).filter((p) =>
      state.portfolioFilter === "all" ? true : p.status === state.portfolioFilter
    );
    const accruals = data.accruals || [];

    $("portActiveCap").textContent = fmtUsd(s.active_capital_usdt || 0);
    $("portOpenCount").textContent =
      state.lang === "th" ? `${s.open_count || 0} โพสิชันเปิด` : `${s.open_count || 0} open positions`;

    const accEl = $("portTotalAccrued");
    accEl.textContent = fmtSignedUsd(s.total_accrued_funding_usdt || 0, 2);
    accEl.className = `kpi-value num ${pnlClass(s.total_accrued_funding_usdt)}`;
    $("portSettlements").textContent =
      state.lang === "th" ? `${s.total_settlements || 0} รอบจ่าย` : `${s.total_settlements || 0} settlements`;

    $("portTotalFees").textContent = fmtUsd(s.total_fees_usdt || 0, 2);
    $("portNotional").textContent = `Notional ${fmtUsd(s.active_notional_usdt || 0, 0)}`;

    const netEl = $("portNetPnl");
    netEl.textContent = fmtSignedUsd(s.total_net_pnl_usdt || 0, 2);
    netEl.className = `kpi-value num ${pnlClass(s.total_net_pnl_usdt)}`;
    $("portClosedCount").textContent =
      state.lang === "th" ? `${s.closed_count || 0} โพสิชันปิดแล้ว` : `${s.closed_count || 0} closed`;

    // Positions table
    const pBody = $("portPositionsBody");
    if (!positions.length) {
      pBody.innerHTML = `<tr><td colspan="9" class="empty-cell">${escapeHtml(
        state.lang === "th" ? "ยังไม่มีโพสิชันจำลอง — เปิดโพสิชันแรกด้านบนได้เลย" : "No paper positions yet"
      )}</td></tr>`;
    } else {
      pBody.innerHTML = positions
        .map((p) => {
          const isOpen = p.status === "open";
          const statusBadge = isOpen
            ? `<span class="pill pill-cobalt">OPEN</span>`
            : `<span class="pill pill-neutral">CLOSED</span>`;
          const actions = isOpen
            ? `
              <button class="btn btn-outline btn-xs" data-pact="accrue" data-pid="${p.id}" type="button">+8h</button>
              <button class="btn btn-outline btn-xs" data-pact="close" data-pid="${p.id}" type="button">${escapeHtml(state.lang === "th" ? "ปิด" : "Close")}</button>
              <button class="btn btn-danger-outline btn-xs" data-pact="del" data-pid="${p.id}" type="button">${escapeHtml(state.lang === "th" ? "ลบ" : "Del")}</button>
            `
            : `<button class="btn btn-danger-outline btn-xs" data-pact="del" data-pid="${p.id}" type="button">${escapeHtml(state.lang === "th" ? "ลบ" : "Del")}</button>`;
          return `
            <tr>
              <td>
                <div class="pair-cell">
                  <span class="pair-sym">${escapeHtml(p.label)}</span>
                  <span class="pair-name">${escapeHtml(p.symbol)} · ${escapeHtml(p.opened_at)}</span>
                </div>
              </td>
              <td>${escapeHtml(p.exchange.toUpperCase())}</td>
              <td class="num-col">${escapeHtml(fmtUsd(p.capital_usdt, 0))}<span class="sub-val">${escapeHtml(p.leverage)}x · N=${escapeHtml(fmtUsd(p.notional_usdt, 0))}</span></td>
              <td class="num-col">${escapeHtml(fmtPrice(p.entry_price))}</td>
              <td class="num-col ${pnlClass(p.accrued_funding_usdt)}">${escapeHtml(fmtSignedUsd(p.accrued_funding_usdt, 2))}<span class="sub-val">${escapeHtml(p.settlements_count)}x 8h</span></td>
              <td class="num-col">${escapeHtml(fmtUsd(p.entry_fee_usdt + p.exit_fee_usdt, 2))}</td>
              <td class="num-col ${pnlClass(p.net_pnl_usdt)}"><strong>${escapeHtml(fmtSignedUsd(p.net_pnl_usdt, 2))}</strong><span class="sub-val">${escapeHtml(fmtPct(p.net_roi_pct, 2))}</span></td>
              <td>${statusBadge}</td>
              <td class="action-col"><div class="row-actions">${actions}</div></td>
            </tr>
          `;
        })
        .join("");
    }

    // Accruals ledger
    const aBody = $("portAccrualsBody");
    if (!accruals.length) {
      aBody.innerHTML = `<tr><td colspan="6" class="empty-cell">${escapeHtml(
        state.lang === "th" ? "ยังไม่มีประวัติการรับรอบ Funding" : "No funding accruals yet"
      )}</td></tr>`;
    } else {
      aBody.innerHTML = accruals
        .slice(0, 30)
        .map(
          (a) => `
        <tr>
          <td class="num">${escapeHtml(a.settled_at)}</td>
          <td><strong>${escapeHtml(a.symbol)}</strong></td>
          <td>${escapeHtml(a.exchange.toUpperCase())}</td>
          <td class="num-col ${pnlClass(a.funding_rate)}">${escapeHtml(fmtPct(a.funding_rate_pct, 4))}</td>
          <td class="num-col">${escapeHtml(fmtPrice(a.mark_price))}</td>
          <td class="num-col ${pnlClass(a.payment_usdt)}"><strong>${escapeHtml(fmtSignedUsd(a.payment_usdt, 4))}</strong></td>
        </tr>
      `
        )
        .join("");
    }
  }

  async function openPaperPosition() {
    const btn = $("portOpenBtn");
    if (btn) btn.disabled = true;
    try {
      const payload = {
        symbol: $("portSymbol").value,
        exchange: $("portExchange").value,
        capital_usdt: parseNumOrDefault($("portCapital").value, 5000),
        leverage: parseNumOrDefault($("portLeverage").value, 1.0),
        spot_fee_bps: parseNumOrDefault($("portSpotFee").value, 10),
        perp_fee_bps: parseNumOrDefault($("portPerpFee").value, 5),
        slippage_bps: 3,
        label: $("portLabel").value.trim(),
      };
      await apiFetch("/api/portfolio/positions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      $("portLabel").value = "";
      await loadPortfolio();
      showToast(state.lang === "th" ? "เปิดโพสิชันจำลองเรียบร้อยแล้ว" : "Paper position opened");
    } catch (err) {
      showToast(`Error: ${err.message}`);
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  // ------------------------------------------------------------------
  // TAB 5: ALERT WATCHLIST & SECURE WEBHOOK
  // ------------------------------------------------------------------
  function updateNavAlertBadge(triggered) {
    const badge = $("navAlertBadge");
    if (!badge) return;
    const count = Array.isArray(triggered) ? triggered.length : 0;
    badge.textContent = String(count);
    badge.classList.toggle("hidden", count === 0);
  }

  async function loadAlerts() {
    try {
      const data = await apiFetch("/api/alerts");
      state.alertsData = data;
      renderAlerts(data);
      updateNavAlertBadge(data.triggered || []);
    } catch (err) {
      showToast(`Alerts Error: ${err.message}`);
    }
  }

  function renderAlerts(data) {
    const triggered = data.triggered || [];
    const rules = data.alerts || [];
    const wh = data.webhook || {};

    const trigCard = $("triggeredAlertsCard");
    const trigList = $("triggeredAlertsList");
    if (triggered.length) {
      trigCard.classList.remove("hidden");
      trigList.innerHTML = triggered
        .map(
          (tr) => `
        <div class="triggered-chip">
          <strong>${escapeHtml(tr.symbol)}</strong>
          <span>${escapeHtml(tr.exchange.toUpperCase())}</span>
          <span class="num ${pnlClass(tr.current_apy_pct)}"><strong>${escapeHtml(fmtPct(tr.current_apy_pct, 2))}</strong></span>
          <span class="muted-note">(${tr.rule_type === "high_apy" ? ">=" : "<="} ${escapeHtml(tr.threshold_apy_pct)}%)</span>
        </div>
      `
        )
        .join("");
    } else {
      trigCard.classList.add("hidden");
      trigList.innerHTML = "";
    }

    const listEl = $("alertRulesList");
    if (!rules.length) {
      listEl.innerHTML = `<div class="muted-note">${escapeHtml(
        state.lang === "th" ? "ยังไม่มีกฎแจ้งเตือน — เพิ่มคู่เหรียญที่ต้องการเฝ้าจับตาด้านบน" : "No alert rules configured yet"
      )}</div>`;
    } else {
      listEl.innerHTML = rules
        .map((r) => {
          const condTxt =
            r.rule_type === "high_apy"
              ? `APY >= ${r.threshold_apy_pct}%`
              : `APY <= ${r.threshold_apy_pct}%`;
          const exTxt = r.exchange === "any" ? "ANY" : r.exchange.toUpperCase();
          return `
            <div class="alert-rule-item">
              <div class="alert-rule-main">
                <div class="alert-rule-title">
                  ${escapeHtml(r.symbol)} · ${escapeHtml(exTxt)} · <span class="num">${escapeHtml(condTxt)}</span>
                </div>
                <div class="alert-rule-sub">
                  ${r.notes ? `${escapeHtml(r.notes)} · ` : ""}${r.last_triggered_at ? `Triggered: ${escapeHtml(r.last_triggered_at)}` : escapeHtml(r.created_at)}
                </div>
              </div>
              <div class="row-actions">
                <button class="btn btn-outline btn-xs" data-aact="toggle" data-aid="${r.id}" data-en="${r.enabled ? "0" : "1"}" type="button">
                  ${r.enabled ? "ON" : "OFF"}
                </button>
                <button class="btn btn-danger-outline btn-xs" data-aact="del" data-aid="${r.id}" type="button">
                  ${escapeHtml(state.lang === "th" ? "ลบ" : "Del")}
                </button>
              </div>
            </div>
          `;
        })
        .join("");
    }

    // Webhook masked display
    $("webhookProvider").value = wh.provider || "none";
    syncWebhookFields();
    $("webhookStatusTag").textContent = wh.configured
      ? `${String(wh.provider || "").toUpperCase()} Connected`
      : state.lang === "th" ? "ยังไม่ตั้งค่า" : "Not configured";
    $("webhookDiscordMasked").textContent = wh.webhook_url_masked
      ? `Saved: ${wh.webhook_url_masked}`
      : "";
    $("webhookTgMasked").textContent = wh.telegram_token_masked
      ? `Saved token: ${wh.telegram_token_masked}`
      : "";
    if (wh.telegram_chat_id && !$("webhookTgChat").value) {
      $("webhookTgChat").value = wh.telegram_chat_id;
    }
  }

  function syncWebhookFields() {
    const prov = $("webhookProvider").value;
    $("webhookDiscordFields").classList.toggle("hidden", prov !== "discord");
    $("webhookTelegramFields").classList.toggle("hidden", prov !== "telegram");
  }

  async function saveWebhook() {
    try {
      const payload = {
        provider: $("webhookProvider").value,
        webhook_url: $("webhookDiscordUrl").value.trim(),
        telegram_bot_token: $("webhookTgToken").value.trim(),
        telegram_chat_id: $("webhookTgChat").value.trim(),
      };
      const res = await apiFetch("/api/webhook", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      $("webhookDiscordUrl").value = "";
      $("webhookTgToken").value = "";
      if (state.alertsData) {
        state.alertsData.webhook = res.webhook;
        renderAlerts(state.alertsData);
      }
      showToast(state.lang === "th" ? "บันทึกการตั้งค่า Webhook แล้ว (ซ่อน Secret ปลอดภัย)" : "Webhook config saved");
    } catch (err) {
      showToast(`Webhook Error: ${err.message}`);
    }
  }

  async function runWebhookTest(dryRun) {
    const out = $("webhookTestResult");
    out.classList.add("hidden");
    try {
      const payload = {
        provider: $("webhookProvider").value,
        webhook_url: $("webhookDiscordUrl").value.trim() || null,
        telegram_bot_token: $("webhookTgToken").value.trim() || null,
        telegram_chat_id: $("webhookTgChat").value.trim() || null,
        dry_run: Boolean(dryRun),
      };
      const res = await apiFetch("/api/webhook/test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      out.className = `webhook-result ${res.ok ? "ok" : "fail"}`;
      out.textContent = `${res.message} (${res.target_masked || res.provider})`;
      out.classList.remove("hidden");
    } catch (err) {
      out.className = "webhook-result fail";
      out.textContent = err.message;
      out.classList.remove("hidden");
    }
  }

  // ------------------------------------------------------------------
  // Event Binding & Countdown Loop
  // ------------------------------------------------------------------
  function bindEvents() {
    // Topbar Navigation
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });
    $("brandHomeBtn").addEventListener("click", () => switchTab("scanner"));
    $("brandHomeBtn").addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") switchTab("scanner");
    });

    // Language Toggle
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => applyLanguage(btn.dataset.lang));
    });

    // About Modal
    const closeModal = () => $("aboutModal").classList.add("hidden");
    $("aboutBtn").addEventListener("click", () => $("aboutModal").classList.remove("hidden"));
    $("aboutCloseBtn").addEventListener("click", closeModal);
    $("aboutOkBtn").addEventListener("click", closeModal);
    $("aboutModal").addEventListener("click", (e) => {
      if (e.target === $("aboutModal")) closeModal();
    });

    // Tab 1: Scanner
    $("scannerRefreshBtn").addEventListener("click", () => loadScanner(true));
    $("scannerSearch").addEventListener("input", (e) => {
      state.scannerSearch = e.target.value;
      if (state.scannerData) renderScanner(state.scannerData);
    });
    $("scannerSortSelect").addEventListener("change", (e) => {
      state.scannerSort = e.target.value;
      if (state.scannerData) renderScanner(state.scannerData);
    });
    $("scannerExFilter").addEventListener("click", (e) => {
      const btn = e.target.closest(".seg-btn");
      if (!btn) return;
      state.scannerExFilter = btn.dataset.ex;
      $("scannerExFilter")
        .querySelectorAll(".seg-btn")
        .forEach((b) => b.classList.toggle("active", b === btn));
      if (state.scannerData) renderScanner(state.scannerData);
    });
    $("scannerTableBody").addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-act]");
      if (!btn) return;
      const act = btn.dataset.act;
      const sym = btn.dataset.sym;
      if (act === "bt") {
        $("btSymbol").value = sym;
        switchTab("backtest");
        runBacktest();
      } else if (act === "risk") {
        $("riskSymbol").value = sym;
        switchTab("risk");
        runRiskGuard(true);
      } else if (act === "paper") {
        $("portSymbol").value = sym;
        if (btn.dataset.ex) $("portExchange").value = btn.dataset.ex;
        switchTab("portfolio");
        loadPortfolio();
      }
    });

    // Tab 2: Backtest
    $("btAutoGuard").addEventListener("change", updateAutoGuardLabel);
    $("btRunBtn").addEventListener("click", runBacktest);

    // Tab 3: Risk Guard
    $("riskLevPresets").addEventListener("click", (e) => {
      const btn = e.target.closest(".seg-btn");
      if (!btn) return;
      $("riskLeverage").value = btn.dataset.lev;
      $("riskLevPresets")
        .querySelectorAll(".seg-btn")
        .forEach((b) => b.classList.toggle("active", b === btn));
      runRiskGuard(false);
    });
    $("riskSymbol").addEventListener("change", () => runRiskGuard(true));
    $("riskCalcBtn").addEventListener("click", () => runRiskGuard(false));
    $("riskResetLiveBtn").addEventListener("click", () => runRiskGuard(true));
    $("riskSendPaperBtn").addEventListener("click", () => {
      $("portSymbol").value = $("riskSymbol").value;
      $("portCapital").value = $("riskCapital").value;
      const levVal = parseNumOrDefault($("riskLeverage").value, 1);
      const closestLev = [1, 1.5, 2, 3].reduce((a, b) =>
        Math.abs(b - levVal) < Math.abs(a - levVal) ? b : a
      );
      $("portLeverage").value = String(closestLev);
      $("portSpotFee").value = $("riskSpotFee").value;
      $("portPerpFee").value = $("riskPerpFee").value;
      switchTab("portfolio");
      loadPortfolio();
    });

    // Tab 4: Portfolio
    $("portOpenBtn").addEventListener("click", openPaperPosition);
    $("portAccrueAllBtn").addEventListener("click", async () => {
      try {
        const res = await apiFetch("/api/portfolio/accrue-all", { method: "POST" });
        await loadPortfolio();
        showToast(
          state.lang === "th"
            ? `รับรอบ Funding แล้ว ${res.settled_count} โพสิชัน (${fmtSignedUsd(res.total_payment_usdt, 4)})`
            : `Accrued 8h funding for ${res.settled_count} positions (${fmtSignedUsd(res.total_payment_usdt, 4)})`
        );
      } catch (err) {
        showToast(`Accrue Error: ${err.message}`);
      }
    });
    $("portStatusFilter").addEventListener("click", (e) => {
      const btn = e.target.closest(".seg-btn");
      if (!btn) return;
      state.portfolioFilter = btn.dataset.status;
      $("portStatusFilter")
        .querySelectorAll(".seg-btn")
        .forEach((b) => b.classList.toggle("active", b === btn));
      if (state.portfolioData) renderPortfolio(state.portfolioData);
    });
    $("portPositionsBody").addEventListener("click", async (e) => {
      const btn = e.target.closest("button[data-pact]");
      if (!btn) return;
      const pid = btn.dataset.pid;
      const act = btn.dataset.pact;
      btn.disabled = true;
      try {
        if (act === "accrue") {
          const res = await apiFetch(`/api/portfolio/positions/${pid}/accrue`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({}),
          });
          showToast(`+8h Funding: ${fmtSignedUsd(res.accrual.payment_usdt, 4)}`);
        } else if (act === "close") {
          await apiFetch(`/api/portfolio/positions/${pid}/close`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({}),
          });
          showToast(state.lang === "th" ? "ปิดโพสิชันจำลองเรียบร้อย" : "Position closed");
        } else if (act === "del") {
          await apiFetch(`/api/portfolio/positions/${pid}`, { method: "DELETE" });
          showToast(state.lang === "th" ? "ลบโพสิชันแล้ว" : "Position deleted");
        }
        await loadPortfolio();
      } catch (err) {
        showToast(`Error: ${err.message}`);
        btn.disabled = false;
      }
    });

    // Tab 5: Alerts & Webhook
    $("alertCreateBtn").addEventListener("click", async () => {
      try {
        const payload = {
          symbol: $("alertSymbol").value,
          exchange: $("alertExchange").value,
          rule_type: $("alertType").value,
          threshold_apy_pct: parseNumOrDefault($("alertThreshold").value, 12),
          notes: $("alertNotes").value.trim(),
        };
        await apiFetch("/api/alerts", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        $("alertNotes").value = "";
        await loadAlerts();
        showToast(state.lang === "th" ? "เพิ่มกฎแจ้งเตือนแล้ว" : "Alert rule created");
      } catch (err) {
        showToast(`Alert Error: ${err.message}`);
      }
    });
    $("alertRulesList").addEventListener("click", async (e) => {
      const btn = e.target.closest("button[data-aact]");
      if (!btn) return;
      const aid = btn.dataset.aid;
      const act = btn.dataset.aact;
      try {
        if (act === "toggle") {
          await apiFetch(`/api/alerts/${aid}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ enabled: btn.dataset.en === "1" }),
          });
        } else if (act === "del") {
          await apiFetch(`/api/alerts/${aid}`, { method: "DELETE" });
        }
        await loadAlerts();
      } catch (err) {
        showToast(`Alert Error: ${err.message}`);
      }
    });
    $("webhookProvider").addEventListener("change", syncWebhookFields);
    $("webhookSaveBtn").addEventListener("click", saveWebhook);
    $("webhookTestBtn").addEventListener("click", () => runWebhookTest(false));
    $("webhookDryRunBtn").addEventListener("click", () => runWebhookTest(true));

    // Responsive chart resize
    window.addEventListener("resize", () => {
      clearTimeout(window.__fhResizeT);
      window.__fhResizeT = setTimeout(resizeAllCharts, 80);
    });
  }

  function startCountdownTick() {
    setInterval(() => {
      if (!state.nextFundingMs) return;
      const remaining = Math.max(0, Math.floor((state.nextFundingMs - Date.now()) / 1000));
      const el = $("kpiCountdown");
      if (el) el.textContent = fmtCountdown(remaining);
    }, 1000);
  }

  // ------------------------------------------------------------------
  // Bootstrap
  // ------------------------------------------------------------------
  function init() {
    populateSymbolSelects();
    bindEvents();
    applyLanguage("th");
    startCountdownTick();
    loadScanner(false);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
