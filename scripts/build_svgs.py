#!/usr/bin/env python3
"""Write the animated SVGs of README.md.

Outputs:
    assets/header.svg     portrait, job title and a conversation that changes problem
    assets/services.svg   the four things she builds, each one at work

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

HEADLINE = ("Marketing and sales", "automation")
GREETING = "I'm Diana Pinzon. What is going on?"
# The four problems of the portfolio's opening, each with what gets built
TALKS = [
    ("My leads wait for hours", "I set up replies on WhatsApp and email"),
    ("My team copies data by hand", "I connect the tools you already use"),
    ("I can't tell which ad sells", "I record where every lead comes from"),
    ("I depend on referrals", "I build your list and your cold email"),
]
TURN = 4.5  # seconds per problem

SERVICES = [
    "Instant replies",
    "Connected tools",
    "Measured campaigns",
    "Outbound prospecting",
]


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


def services() -> str:
    """Four tiles; every drawing rests in its finished state."""
    sans = "InstrumentSans.ttf"
    tools, sources = ["Form", "CRM", "Report"], ["Ads", "Web", "Email"]
    question, answer = "Do you have slots?", "Yes, pick a time"
    regular = Face(
        "R", sans, {"wght": 400, "wdth": 100}, question + answer + "".join(tools + sources)
    )
    display = Face(
        "D", "Fraunces.ttf", {"wght": 400, "SOFT": 100, "opsz": 96, "WONK": 0}, "".join(SERVICES)
    )
    width, height, gap, loop = 628, 330, 24, 7

    def label(x: float, y: float, text: str, ink: str = PLUM, anchor: str = "middle") -> str:
        return (
            f'<text x="{x}" y="{y}" font-family="R" font-size="25" text-anchor="{anchor}" '
            f'fill="{ink}">{text}</text>'
        )

    replies = (
        f'<g class="a pop" style="--d:0s">{bubble(40, 116, question, regular, False)}</g>'
        f'<g class="a pop" style="--d:.9s">{bubble(588, 208, answer, regular, True)}</g>'
    )
    connected = (
        f'<path d="M110 196H518" stroke="{LAVENDER}" stroke-width="10"/>'
        + f'<circle class="a data" cx="110" cy="196" r="15" fill="{PLUM}"/>'
        + "".join(
            f'<g class="a beat" style="--d:{i * 1.2}s"><circle cx="{110 + i * 204}" cy="196" r="66" '
            f'fill="{(PAPER, LAVENDER, PLUM)[i]}"/>'
            f'{label(110 + i * 204, 205, name, (PLUM, PLUM, PAPER)[i])}</g>'
            for i, name in enumerate(tools)
        )
    )
    measured = "".join(
        label(40, 137 + i * 66, name, anchor="start")
        + f'<rect class="a grow" style="--d:{i * 0.25}s" x="130" y="{106 + i * 66}" '
        f'width="{(210, 458, 130)[i]}" height="46" rx="23" fill="{(PAPER, PLUM, PAPER)[i]}"/>'
        for i, name in enumerate(sources)
    )
    # A list of people; the ones that fit light up and each gets its own email
    fits = {1, 3, 4}
    outbound = "".join(
        f'<circle cx="{82 + i * 116}" cy="152" r="42" fill="{PAPER}"/>'
        + (
            f'<circle class="a pop" style="--d:{i * 0.4}s" cx="{82 + i * 116}" cy="152" r="42" fill="{LAVENDER}"/>'
            f'<g class="a pop" style="--d:{0.6 + i * 0.4}s"><rect x="{40 + i * 116}" y="216" width="84" height="58" '
            f'rx="14" fill="{PLUM}"/><path d="M{56 + i * 116} 234l26 20 26 -20" fill="none" '
            f'stroke="{PAPER}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></g>'
            if i in fits
            else ""
        )
        for i in range(5)
    )
    tiles = "".join(
        f'<g transform="translate({(i % 2) * (width + gap)} {(i // 2) * (height + gap)})">'
        f'<rect width="{width}" height="{height}" rx="36" fill="{MIST}"/>'
        f'<text x="40" y="72" font-family="D" font-size="42" letter-spacing="-1" fill="{PLUM}">{name}</text>'
        f"{drawing}</g>"
        for i, (name, drawing) in enumerate(
            zip(SERVICES, (replies, connected, measured, outbound), strict=True)
        )
    )
    css = (
        display.css()
        + regular.css()
        + f"""
.a{{transform-box:fill-box;transform-origin:center}}.grow{{transform-origin:left}}.data{{opacity:0}}
@media (prefers-reduced-motion:no-preference){{
.a{{animation:pop {loop}s cubic-bezier(.3,1.5,.5,1) var(--d,0s) infinite backwards}}
.beat{{animation-name:beat}}.grow{{animation-name:grow;animation-timing-function:cubic-bezier(.2,.8,.2,1)}}
.data{{animation:data {loop}s cubic-bezier(.5,0,.2,1) infinite}}}}
@keyframes pop{{0%,3%{{opacity:0;transform:scale(.6)}}10%,80%{{opacity:1;transform:none}}85%,100%{{opacity:0;transform:none}}}}
@keyframes beat{{0%,3%{{transform:none}}7%{{transform:scale(1.12)}}14%,100%{{transform:none}}}}
@keyframes data{{0%{{opacity:0;transform:none}}5%{{opacity:1;transform:none}}
17%,22%{{opacity:1;transform:translateX(204px)}}34%{{opacity:1;transform:translateX(408px)}}38%,100%{{opacity:0;transform:translateX(408px)}}}}
@keyframes grow{{0%,3%{{transform:scaleX(.1)}}18%,85%{{transform:none}}100%{{transform:scaleX(.1)}}}}
"""
    )
    total = 2 * height + gap
    return document(1280, total, "What I build: " + ", ".join(SERVICES), css, tiles)


def main() -> None:
    fetch_fonts()
    write("header.svg", header())
    write("services.svg", services())


if __name__ == "__main__":
    main()
