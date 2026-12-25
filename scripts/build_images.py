#!/usr/bin/env python3
"""Render the README header and the LinkedIn banner to match the portfolio.

Outputs (both at double density):
    assets/header.png            1280x400, top of README.md
    assets/linkedin-banner.png   1584x396, LinkedIn profile background

LinkedIn layout: on desktop the profile photo covers about 568x264 px of the
lower-left corner, and mobile shows roughly the central 60% of the width. The
message sits in the centre and the lower-left corner stays empty. LinkedIn
prints the name below the banner, so the banner does not repeat it.

Usage: python3 scripts/build_images.py   (needs Google Chrome or Chromium)
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT_CACHE = ROOT / ".fonts"
FONT_SOURCE = "https://github.com/google/fonts/raw/main/ofl"
FONTS = {
    "Fraunces.ttf": f"{FONT_SOURCE}/fraunces/Fraunces%5BSOFT,WONK,opsz,wght%5D.ttf",
    "InstrumentSans.ttf": f"{FONT_SOURCE}/instrumentsans/InstrumentSans%5Bwdth,wght%5D.ttf",
}

LAVENDER, PLUM, PAPER = "#bba8f2", "#2a1b2e", "#faf8fd"

STYLE = f"""
@font-face {{ font-family: Display; src: url("{(FONT_CACHE / 'Fraunces.ttf').as_uri()}"); font-weight: 100 900; }}
@font-face {{ font-family: Body; src: url("{(FONT_CACHE / 'InstrumentSans.ttf').as_uri()}"); font-weight: 400 700; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ position: relative; overflow: hidden; background: {LAVENDER}; color: {PLUM}; font-family: Body; }}
h1 {{ font: 700 1px/0.98 Display; letter-spacing: -0.03em; font-variation-settings: "SOFT" 100, "opsz" 96; }}
"""

HEADER = f"""
<style>
  .copy {{ position: absolute; left: 56px; top: 50px; }}
  h1 {{ font-size: 84px; }}
  p {{ margin-top: 26px; font-size: 26px; }}
  img {{ position: absolute; inset: 0 0 0 auto; width: 400px; height: 400px; object-fit: cover; object-position: 50% 45%; }}
</style>
<div class="copy">
  <h1>Every lead,<br>followed up.<br>Automatically.</h1>
  <p><strong>Diana Pinzon</strong>, marketing and sales automation</p>
</div>
<img src="{(ASSETS / 'portrait.webp').as_uri()}" alt="">
"""

# The panel repeats the problem selector of the portfolio's home page
BANNER = f"""
<style>
  .copy {{ position: absolute; left: 600px; top: 52px; }}
  h1 {{ font-size: 82px; }}
  p {{ margin-top: 24px; font-size: 24px; }}
  ul {{ position: absolute; inset: 0 0 0 auto; width: 390px; padding: 0 28px; background: {PLUM}; color: {PAPER};
        display: grid; align-content: center; gap: 8px; list-style: none; font-size: 22px; font-weight: 700; }}
  li {{ padding: 17px 18px; border-radius: 9px; }}
  li:first-child {{ background: {LAVENDER}; color: {PLUM}; }}
</style>
<div class="copy">
  <h1>Every lead,<br>followed up.<br>Automatically.</h1>
  <p>n8n, GoHighLevel, HubSpot and custom software</p>
</div>
<ul>
  <li>My leads wait for hours</li>
  <li>We copy data by hand</li>
  <li>I can't tell which ad sells</li>
  <li>I depend on referrals</li>
</ul>
"""


def fetch_fonts() -> None:
    FONT_CACHE.mkdir(exist_ok=True)
    for name, url in FONTS.items():
        target = FONT_CACHE / name
        if not target.exists():
            urllib.request.urlretrieve(url, target)


def render(body: str, width: int, height: int, output: Path) -> None:
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None:
        raise SystemExit("Google Chrome or Chromium is required")
    html = (
        f'<!doctype html><meta charset="utf-8"><style>{STYLE}'
        f"body {{ width: {width}px; height: {height}px; }}</style>{body}"
    )
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "page.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run(
            [
                chrome,
                "--headless=new",
                "--hide-scrollbars",
                "--allow-file-access-from-files",
                "--force-device-scale-factor=2",
                f"--window-size={width},{height}",
                f"--screenshot={output}",
                page.as_uri(),
            ],
            check=True,
            capture_output=True,
        )
    print(output.relative_to(ROOT))


def main() -> None:
    fetch_fonts()
    render(HEADER, 1280, 400, ASSETS / "header.png")
    render(BANNER, 1584, 396, ASSETS / "linkedin-banner.png")


if __name__ == "__main__":
    main()
