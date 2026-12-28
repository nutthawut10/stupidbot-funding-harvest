"""
StupidBot Funding Harvest v1.0 — PyInstaller Standalone Windows .exe Builder.

Bundles `static/` (including local Prompt TTF fonts & local ECharts), `brand/`
(including `.ico` icon), `app/`, and `engine/` into a single standalone Windows
executable while keeping writable `data/funding_harvest.db` next to the `.exe`.

Default Output (Drive D — NEVER Drive C):
    D:\\stupidbot-render\\exe_build\\funding_harvest\\dist\\StupidBot_Funding_Harvest.exe

Usage:
    python build_exe.py
    python build_exe.py --dist-dir D:\\stupidbot-render\\exe_build\\funding_harvest\\dist
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_DIST_DIR = Path(r"D:\stupidbot-render\exe_build\funding_harvest\dist")
DEFAULT_WORK_DIR = Path(r"D:\stupidbot-render\exe_build\funding_harvest\build_work")


def _ensure_icon() -> Path:
    ico_path = REPO_ROOT / "brand" / "stupidbot-logo.ico"
    png_path = REPO_ROOT / "brand" / "stupidbot-logo.png"
    if not ico_path.exists() and png_path.exists():
        try:
            from PIL import Image

            img = Image.open(png_path).convert("RGBA")
            img.save(
                ico_path,
                format="ICO",
                sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
            )
            print(f"[INFO] Generated icon: {ico_path}", flush=True)
        except Exception as exc:
            print(f"[WARN] Could not generate .ico automatically: {exc}", flush=True)
    return ico_path


def build_executable(
    dist_dir: Path,
    work_dir: Path,
    onefile: bool = True,
) -> int:
    dist_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    ico_path = _ensure_icon()
    sep = ";" if sys.platform.startswith("win") else ":"

    hidden_imports = [
        "uvicorn",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.loops.asyncio",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.websockets",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        "fastapi",
        "pydantic",
        "pydantic_core",
        "httpx",
        "httpcore",
        "sqlite3",
        "anyio",
        "anyio._backends",
        "anyio._backends._asyncio",
        "starlette",
        "starlette.staticfiles",
        "starlette.responses",
        "websockets",
        "certifi",
        "h11",
        "encodings",
        "encodings.utf_8",
        "encodings.idna",
        "app.main",
        "app.models",
        "engine.exchange_client",
        "engine.backtester",
        "engine.risk_guard",
        "engine.storage",
    ]

    exclude_modules = [
        "numpy",
        "pandas",
        "sklearn",
        "scipy",
        "matplotlib",
        "torch",
        "torchvision",
        "torchaudio",
        "tensorflow",
        "keras",
        "cv2",
        "PIL",
        "IPython",
        "jupyter",
        "notebook",
        "tkinter",
        "_tkinter",
        "PyQt5",
        "PyQt6",
        "PySide6",
        "playwright",
        "pytest",
        "selenium",
        "openpyxl",
        "xlrd",
        "tables",
        "pyarrow",
        "numba",
        "llvmlite",
        "sympy",
        "statsmodels",
        "bokeh",
        "plotly",
        "seaborn",
        "transformers",
        "diffusers",
        "huggingface_hub",
        "soundfile",
        "librosa",
        "moviepy",
        "imageio",
        "lxml",
        "bs4",
        "sqlalchemy",
        "onnxruntime",
        "grpc",
        "google",
    ]

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--name",
        "StupidBot_Funding_Harvest",
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(work_dir),
        "--add-data",
        f"{REPO_ROOT / 'static'}{sep}static",
        "--add-data",
        f"{REPO_ROOT / 'brand'}{sep}brand",
        "--collect-data",
        "certifi",
    ]

    if ico_path.exists():
        cmd.extend(["--icon", str(ico_path)])

    for mod in hidden_imports:
        cmd.extend(["--hidden-import", mod])
    for mod in exclude_modules:
        cmd.extend(["--exclude-module", mod])

    if onefile:
        cmd.append("--onefile")

    cmd.append(str(REPO_ROOT / "launcher.py"))

    print("Running PyInstaller:", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT))
    if proc.returncode == 0:
        out_exe = dist_dir / (
            "StupidBot_Funding_Harvest.exe" if onefile else "StupidBot_Funding_Harvest"
        )
        print(f"[SUCCESS] Built standalone artifact: {out_exe}", flush=True)
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build StupidBot_Funding_Harvest.exe with PyInstaller"
    )
    parser.add_argument(
        "--dist-dir",
        default=str(DEFAULT_DIST_DIR),
        help="Output dist directory (default on Drive D)",
    )
    parser.add_argument(
        "--work-dir",
        default=str(DEFAULT_WORK_DIR),
        help="Temporary PyInstaller build directory (default on Drive D)",
    )
    parser.add_argument(
        "--onedir",
        action="store_true",
        help="Build folder bundle instead of single-file --onefile .exe",
    )
    args = parser.parse_args()

    return build_executable(
        dist_dir=Path(args.dist_dir),
        work_dir=Path(args.work_dir),
        onefile=not args.onedir,
    )


if __name__ == "__main__":
    raise SystemExit(main())
