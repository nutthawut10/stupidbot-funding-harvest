# StupidBot Funding Harvest v1.0

**Delta-Neutral Funding Rate Arbitrage Suite (Live 3-Exchange Scanner, 180-Day Real Backtester, Liquidation Guard & SQLite Paper Portfolio)**  
โปรแกรมสแกน Funding Rate 3 กระดาน ทดสอบย้อนหลัง 180 วัน คำนวณป้องกันพอร์ตแตก และจำลองพอร์ต Delta-Neutral แบบโอเพนซอร์สฟรี 100% โดย **Stupid Bot (`@nutthawut10`)**

[![Release v1.0.0](https://img.shields.io/badge/Release-v1.0.0%20Windows%20.exe-1E40AF?style=flat-square)](https://github.com/nutthawut10/stupidbot-funding-harvest/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-047857?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](requirements.txt)
[![Zero API Keys](https://img.shields.io/badge/Exchange%20API%20Keys-Zero%20Required-111827?style=flat-square)](#security--zero-api-key-architecture)

> **Zero Exchange API Keys Required / ไม่ต้องเชื่อมต่อ API Key ของกระดานเทรด**  
> Works immediately out of the box using live public market feeds from **Binance Futures**, **Bybit Linear**, and **OKX Swap**, plus real 180-day Binance historical 8-hour funding settlements and Spot klines. Local paper portfolio and alerts are saved in SQLite (`data/funding_harvest.db`) directly on your machine.

---

## Download & Quick Start / ดาวน์โหลดและเริ่มต้นใช้งาน

| Channel / ช่องทาง | Best For / เหมาะสำหรับ | Direct Action / ลิงก์ใช้งาน |
| :--- | :--- | :--- |
| **Option 1: Windows 10/11 Standalone `.exe`** *(Recommended)* | Users who want 1-click launch with zero Python setup / ผู้ใช้ Windows ดับเบิลคลิกเปิดใช้ทันที ไม่ต้องลง Python | **[Download StupidBot_Funding_Harvest.exe (v1.0.0 · 18.21 MB)](https://github.com/nutthawut10/stupidbot-funding-harvest/releases/latest)** |
| **Option 2: Open-Source Python (GitHub)** | Developers, macOS/Linux users, or custom strategy modification / นักพัฒนาและผู้ใช้ macOS/Linux | `git clone https://github.com/nutthawut10/stupidbot-funding-harvest.git` |

### Windows 10/11 1-Click `.exe` Quick Start
1. Download **`StupidBot_Funding_Harvest.exe`** from **[GitHub Releases (v1.0.0)](https://github.com/nutthawut10/stupidbot-funding-harvest/releases/latest)** into its own folder (e.g., `D:\StupidBot_Funding_Harvest\`).
2. Double-click **`StupidBot_Funding_Harvest.exe`** (if Windows SmartScreen prompts on an unsigned open-source binary, click **More info → Run anyway**, or inspect the source code and verify SHA-256 below).
3. Your browser opens automatically at `http://127.0.0.1:8040` (auto-selecting the next available port in `8040–8055`). Your local database is created automatically at `data\funding_harvest.db` next to the `.exe`.

### Run from Source (Windows / macOS / Linux)
```bash
git clone https://github.com/nutthawut10/stupidbot-funding-harvest.git
cd stupidbot-funding-harvest
pip install -r requirements.txt
python launcher.py
```
- **Windows shortcut:** double-click `start.bat`
- **macOS / Linux shortcut:** `chmod +x start.sh && ./start.sh`
- **Headless / Custom Port:** `python launcher.py --no-browser --port 8045`
- **Run Automated Test Suite:** `python -m pytest -q`

---

## Live Application Screenshots / ภาพหน้าจอโปรแกรมจริง (`1920x1080`)

### 1. Live 3-Exchange Funding Scanner (Binance · Bybit · OKX)
สแกน Funding Rate เรียลไทม์ 12 คู่เหรียญหลัก เปรียบเทียบ APY ปัจจุบันเทียบเฉลี่ย 30 วัน ส่วนต่างข้ามกระดาน คะแนนความเสถียร Open Interest และเวลานับถอยหลังรอบจ่าย 8 ชม. (`07:00 / 15:00 / 23:00 ICT`)

![Live 3-Exchange Funding Scanner](docs/screenshots/01_live_scanner_3ex.png)

### 2. Real 180-Day Historical Funding Backtester (`BTCUSDT`)
จำลองกลยุทธ์ Cash-and-Carry (`50% Spot Long + 50% 1x Perp Short`) บนสถิติรอบจ่ายจริง 540 รอบจาก Binance พร้อมค่าธรรมเนียม Spot/Perp/Slippage (รองรับ `0 bps`) และ **Zero-Lookahead Auto-Guard** เทียบกับ Buy & Hold

![180-Day Real BTC Delta-Neutral Backtester](docs/screenshots/02_backtest_180d_btc.png)

### 3. Monthly × Weekly Yield Heatmap & Settlement Analytics
แผนที่ความร้อนผลตอบแทน Funding รายเดือน × รายสัปดาห์ พร้อมสัดส่วนรอบรับดอกเบี้ย (`+`) เทียบรอบจ่ายดอกเบี้ย (`-`) และตารางเปรียบเทียบกลยุทธ์ 3 รูปแบบบนข้อมูลชุดเดียวกัน

![Monthly Funding Heatmap and Settlement Donut](docs/screenshots/03_heatmap_donut_analytics.png)

### 4. Delta-Neutral Risk & Liquidation Guard Calculator (`1x – 3x`)
คำนวณสัดส่วนแบ่งเงินทุน Spot Long กับหลักประกัน Perp Short, ราคาบังคับขายขา Short (Isolated Liquidation Price), มาตรวัดระยะปลอดภัย (Surge Buffer Gauge), วันคืนทุนค่าธรรมเนียม และตาราง Stress Test ราคาพุ่ง/ร่วง `-30%` ถึง `+100%`

![Risk and Liquidation Guard Calculator](docs/screenshots/04_risk_liquidation_guard.png)

### 5. Persistent Paper Portfolio (SQLite), 8-Hour Accrual Ledger & Alerts
บันทึกพอร์ตจำลอง Delta-Neutral บนเครื่องด้วย SQLite กดรับรอบ Funding ทุก 8 ชม. ตามเรตจริง ตั้งกฎแจ้งเตือน High APY / Negative Funding พร้อมระบบทดสอบ Webhook (Discord / Telegram) และส่งออก CSV / JSON

![Persistent SQLite Paper Portfolio and Ledger](docs/screenshots/05_paper_portfolio_alerts.png)

### 6. Bilingual Thai / English UI & About Modal
รองรับสลับภาษาไทย (TH) และอังกฤษ (EN) เต็มรูปแบบ พร้อมดีไซน์ Responsive `0px` Horizontal Overflow ตั้งแต่ Desktop (`1920x1080`), Laptop (`1366x768`) ถึง Mobile (`390x844`)

![English Interface and About Modal](docs/screenshots/06_responsive_about_en.png)

---

## Core Modules / ฟีเจอร์หลัก

1. **Live 3-Exchange Funding Scanner (`/api/scanner`)**
   - Concurrent public feed ingestion from **Binance Futures**, **Bybit Linear V5**, and **OKX Swap V5** with a 30-second TTL cache and graceful partial-outage resilience.
   - Annualized APY (`rate × 3 × 365 × 100`), 7-day & 30-day average stability score, cross-exchange spread APY, spot-perp basis %, Open Interest, 24h Volume, and live 8h settlement countdown.
2. **Real 180-Day Historical Backtester (`/api/backtest`)**
   - Pulls up to **540 real 8-hour funding settlements** (180 days) + matching 8h Spot klines directly from Binance public APIs.
   - Strict **zero-lookahead** trailing 7-day Auto-Guard (pauses to USDT when trailing mean falls below threshold), short-leg liquidation check for leverage `> 1x`, exact customizable Spot/Perp/Slippage `bps` (including `0 bps`), and apples-to-apples comparison against Always-On Delta-Neutral and Buy & Hold Spot.
3. **Delta-Neutral Risk & Liquidation Guard (`/api/risk-guard`)**
   - Exact capital splitter: Spot Long `N = C × L / (L + 1)`, Perp Short Collateral `M = C / (L + 1)` (exact `50/50` at `1x`).
   - Isolated Short-Leg Liquidation Price `P_liq = P_entry × (1 + 1/L) / (1 + MMR)`, Surge Buffer % Gauge, Break-Even Days (`null` / `∞` when funding is non-positive), Risk Tier (`SAFE 1x`, `CAUTION 2x`, `HIGH RISK 3x`), and `-30%` to `+100%` price shock stress table.
4. **Persistent Paper Portfolio, Alerts & Formula-Safe Export (`/api/portfolio`, `/api/alerts`, `/api/export/*`)**
   - Local SQLite (`data/funding_harvest.db`) stored next to the executable or repository root.
   - Open/close positions, accrue simulated 8-hour funding settlements at live rates, evaluate Watchlist Alert Rules (`high_apy` / `negative_funding`), test optional Discord/Telegram webhooks, and export CSV (with Excel formula-injection neutralization) & clean JSON.

---

## Honest Real-Market Benchmarks (180-Day & 365-Day) / ผลทดสอบย้อนหลังจริง

All figures below use **real historical Binance 8-hour funding settlements and Binance Spot prices** (`$10,000` initial capital, safe `1x` leverage = `50%` Spot Long + `50%` 1x Perp Short, zero lookahead, full round-trip fees realized on close). No cherry-picking and no inflated notional-only APY claims.

### A. 180-Day Live App Backtest (`2026-07-01 → 2026-12-28`, `540` settlements, App Default Fees: `10` bps Spot / `5` bps Perp / `3` bps Slip)
| Strategy (`$10,000` Capital) | Final Equity | Net Profit / Loss | Net ROI | Annualized APY | Total Fees | Max Drawdown | Positive Rounds |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **BTC Delta-Neutral 1x (Auto-Guard & Always-On)** | `$10,121.54` | **`+$121.54`** | **`+1.22%`** | `+2.46%` | `$21.00` | **`-0.01%`** | **`91.7%`** (`495/540`) |
| **BTC Buy & Hold Spot (100% Long)** | `$8,007.21` | `-$1,992.79` | `-19.93%` | `-40.41%` | `$23.42` | `-51.21%` | — |
| **SOL Delta-Neutral 1x (Always-On)** | `$10,064.54` | **`+$64.54`** | **`+0.65%`** | `+1.31%` | `$21.00` | **`-0.06%`** | `72.4%` (`391/540`) |
| **SOL Buy & Hold Spot (100% Long)** | `$7,545.54` | `-$2,454.46` | `-24.54%` | `-49.77%` | `$22.82` | `-56.76%` | — |

### B. 365-Day Full Bear-Year Quantitative Study (`2025-12-28 → 2026-12-28`, `1,095` settlements, Conservative VIP 0 Taker `0.33%` RT)
| Strategy (`$10,000` Capital) | Final Equity | Net ROI | Max Drawdown | Key Quantitative Finding |
| :--- | ---: | ---: | ---: | :--- |
| **Buy & Hold BTC Spot** | `$5,482.38` | `-45.18%` | `-58.30%` | Severe bear drawdown (`$87,648 → $48,289`) |
| **Always-On 1x Delta-Neutral (BTC)** | `$10,157.62` | **`+1.58%`** | **`-0.21%`** | `+46.76 pp` vs BTC Spot · `76.99%` (`843/1,095`) positive settlements |
| **Smart-Guarded 1x DN (15-Coin Basket)** | `$10,101.38` | **`+1.01%`** | **`-0.06%`** | Beats 15-coin Always-On (`+0.93%`) and cuts MaxDD by `74%` |
| **Top-3 Smart Scanner 1x DN** | `$10,169.10` | **`+1.69%`** | **`-0.08%`** | `+46.87 pp` vs BTC Spot · `99.86%` drawdown eliminated |

> **Honest Reality Check:** In a low-leverage bear market (`2026`), safe 1x Delta-Neutral yields modest single-digit net APY (`~1.5% – 2.7%`) because funding is collected only on the `50%` Short Perp notional and exchange fees require `~11–26` days to break even. Never use `3x+` leverage on the short leg — a `+33%` short squeeze liquidates a 3x short even when your combined portfolio is delta-neutral.

---

## Security & Zero-API-Key Architecture / ความปลอดภัย

- **Zero Exchange API Keys:** Connects exclusively to read-only public REST endpoints (`fapi.binance.com`, `api.binance.com`, `api.bybit.com`, `www.okx.com`). Never requests API keys, secrets, or withdrawal permissions.
- **Strict Input Validation:** Pydantic v2 `ConfigDict(allow_inf_nan=False)` rejects `NaN` / `Infinity` cleanly with HTTP `422`; strict symbol/exchange allowlists reject unknown parameters with HTTP `400`.
- **SSRF & Secret Protection:** Optional webhook testing strictly enforces official Discord (`discord.com/api/webhooks/...`) and Telegram (`api.telegram.org`) HTTPS targets only, blocks localhost/LAN SSRF targets, masks saved secrets in API responses, and scrubs URLs/tokens from error messages.
- **XSS & CSV Formula Safety:** All dynamic frontend DOM content passes through `escapeHtml()`, and all exported CSV cells neutralize leading `=`, `+`, `-`, `@`, `\t`, `\r` formula triggers.
- **Frozen-Safe Local Paths:** Read-only bundled UI/font assets load from `sys._MEIPASS`, while writable SQLite data persists safely in `data/funding_harvest.db` next to the `.exe`.

---

## Build Standalone `.exe` & SHA-256 Verification / ตรวจสอบไฟล์ `.exe`

### Official `v1.0.0` Binary Checksum
- **File:** `StupidBot_Funding_Harvest.exe`
- **Architecture:** Windows 10 / Windows 11 (64-bit x86_64)
- **Size:** `18.21 MB` (`19,094,283 bytes`)
- **SHA-256:** `733da4ea85ee18834860bbc94a0ef614f748d2214cda69d804cf860f094c67d2`

Verify on Windows PowerShell before running:
```powershell
(Get-FileHash .\StupidBot_Funding_Harvest.exe -Algorithm SHA256).Hash.ToLower()
# Expected: 733da4ea85ee18834860bbc94a0ef614f748d2214cda69d804cf860f094c67d2
```

### Build from Source Yourself
```bash
pip install -r requirements.txt pyinstaller
python build_exe.py
```

---

## Disclaimer & License / คำเตือนและสัญญาอนุญาต

- **Paper Trading & Educational Disclaimer:** This software is provided strictly for **educational, quantitative research, and paper-trading simulation purposes only**. It does **not** execute live exchange orders and does **not** constitute financial or investment advice. Cryptocurrency perpetual futures carry liquidation, negative funding, exchange counterparty, and contract delisting risks.
- **License:** Released under the **[MIT License](LICENSE)** — free to use, audit, modify, and share.
- **Creator:** Nutthawut Meekla — **Stupid Bot (`@nutthawut10`)** · [YouTube @nutthawut10](https://www.youtube.com/@nutthawut10) · [GitHub @nutthawut10](https://github.com/nutthawut10)
