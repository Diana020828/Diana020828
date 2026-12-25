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
h1 {{ font: 400 1px/1.02 Display; letter-spacing: -0.03em; font-variation-settings: "SOFT" 100, "opsz" 96; }}
p {{ width: max-content; padding: 17px 24px; border-radius: 28px 28px 28px 7px; background: {PAPER}; }}
p.visitor {{ margin-left: auto; border-radius: 28px 28px 7px 28px; background: {PLUM}; color: {PAPER}; font-weight: 700; }}
"""

HEADER = f"""
<style>
  img {{ position: absolute; left: 56px; top: 50px; width: 300px; height: 300px; border-radius: 50%; object-view-box: inset(20% 13.75% 24% 16.25%); }}
  .copy {{ position: absolute; left: 410px; right: 56px; top: 46px; }}
  h1 {{ font-size: 80px; }}
  p {{ margin-top: 26px; font-size: 24px; }}
  p.visitor {{ margin-top: 10px; }}
</style>
<img src="{(ASSETS / 'portrait.webp').as_uri()}" alt="">
<div class="copy">
  <h1>Every lead, followed up.<br>Automatically.</h1>
  <p>I'm Diana Pinzon. What is going on?</p>
  <p class="visitor">My leads wait for hours</p>
</div>
"""

# The conversation of the portfolio's home page
BANNER = f"""
<style>
  h1 {{ position: absolute; left: 600px; top: 40px; font-size: 76px; }}
  .talk {{ position: absolute; left: 600px; right: 56px; top: 216px; }}
  p {{ font-size: 23px; }}
  p.visitor {{ margin-top: 10px; }}
</style>
<h1>Every lead, followed up.<br>Automatically.</h1>
<div class="talk">
  <p>What is going on in your sales?</p>
  <p class="visitor">I can't tell which ad sells</p>
</div>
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
