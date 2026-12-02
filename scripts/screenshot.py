#!/usr/bin/env python3
"""Render preview screenshots of the built site with Playwright Chromium.

    python3 scripts/screenshot.py

Outputs (project root):
    preview-home.png        desktop, light theme, full page
    preview-home-dark.png   desktop, dark theme, viewport
    preview-tool.png        a tool page, desktop, light theme
    preview-mobile.png      mobile viewport
"""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"

# On minimal Linux images fontconfig may have no default config, which makes
# every bold heading fall back to a serif face. Use the local one when present.
LOCAL_FONTS = Path("/workspace/.local/browserlibs/etc/fonts")
if LOCAL_FONTS.exists():
    os.environ.setdefault("FONTCONFIG_PATH", str(LOCAL_FONTS))
    os.environ.setdefault("FONTCONFIG_FILE", str(LOCAL_FONTS / "fonts.conf"))
LOCAL_LIBS = Path("/workspace/.local/browserlibs/usr/lib/x86_64-linux-gnu")
if LOCAL_LIBS.exists():
    os.environ["LD_LIBRARY_PATH"] = str(LOCAL_LIBS) + (
        ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else ""
    )


def main() -> None:
    home = (DIST / "index.html").resolve().as_uri()
    tool = (DIST / "tools" / "lovable.html").resolve().as_uri()
    alt = (DIST / "alternatives" / "zapier-alternatives.html").resolve().as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        desktop = browser.new_context(viewport={"width": 1440, "height": 960}, device_scale_factor=1.5)
        page = desktop.new_page()
        page.goto(home, wait_until="networkidle")
        page.screenshot(path=str(ROOT / "preview-home.png"), full_page=True)

        page.goto(tool, wait_until="networkidle")
        page.screenshot(path=str(ROOT / "preview-tool.png"))

        page.goto(alt, wait_until="networkidle")
        page.screenshot(path=str(ROOT / "preview-alternatives.png"))

        dark = browser.new_context(
            viewport={"width": 1440, "height": 960}, device_scale_factor=1.5, color_scheme="dark"
        )
        dark_page = dark.new_page()
        dark_page.goto(home, wait_until="networkidle")
        dark_page.screenshot(path=str(ROOT / "preview-home-dark.png"))

        mobile = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        mobile_page = mobile.new_page()
        mobile_page.goto(home, wait_until="networkidle")
        mobile_page.screenshot(path=str(ROOT / "preview-mobile.png"))

        browser.close()

    for name in ("preview-home.png", "preview-home-dark.png", "preview-tool.png", "preview-alternatives.png", "preview-mobile.png"):
        path = ROOT / name
        print(f"{name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
