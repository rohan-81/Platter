"""Cross-platform PDF renderer: WeasyPrint first, headless Chromium fallback."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.conf import settings


def _find_chromium():
    candidates = [
        os.getenv("CHROMIUM", ""),
        os.getenv("CHROME_PATH", ""),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for cmd in ("chromium", "chromium-browser", "google-chrome", "msedge"):
        found = shutil.which(cmd)
        if found:
            candidates.append(found)
    local_app = os.getenv("LOCALAPPDATA")
    if local_app:
        pw_dir = Path(local_app) / "ms-playwright"
        if pw_dir.exists():
            for exe in pw_dir.rglob("chrome.exe"):
                candidates.append(str(exe))
    for path in candidates:
        if path and Path(path).is_file():
            return path
    return None


def _bundled_font_css():
    assets = Path(settings.ROOT) / "frontend" / "dist" / "assets"
    if not assets.is_dir():
        return ""
    rules = []
    for family, pattern in (
        ("Noto Sans", "inter-latin-wght-normal-*.woff2"),
        ("Noto Sans Gujarati", "noto-sans-gujarati-gujarati-400-normal-*.woff2"),
        ("Noto Sans Devanagari", "noto-sans-devanagari-devanagari-400-normal-*.woff2"),
    ):
        match = next(assets.glob(pattern), None)
        if match:
            uri = match.resolve().as_uri()
            rules.append(
                f'@font-face{{font-family:"{family}";src:url("{uri}") format("woff2");font-display:block;}}'
            )
    return "\n".join(rules)


def render_pdf(html_string: str) -> bytes:
    """Render HTML to PDF bytes using WeasyPrint when available, else headless Chromium."""
    try:
        from weasyprint import HTML

        return HTML(string=html_string).write_pdf()
    except OSError:
        pass

    browser = _find_chromium()
    if not browser:
        raise RuntimeError(
            "PDF engine unavailable: install WeasyPrint native Pango libraries "
            "or set CHROMIUM to a Chrome/Chromium/Edge executable."
        )

    fonts = _bundled_font_css()
    doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<style>{fonts}</style></head><body>{html_string}</body></html>"
    )
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "report.html"
        out = Path(tmp) / "report.pdf"
        src.write_text(doc, encoding="utf-8")
        proc = subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-background-networking",
                "--allow-file-access-from-files",
                "--no-pdf-header-footer",
                f"--print-to-pdf={out}",
                src.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode != 0 or not out.is_file():
            raise RuntimeError(
                f"Chromium PDF render failed (code {proc.returncode}): {proc.stderr[:400]}"
            )
        return out.read_bytes()

