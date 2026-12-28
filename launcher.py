"""
StupidBot Funding Harvest (v1.0.0) — Standalone Windows .exe & Source Launcher.

Starts the embedded FastAPI + Uvicorn server on port 8040 (or next free port
in 8040..8055), polls /api/health until 200 OK, and opens the Swiss-Modern
Light Dashboard automatically in the user's default browser.

Supports:
  - Standalone Windows executable (`StupidBot_Funding_Harvest.exe`)
  - Python source execution (`python launcher.py`)
  - Automated headless QA (`python launcher.py --no-browser --port 8045`)
"""

from __future__ import annotations

import argparse
import multiprocessing
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from typing import Optional

import uvicorn

from engine.storage import BUNDLE_DIR, DEFAULT_DB_PATH, RUNTIME_DIR

DEFAULT_PORT_START = 8040
DEFAULT_PORT_END = 8055


def _configure_console_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _is_port_available(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def pick_available_port(
    host: str,
    preferred_port: int = DEFAULT_PORT_START,
    fallback_end: int = DEFAULT_PORT_END,
) -> int:
    if _is_port_available(host, preferred_port):
        return preferred_port
    scan_start = preferred_port + 1
    scan_end = max(fallback_end, preferred_port + 15)
    for candidate in range(scan_start, scan_end + 1):
        if _is_port_available(host, candidate):
            return candidate
    raise RuntimeError(
        f"No free TCP port available on {host} in range {preferred_port}-{scan_end}."
    )


def _open_browser_when_ready(url: str, health_url: str, timeout_sec: float = 25.0) -> None:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=1.5) as resp:
                if resp.status == 200:
                    time.sleep(0.2)
                    webbrowser.open(url)
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.25)


def _print_banner(host: str, port: int, open_browser: bool) -> None:
    mode_label = (
        "Standalone Windows .exe"
        if getattr(sys, "frozen", False)
        else "Python Source Mode"
    )
    url = f"http://{host}:{port}"
    print("=" * 72, flush=True)
    print("  StupidBot Funding Harvest v1.0.0 — Starting...", flush=True)
    print("  Delta-Neutral Funding Rate Arbitrage Suite | MIT Open Source", flush=True)
    print("  By Stupid Bot (@nutthawut10)", flush=True)
    print("=" * 72, flush=True)
    print(f"  Mode       : {mode_label}", flush=True)
    print(f"  Dashboard  : {url}", flush=True)
    print(f"  Data File  : {DEFAULT_DB_PATH}", flush=True)
    if getattr(sys, "frozen", False):
        print(f"  App Folder : {RUNTIME_DIR}", flush=True)
        print(f"  Assets Dir : {BUNDLE_DIR}", flush=True)
    print(
        f"  Browser    : {'Opening automatically once ready...' if open_browser else 'Disabled (--no-browser)'}",
        flush=True,
    )
    print("-" * 72, flush=True)
    print("  ZERO Trading API Keys Required! Live Binance / Bybit / OKX Public Data.", flush=True)
    print("  Press CTRL+C (or close this window) to stop StupidBot Funding Harvest.", flush=True)
    print("=" * 72, flush=True)


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="StupidBot_Funding_Harvest",
        description="StupidBot Funding Harvest v1.0.0 — Delta-Neutral Funding Rate Arbitrage Suite",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host interface (default: 127.0.0.1)")
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT_START,
        help="Preferred TCP port (default: 8040; auto-fallback 8040..8055)",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open the web browser on startup",
    )
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    _configure_console_utf8()
    args = parse_args(argv)

    port = pick_available_port(
        args.host, preferred_port=args.port, fallback_end=DEFAULT_PORT_END
    )
    if port != args.port:
        print(f"[Notice] Port {args.port} is busy — switching to port {port}.", flush=True)

    url = f"http://{args.host}:{port}"
    health_url = f"{url}/api/health"
    open_browser = not args.no_browser
    _print_banner(args.host, port, open_browser=open_browser)

    # Direct import guarantees reliable PyInstaller static discovery
    from app.main import app as fastapi_app

    if open_browser:
        threading.Thread(
            target=_open_browser_when_ready,
            args=(url, health_url),
            daemon=True,
        ).start()

    use_colors = bool(sys.stdout and hasattr(sys.stdout, "isatty") and sys.stdout.isatty())
    try:
        uvicorn.run(
            fastapi_app,
            host=args.host,
            port=port,
            log_level="info",
            use_colors=use_colors,
        )
    except KeyboardInterrupt:
        print(
            "\n[StupidBot Funding Harvest] Shutdown requested. Paper portfolio & alerts saved safely.",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
