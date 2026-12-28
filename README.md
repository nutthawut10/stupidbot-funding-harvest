# StupidBot Funding Harvest v1.1.0

**Delta-Neutral Funding Rate Arbitrage Suite (Live 3-Exchange Scanner, 180-Day Real Backtester, Liquidation Guard & SQLite Paper Portfolio)**  
โปรแกรมสแกน Funding Rate 3 กระดาน ทดสอบย้อนหลัง 180 วัน คำนวณป้องกันพอร์ตแตก และจำลองพอร์ต Delta-Neutral แบบโอเพนซอร์สฟรี 100% โดย **Stupid Bot (`@nutthawut10`)**

[![Release v1.1.0](https://img.shields.io/badge/Release-v1.1.0%20Windows%20.exe%20%2B%20Portable-1E40AF?style=flat-square)](https://github.com/nutthawut10/stupidbot-funding-harvest/releases/latest)
[![YouTube EP.4 Tutorial](https://img.shields.io/badge/YouTube-EP.4%20Full%20Tutorial-B91C1C?style=flat-square&logo=youtube&logoColor=white)](https://youtu.be/nvWQEhDg6o8)
[![License: MIT](https://img.shields.io/badge/License-MIT-047857?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](requirements.txt)
[![Zero API Keys](https://img.shields.io/badge/Exchange%20API%20Keys-Zero%20Required-111827?style=flat-square)](#security--zero-api-key-architecture)

> **Video Tutorial / วิดีโอสอนใช้งานจริง (YouTube EP.4):**  
> ดูคลิปรีวิวกลยุทธ์ Delta-Neutral Funding Arbitrage และสอนใช้โปรแกรมทุกหน้าจอแบบละเอียดได้ที่นี่:  
> **[https://youtu.be/nvWQEhDg6o8](https://youtu.be/nvWQEhDg6o8)**

> **Zero Exchange API Keys Required / ไม่ต้องเชื่อมต่อ API Key ของกระดานเทรด**  
> Works immediately out of the box using live public market feeds from **Binance Futures**, **Bybit Linear**, and **OKX Swap**, plus real 180-day Binance historical 8-hour funding settlements and Spot klines. Local paper portfolio and alerts are saved in SQLite (`data/funding_harvest.db`) directly on your machine.

---

## What's New in `v1.1.0` / มีอะไรใหม่ในเวอร์ชัน `v1.1.0`

- **Direct Data Labels on ALL 6 Charts:** Every chart across Scanner, 180-Day Backtest, and Liquidation Guard now displays crisp, non-overlapping direct numeric labels (`%` bar labels, 3-line `endLabel` with `$` & `%` ROI + Buy & Hold `Max`/`Min` callouts, automatic high-contrast white/dark Heatmap cell ink + VisualMap min/max tags, Donut outside leader-line counts & `%`, and clean `0% · 25% · 50% · 75% · 100%` Gauge ticks with zero needle-text overlap).
- **Universal Windows 10/11 Packaging Hardening:** Strictly loopback-only `127.0.0.1` binding (eliminates Windows Firewall popups), `asInvoker` DPI-aware `app.manifest` (zero UAC admin prompts), PE `version_info.txt` publisher metadata, `--noupx` clean builds, bundled `certifi` SSL CA certificates, plus **BOTH** Portable Folder `.zip` (`--onedir`) and Single-File `.exe` (`--onefile`) releases.
- **Engine & UI Polish:** Zero-lookahead 8h Spot kline close alignment, automatic SQLite handle closing (`_session()`), rollover cache refresh at 8h funding settlement, editable Slippage (bps) on Paper Portfolio, and refined 3-viewport responsive layout (`1920x1080`, `1366x768`, `390x844`).

---

## Download & Quick Start / ดาวน์โหลดและเริ่มต้นใช้งาน

| Channel / ช่องทาง | Best For / เหมาะสำหรับ | Direct Action / ลิงก์ใช้งาน |
| :--- | :--- | :--- |
| **Option 1A: Windows 10/11 Portable `.zip`** *(Recommended)* | Fastest startup, **zero `%TEMP%` self-extraction**, lowest Windows Defender false-positive rate / เปิดเร็วสุด ไม่แตกไฟล์ชั่วคราว ลดการแจ้งเตือนเท็จ | **[Download StupidBot_Funding_Harvest_v1.1.0_Portable_Win64.zip](https://github.com/nutthawut10/stupidbot-funding-harvest/releases/latest)** |
| **Option 1B: Windows 10/11 Single-File `.exe`** | Single portable file, 1-click launch with zero Python setup / ไฟล์เดียวจบ ดับเบิลคลิกเปิดใช้ทันที | **[Download StupidBot_Funding_Harvest_v1.1.0.exe](https://github.com/nutthawut10/stupidbot-funding-harvest/releases/latest)** |
| **Option 2: Open-Source Python (`start.bat` / GitHub)** | 100% inspectable source code, macOS/Linux users, or custom strategy edits / รันจากโค้ดต้นฉบับตรงๆ หรือใช้บน macOS/Linux | `git clone https://github.com/nutthawut10/stupidbot-funding-harvest.git` |

### Windows 10/11 Quick Start (Portable `.zip` or `.exe`)
1. Download **`StupidBot_Funding_Harvest_v1.1.0_Portable_Win64.zip`** *(recommended)* or **`StupidBot_Funding_Harvest_v1.1.0.exe`** from **[GitHub Releases (v1.1.0)](https://github.com/nutthawut10/stupidbot-funding-harvest/releases/latest)** into a writable folder (e.g., `D:\StupidBot_Funding_Harvest\`).
2. If using the Portable `.zip`, extract the whole folder (keep `_internal\` alongside the `.exe`), then double-click **`StupidBot_Funding_Harvest_v1.1.0.exe`**.
3. Your browser opens automatically at `http://127.0.0.1:8040` (strictly localhost-only — no Windows Firewall popup, auto-selecting the next free port in `8040–8055`). Your SQLite database saves locally to `data\funding_harvest.db` next to the `.exe`.

### Run from Source (Windows / macOS / Linux)
```bash
git clone https://github.com/nutthawut10/stupidbot-funding-harvest.git
cd stupidbot-funding-harvest
pip install -r requirements.txt
python launcher.py
```
- **Windows 1-click source launcher:** double-click `start.bat`
- **macOS / Linux shortcut:** `chmod +x start.sh && ./start.sh`
- **Headless / Custom Port:** `python launcher.py --no-browser --port 8045`
- **Run Automated Test Suite:** `python -m pytest -q`

---

## Windows SmartScreen & Security Transparency / ความโปร่งใสเรื่อง Windows SmartScreen และความปลอดภัย

### ภาษาไทย (คำอธิบายอย่างตรงไปตรงมา)
- **ทำไม Windows SmartScreen อาจขึ้นหน้าต่างสีฟ้าเตือน?**  
  โปรแกรมนี้เป็น **โอเพนซอร์สฟรี 100% (MIT License)** ที่แจกจ่ายโดยนักพัฒนาอิสระ จึงยังไม่ได้ซื้อใบรับรองดิจิทัลเชิงพาณิชย์ (*EV Code-Signing Certificate* ซึ่งมีค่าใช้จ่ายรายปีสูง) ระบบ Microsoft Defender SmartScreen จึงมักแจ้งเตือนไฟล์ `.exe` ที่เพิ่งเผยแพร่ใหม่และยังไม่เซ็นชื่อรับรองว่าเป็น *"Unknown publisher"* โดยอัตโนมัติ
- **วิธีเปิดใช้งานอย่างปลอดภัย (2 ขั้นตอน):**  
  เมื่อหน้าต่าง *"Windows protected your PC"* ปรากฏขึ้น ให้กด **`More info` (ข้อมูลเพิ่มเติม)** → จากนั้นกด **`Run anyway` (เรียกใช้ต่อไป)**
- **แนะนำเวอร์ชัน Portable `.zip` (`--onedir`):**  
  รุ่น Portable ไม่ต้องแตกไฟล์ชั่วคราวลง `%TEMP%` เหมือนรุ่น `--onefile` ทำให้เปิดโปรแกรมเร็วกว่ามากและลดโอกาสที่โปรแกรมสแกนไวรัสจะแจ้งเตือนเท็จ (False Positive) เราสร้างทุกบิลด์ด้วย `--noupx` + `app.manifest` (`asInvoker` ไม่ขอสิทธิ์ Admin) + `version_info.txt` ครบถ้วน และผูกพอร์ตเฉพาะ `127.0.0.1` เพื่อไม่ให้เด้ง Windows Firewall
- **ทางเลือกโปร่งใส 100%:**  
  คุณสามารถตรวจค่า **SHA-256** ก่อนรันทุกครั้ง หรือดาวน์โหลดซอร์สโค้ดจาก GitHub มาตรวจสอบทุกบรรทัดแล้วรันผ่าน **`start.bat`** (`python launcher.py`) ได้ทันทีโดยไม่ต้องใช้ไฟล์ `.exe`

### English (Honest Security Transparency)
- **Why does Windows SmartScreen warn on unsigned `.exe` releases?**  
  StupidBot Funding Harvest is a **100% free MIT open-source project** without a paid commercial EV Code-Signing certificate. Windows Defender SmartScreen routinely flags newly released, unsigned open-source executables as *"Unknown publisher"* until sufficient download reputation is built.
- **2-Step Launch:** When *"Windows protected your PC"* appears, click **`More info`** → **`Run anyway`**.
- **Lowest False-Positive Options:**
  1. **Portable `.zip` (`--onedir`, recommended):** Zero `%TEMP%` self-extraction, fastest launch, and significantly fewer heuristic antivirus false positives than single-file packers. Built with `--noupx`, standard-user `asInvoker` manifest (zero UAC admin prompts), PE `version_info.txt`, and strict `127.0.0.1` loopback binding (zero Windows Firewall prompts).
  2. **Verify SHA-256 Checksum:** Compare your downloaded file against the official `SHA256SUMS.txt` attached to every GitHub Release.
  3. **Run Directly from Source (`start.bat`):** Audit every line of Python/JS in this repository and launch directly with `start.bat` or `python launcher.py`.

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
   - Concurrent public feed ingestion from **Binance Futures**, **Bybit Linear V5**, and **OKX Swap V5** with a 30-second TTL cache, settlement-boundary cache invalidation, and graceful partial-outage resilience.
   - Annualized APY (`rate × 3 × 365 × 100`), 7-day & 30-day average stability score, cross-exchange spread APY, spot-perp basis %, Open Interest, 24h Volume, and live 8h settlement countdown.
2. **Real 180-Day Historical Backtester (`/api/backtest`)**
   - Pulls up to **540 real 8-hour funding settlements** (180 days) + matching 8h Spot klines directly from Binance public APIs (aligned strictly on candle close timestamps with zero lookahead).
   - Strict **zero-lookahead** trailing 7-day Auto-Guard (pauses to USDT when trailing mean falls below threshold), short-leg liquidation check for leverage `> 1x`, exact customizable Spot/Perp/Slippage `bps` (including `0 bps`), and apples-to-apples comparison against Always-On Delta-Neutral and Buy & Hold Spot.
3. **Delta-Neutral Risk & Liquidation Guard (`/api/risk-guard`)**
   - Exact capital splitter: Spot Long `N = C × L / (L + 1)`, Perp Short Collateral `M = C / (L + 1)` (exact `50/50` at `1x`).
   - Isolated Short-Leg Liquidation Price `P_liq = P_entry × (1 + 1/L) / (1 + MMR)`, Surge Buffer % Gauge (`0% · 25% · 50% · 75% · 100%`), Break-Even Days (`null` / `∞` when funding is non-positive), Risk Tier (`SAFE 1x`, `CAUTION 2x`, `HIGH RISK 3x`), and `-30%` to `+100%` price shock stress table.
4. **Persistent Paper Portfolio, Alerts & Formula-Safe Export (`/api/portfolio`, `/api/alerts`, `/api/export/*`)**
   - Local SQLite (`data/funding_harvest.db`) stored next to the executable or repository root with automatic handle cleanup.
   - Open/close positions (with editable Spot/Perp/Slippage bps), accrue simulated 8-hour funding settlements at live rates, evaluate Watchlist Alert Rules (`high_apy` / `negative_funding`), test optional Discord/Telegram webhooks, and export CSV (with Excel formula-injection neutralization) & clean JSON.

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
- **Localhost-Only Binding (`127.0.0.1`):** Never opens LAN ports (`0.0.0.0`), eliminating Windows Defender Firewall warnings and preventing external network access to your local paper portfolio.
- **Strict Input Validation:** Pydantic v2 `ConfigDict(allow_inf_nan=False)` rejects `NaN` / `Infinity` cleanly with HTTP `422`; strict symbol/exchange allowlists reject unknown parameters with HTTP `400`.
- **SSRF & Secret Protection:** Optional webhook testing strictly enforces official Discord (`discord.com/api/webhooks/...`) and Telegram (`api.telegram.org`) HTTPS targets only, blocks localhost/LAN SSRF targets, masks saved secrets in API responses, and scrubs URLs/tokens from error messages.
- **XSS & CSV Formula Safety:** All dynamic frontend DOM content passes through `escapeHtml()`, and all exported CSV cells neutralize leading `=`, `+`, `-`, `@`, `\t`, `\r`, `\n` formula triggers.
- **Frozen-Safe Local Paths & Bundled CA Certs:** Read-only bundled UI/font assets load from `sys._MEIPASS`, writable SQLite data persists safely in `data/funding_harvest.db` next to the `.exe`, and `certifi` CA certificates are configured at startup for clean HTTPS on fresh Windows 10/11 installations.

---

## Build Standalone `.exe` + Portable `.zip` & SHA-256 Verification / ตรวจสอบไฟล์

### Verify Downloaded Release Files (Windows PowerShell)
Compare your downloaded file hash against **`SHA256SUMS.txt`** published on the **[v1.1.0 GitHub Release](https://github.com/nutthawut10/stupidbot-funding-harvest/releases/latest)**:
```powershell
(Get-FileHash .\StupidBot_Funding_Harvest_v1.1.0_Portable_Win64.zip -Algorithm SHA256).Hash.ToLower()
(Get-FileHash .\StupidBot_Funding_Harvest_v1.1.0.exe -Algorithm SHA256).Hash.ToLower()
```

### Build Both Distributions from Source Yourself
```bash
pip install -r requirements.txt pyinstaller
python build_exe.py                  # Builds BOTH .exe + Portable .zip + SHA256SUMS.txt
python build_exe.py --mode portable  # Portable folder .zip only (--onedir --noupx)
python build_exe.py --mode onefile   # Single-file .exe only (--onefile --noupx)
```

---

## Disclaimer & License / คำเตือนและสัญญาอนุญาต

- **Paper Trading & Educational Disclaimer:** This software is provided strictly for **educational, quantitative research, and paper-trading simulation purposes only**. It does **not** execute live exchange orders and does **not** constitute financial or investment advice. Cryptocurrency perpetual futures carry liquidation, negative funding, exchange counterparty, and contract delisting risks.
- **License:** Released under the **[MIT License](LICENSE)** — free to use, audit, modify, and share.
- **Creator:** Nutthawut Meekla — **Stupid Bot (`@nutthawut10`)** · [YouTube EP.4 Tutorial](https://youtu.be/nvWQEhDg6o8) · [YouTube @nutthawut10](https://www.youtube.com/@nutthawut10) · [GitHub @nutthawut10](https://github.com/nutthawut10)
