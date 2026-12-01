"""Shared helpers: find the project, load the user's config, render HTML to PDF."""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Windows consoles default to a legacy code page; names/subjects with non-ASCII would crash print().
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

# Project root = the folder that contains .claude/ (scripts live in .claude/skills/job-apply/scripts).
ROOT = Path(os.environ.get("JOB_HUNT_HOME") or Path(__file__).resolve().parents[4])
PROFILE_DIR = ROOT / "profile"
CONFIG_PATH = PROFILE_DIR / "config.json"
APPLICATIONS_DIR = ROOT / "applications"

REQUIRED_FIELDS = ["name", "email", "cv_pdf", "default_headline"]


def load_config() -> dict:
    if not CONFIG_PATH.is_file():
        sys.exit(
            f"No config at {CONFIG_PATH}.\n"
            "Copy examples/config.example.json to profile/config.json and fill it in "
            "(README.md, step 3), or run the /job-setup skill."
        )
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        sys.exit(f"{CONFIG_PATH} is not valid JSON: {e}")
    missing = [k for k in REQUIRED_FIELDS if not str(cfg.get(k, "")).strip()]
    if missing:
        sys.exit(f"{CONFIG_PATH} is missing: {', '.join(missing)}")
    return cfg


def resolve(path_str: str) -> Path:
    """Paths in config may be absolute or relative to the project root."""
    p = Path(os.path.expandvars(os.path.expanduser(path_str)))
    return p if p.is_absolute() else ROOT / p


def _browser_candidates():
    system = platform.system()
    if system == "Windows":
        pf = [os.environ.get(v) for v in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
        rel = [
            r"Microsoft\Edge\Application\msedge.exe",
            r"Google\Chrome\Application\chrome.exe",
            r"BraveSoftware\Brave-Browser\Application\brave.exe",
        ]
        return [str(Path(base) / r) for base in pf if base for r in rel]
    if system == "Darwin":
        return [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
             "microsoft-edge", "microsoft-edge-stable", "brave-browser"]
    return [shutil.which(n) for n in names if shutil.which(n)]


def find_browser(cfg: dict | None = None) -> str | None:
    """A Chromium-based browser (Edge, Chrome, Chromium, Brave) for headless PDF printing."""
    override = (cfg or {}).get("browser_path") or os.environ.get("JOB_HUNT_BROWSER")
    if override:
        return override if Path(override).is_file() else None
    for c in _browser_candidates():
        if c and Path(c).is_file():
            return c
    return None


def render_pdf(html_path: Path, pdf_path: Path, cfg: dict | None = None) -> int:
    """Print an HTML file to PDF with a headless browser. Returns the page count."""
    browser = find_browser(cfg)
    if not browser:
        sys.exit(
            "No Chrome/Edge/Chromium/Brave found. Install one, or set \"browser_path\" "
            "in profile/config.json to its executable."
        )
    pdf_path = pdf_path.resolve()
    if pdf_path.exists():
        pdf_path.unlink()
    with tempfile.TemporaryDirectory() as profile_dir:  # avoids clashing with an open browser
        cmd = [
            browser, "--headless", "--disable-gpu", "--no-first-run",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer", "--print-to-pdf-no-header",
            "--virtual-time-budget=5000",  # let web fonts load
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        subprocess.run(cmd, capture_output=True, timeout=180)
    if not pdf_path.is_file():
        sys.exit(f"PDF render failed ({browser}). Try opening {html_path} and printing it manually.")
    return count_pdf_pages(pdf_path)


def count_pdf_pages(pdf_path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", pdf_path.read_bytes()))
