#!/usr/bin/env python3
"""Write the animated SVGs of README.md.

Outputs:
    assets/header.svg     portrait, headline and a conversation that changes problem
    assets/pipeline.svg   leads moving from a new message to a booked call

GitHub shows them as images: no scripts, no external files. Fonts are embedded as
subsets, and every animation is CSS. The static drawing is a complete state, so a
reader who prefers reduced motion still gets the message.

Usage: python3 scripts/build_svgs.py   (needs fonttools, brotli and pillow)
"""

from __future__ import annotations

import base64
import io
from html import escape

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image

from build_images import ASSETS, FONT_CACHE, LAVENDER, PAPER, PLUM, ROOT, fetch_fonts

MIST = "#ede8f8"

HEADLINE = ("Every lead, followed up.", "Automatically.")
GREETING = "I'm Diana Pinzon. What is going on?"
# The four problems of the portfolio's opening, each with what gets built
TALKS = [
    ("My leads wait for hours", "I set up replies on WhatsApp and email"),
    ("My team copies data by hand", "I connect the tools you already use"),
    ("I can't tell which ad sells", "I record where every lead comes from"),
    ("I depend on referrals", "I build your list and your cold email"),
]
TURN = 4.5  # seconds per problem

COLUMNS = ["New message", "Answered", "Call booked"]
LEADS = ["WhatsApp", "Web form", "Instagram"]


class Face:
    """One font instance: measures text and embeds only the glyphs it needs."""

    def __init__(self, family: str, file: str, axes: dict[str, float], text: str):
        self.family = family
        self.font = instantiateVariableFont(TTFont(FONT_CACHE / file), axes)
        self.text = text

    def width(self, text: str, size: float) -> float:
        cmap, metrics = self.font.getBestCmap(), self.font["hmtx"]
        units = sum(metrics[cmap[ord(char)]][0] for char in text)
        return units * size / self.font["head"].unitsPerEm

    def css(self) -> str:
        subsetter = subset.Subsetter(subset.Options())
        subsetter.populate(text=self.text)
        subsetter.subset(self.font)
        self.font.flavor = "woff2"
        buffer = io.BytesIO()
        self.font.save(buffer)
        data = base64.b64encode(buffer.getvalue()).decode()
        return f"@font-face{{font-family:{self.family};src:url(data:font/woff2;base64,{data})}}"


def bubble(x: float, y: float, text: str, face: Face, visitor: bool) -> str:
    """Speech bubble; `x` is the left edge, or the right edge for the visitor."""
    size, height, radius, tail = 25, 62, 28, 7
    width = face.width(text, size) + 50
    left = x - width if visitor else x
    a, b = radius, radius
    c, d = (tail, radius) if visitor else (radius, tail)
    path = (
        f"M{left + a:.1f} {y}h{width - a - b:.1f}a{b} {b} 0 0 1 {b} {b}v{height - b - c}"
        f"a{c} {c} 0 0 1 -{c} {c}h{-(width - c - d):.1f}a{d} {d} 0 0 1 -{d} -{d}"
        f"v{-(height - d - a)}a{a} {a} 0 0 1 {a} -{a}z"
    )
    fill, ink = (PLUM, PAPER) if visitor else (PAPER, PLUM)
    return (
        f'<path d="{path}" fill="{fill}"/><text x="{left + 25:.1f}" y="{y + 40}" '
        f'font-family="{face.family}" font-size="{size}" fill="{ink}">{escape(text)}</text>'
    )


def document(width: int, height: int, title: str, css: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img"><title>{escape(title)}</title>'
        f"<style>{css}</style>{body}</svg>\n"
    )


def write(name: str, svg: str) -> None:
    output = ASSETS / name
    output.write_text(svg, encoding="utf-8")
    print(output.relative_to(ROOT), f"{len(svg) // 1024} KB")


def portrait() -> str:
    buffer = io.BytesIO()
    image = Image.open(ASSETS / "portrait.webp").convert("RGB")
    image.crop((130, 200, 690, 760)).save(buffer, "JPEG", quality=84)
    return base64.b64encode(buffer.getvalue()).decode()


