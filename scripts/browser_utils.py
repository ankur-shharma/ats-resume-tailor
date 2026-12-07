#!/usr/bin/env python3
"""
Cross-platform headless Chromium / Google Chrome / Microsoft Edge discovery and execution
for Windows, macOS, and Linux.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional


def find_headless_browser() -> Optional[str]:
    """Locate Chrome, Edge, Chromium, or Brave across Windows, macOS, and Linux."""
    env_bin = os.environ.get("CHROME_BIN") or os.environ.get("BROWSER_BIN")
    if env_bin and os.path.exists(env_bin):
        return env_bin

    # 1. Check PATH executables first (Linux / macOS / Windows PATH)
    for exe_name in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "microsoft-edge",
        "microsoft-edge-stable",
        "msedge",
        "chrome",
        "brave-browser",
    ):
        found = shutil.which(exe_name)
        if found:
            return found

    # 2. OS-specific standard installation paths
    candidates = []
    if sys.platform == "win32":
        candidates = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        ]
    elif sys.platform == "darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ]
    else:
        candidates = [
            "/usr/bin/google-chrome",
            "/usr/bin/google-chrome-stable",
            "/usr/bin/chromium",
            "/usr/bin/chromium-browser",
            "/snap/bin/chromium",
            "/opt/google/chrome/chrome",
            "/opt/microsoft/msedge/msedge",
        ]

    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def dump_dom(url: str, timeout: int = 25, virtual_time_budget_ms: int = 7000) -> str:
    """Render a client-side SPA URL via headless Chromium and return raw DOM HTML."""
    browser = find_headless_browser()
    if not browser:
        return ""
    try:
        proc = subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                f"--virtual-time-budget={virtual_time_budget_ms}",
                "--dump-dom",
                url,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.stdout or ""
    except Exception:
        return ""


def print_html_to_pdf(html_path: Path, pdf_path: Path, timeout: int = 35) -> None:
    """Render a local HTML file to PDF via headless Chrome/Edge/Chromium."""
    browser = find_headless_browser()
    if not browser:
        raise RuntimeError(
            "No Chromium-based browser found (Google Chrome, Chromium, Microsoft Edge, or Brave). "
            "Install Chrome/Chromium or set CHROME_BIN=/path/to/chrome."
        )
    abs_html_uri = html_path.resolve().as_uri()
    abs_pdf = str(pdf_path.resolve())
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    if pdf_path.exists():
        pdf_path.unlink()

    proc = subprocess.run(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={abs_pdf}",
            abs_html_uri,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if not pdf_path.exists():
        raise RuntimeError(
            f"Headless PDF generation failed (exit {proc.returncode}):\n{proc.stderr or proc.stdout}"
        )