def header() -> str:
    problems = "".join(problem for problem, _ in TALKS)
    answers = "".join(answer for _, answer in TALKS)
    soft = {"wght": 400, "SOFT": 100, "opsz": 96, "WONK": 0}
    display = Face("D", "Fraunces.ttf", soft, "".join(HEADLINE))
    regular = Face(
        "R", "InstrumentSans.ttf", {"wght": 400, "wdth": 100}, GREETING + answers
    )
    bold = Face("B", "InstrumentSans.ttf", {"wght": 700, "wdth": 100}, problems)

    talks = "".join(
        f'<g class="talk" style="--d:{i * TURN}s">'
        f'<g class="ask">{bubble(1224, 304, problem, bold, True)}</g>'
        f'<g class="reply">{bubble(410, 376, answer, regular, False)}</g></g>'
        for i, (problem, answer) in enumerate(TALKS)
    )
    greeting = bubble(410, 232, GREETING, regular, False)
    total = TURN * len(TALKS)

    def at(second: float) -> str:
        return f"{second / total * 100:.2f}%"

    css = (
        display.css()
        + regular.css()
        + bold.css()
        + f"""
.talk{{opacity:0}}.talk:first-child{{opacity:1}}
@media (prefers-reduced-motion:no-preference){{
.talk,.talk:first-child{{opacity:0;animation:turn {total}s linear var(--d) infinite}}
.ask{{animation:ask {total}s cubic-bezier(.2,.8,.2,1) var(--d) infinite backwards}}
.reply{{animation:reply {total}s cubic-bezier(.2,.8,.2,1) var(--d) infinite backwards}}}}
@keyframes turn{{0%,{at(TURN - 0.3)}{{opacity:1}}{at(TURN)},100%{{opacity:0}}}}
@keyframes ask{{0%{{opacity:0;transform:translateY(24px)}}{at(0.4)},100%{{opacity:1;transform:none}}}}
@keyframes reply{{0%,{at(1.1)}{{opacity:0;transform:translateY(24px)}}{at(1.5)},100%{{opacity:1;transform:none}}}}
"""
    )
    lines = "".join(
        f'<text x="410" y="{112 + i * 80}" font-family="D" font-size="80" '
        f'letter-spacing="-2.4" fill="{PLUM}">{line}</text>'
        for i, line in enumerate(HEADLINE)
    )
    body = (
        f'<rect width="1280" height="470" fill="{LAVENDER}"/>'
        '<clipPath id="c"><circle cx="206" cy="235" r="150"/></clipPath>'
        f'<image href="data:image/jpeg;base64,{portrait()}" x="56" y="85" '
        'width="300" height="300" clip-path="url(#c)"/>'
        f"{lines}{greeting}<g>{talks}</g>"
    )
    return document(1280, 470, f"Diana Pinzon. {' '.join(HEADLINE)}", css, body)


def pipeline() -> str:
    sans = "InstrumentSans.ttf"
    regular = Face("R", sans, {"wght": 400, "wdth": 100}, "".join(LEADS))
    bold = Face("B", sans, {"wght": 700, "wdth": 100}, "".join(COLUMNS))
    column, gap, top, loop = 392, 24, 96, 12
    step = column + gap

    columns = "".join(
        f'<rect x="{28 + i * step}" y="24" width="{column}" height="332" rx="28" fill="{MIST}"/>'
        f'<text x="{56 + i * step}" y="72" font-family="B" font-size="27" fill="{PLUM}">{name}</text>'
        for i, name in enumerate(COLUMNS)
    )
    # Without motion each lead rests in a different column
    cards = "".join(
        f'<g class="card" style="--rest:{i * step}px;--d:{i * 1.3}s">'
        f'<rect class="tile" x="52" y="{top + i * 82}" width="344" height="70" rx="22" '
        f'fill="{(PAPER, LAVENDER, PLUM)[i]}"/>'
        f'<text class="label" x="78" y="{top + 44 + i * 82}" font-family="R" font-size="26" '
        f'fill="{(PLUM, PLUM, PAPER)[i]}">{name}</text></g>'
        for i, name in enumerate(LEADS)
    )
    css = (
        regular.css()
        + bold.css()
        + f"""
.card{{transform:translateX(var(--rest))}}
@media (prefers-reduced-motion:no-preference){{
.card{{animation:move {loop}s cubic-bezier(.5,0,.2,1) var(--d) infinite backwards}}
.tile{{animation:tile {loop}s linear var(--d) infinite backwards}}
.label{{animation:label {loop}s linear var(--d) infinite backwards}}}}
@keyframes move{{0%{{opacity:0;transform:translateY(20px)}}4%,18%{{opacity:1;transform:none}}
25%,43%{{opacity:1;transform:translateX({step}px)}}50%,82%{{opacity:1;transform:translateX({2 * step}px)}}
86%,100%{{opacity:0;transform:translateX({2 * step}px)}}}}
@keyframes tile{{0%,18%{{fill:{PAPER}}}25%,43%{{fill:{LAVENDER}}}50%,100%{{fill:{PLUM}}}}}
@keyframes label{{0%,43%{{fill:{PLUM}}}50%,100%{{fill:{PAPER}}}}}
"""
    )
    body = f'<rect width="1280" height="380" rx="28" fill="{PAPER}"/>{columns}{cards}'
    title = "A lead arrives by message, gets an answer and ends in a booked call"
    return document(1280, 380, title, css, body)


def main() -> None:
    fetch_fonts()
    write("header.svg", header())
    write("pipeline.svg", pipeline())


if __name__ == "__main__":
    main()
