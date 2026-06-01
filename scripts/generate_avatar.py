#!/usr/bin/env python3
"""Procedurally generate a cute anime-girl avatar (SVG) and rasterize it to PNG.

Discord rejects SVG uploads, so we always emit PNG. The look is deterministic for a given
--seed (use the bot name) so re-runs reproduce the same character.

Usage:
  python generate_avatar.py --out .bootstrap/avatar.png --seed "mira" [--size 512] [--keep-svg]
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

HAIR = ["#ff9ec4", "#c9a7ff", "#9ad7d1", "#ffd27a", "#a7c7ff", "#ffb3a7", "#b8e986", "#d8a0ff"]
HAIR_SHADE = ["#e87fa8", "#ab87e0", "#79bdb6", "#e8b85c", "#86a8e8", "#e89384", "#98cf63", "#bb7fe8"]
EYES = ["#7b5cff", "#2bb3c0", "#ff6f91", "#3a8f4f", "#c0561f", "#5566d6"]
BG = [("#fde7f1", "#f7c8e0"), ("#e7f0fd", "#c8dbf7"), ("#e9fdf3", "#c8f7e0"),
      ("#fdf6e7", "#f7e6c8"), ("#f3e7fd", "#e0c8f7")]
SKIN = "#ffe6d5"
SKIN_SHADE = "#ffd2bd"


def pick(seed: str, salt: str, options):
    h = int(hashlib.sha256((seed + "|" + salt).encode()).hexdigest(), 16)
    return options[h % len(options)]


def build_svg(seed: str) -> str:
    hair = pick(seed, "hair", HAIR)
    hair_i = HAIR.index(hair)
    hair_shade = HAIR_SHADE[hair_i]
    eye = pick(seed, "eye", EYES)
    bg1, bg2 = pick(seed, "bg", BG)
    accessory = pick(seed, "acc", ["bow", "star", "none", "flower"])
    bang = pick(seed, "bang", ["straight", "split", "swoop"])

    # Bang front path variants over the forehead.
    if bang == "straight":
        bang_path = "M150 180 Q256 150 362 180 Q360 250 320 250 Q300 200 256 205 Q212 200 192 250 Q152 250 150 180 Z"
    elif bang == "split":
        bang_path = "M150 180 Q256 140 362 180 Q360 255 312 250 Q296 195 256 235 Q216 195 200 250 Q152 255 150 180 Z"
    else:  # swoop
        bang_path = "M150 180 Q256 145 362 180 Q360 250 318 248 Q290 185 235 220 Q205 205 196 250 Q152 250 150 180 Z"

    if accessory == "bow":
        acc = ('<g transform="translate(330 150)">'
               f'<path d="M0 0 L-34 -20 L-34 20 Z" fill="{hair_shade}"/>'
               f'<path d="M0 0 L34 -20 L34 20 Z" fill="{hair_shade}"/>'
               f'<circle r="9" fill="{hair}"/></g>')
    elif accessory == "star":
        acc = ('<g transform="translate(330 148)" fill="#fff3b0" stroke="#f0c419" stroke-width="2">'
               '<path d="M0 -18 L5 -5 L19 -5 L8 4 L12 18 L0 9 L-12 18 L-8 4 L-19 -5 L-5 -5 Z"/></g>')
    elif accessory == "flower":
        acc = ('<g transform="translate(330 150)" fill="#ff8fb1">'
               '<circle cx="0" cy="-12" r="8"/><circle cx="11" cy="-4" r="8"/>'
               '<circle cx="7" cy="9" r="8"/><circle cx="-7" cy="9" r="8"/>'
               '<circle cx="-11" cy="-4" r="8"/><circle r="6" fill="#ffe08a"/></g>')
    else:
        acc = ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{bg1}"/>
      <stop offset="1" stop-color="{bg2}"/>
    </linearGradient>
    <radialGradient id="cheek" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="#ff9eb5" stop-opacity="0.8"/>
      <stop offset="1" stop-color="#ff9eb5" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <rect width="512" height="512" rx="96" fill="url(#bg)"/>

  <!-- back hair -->
  <path d="M120 250 Q110 120 256 96 Q402 120 392 250 Q420 380 360 430 L152 430 Q92 380 120 250 Z" fill="{hair_shade}"/>

  <!-- face -->
  <ellipse cx="256" cy="270" rx="118" ry="132" fill="{SKIN}"/>
  <ellipse cx="256" cy="300" rx="118" ry="102" fill="{SKIN}"/>
  <path d="M170 320 Q256 410 342 320 Q330 372 256 380 Q182 372 170 320 Z" fill="{SKIN_SHADE}" opacity="0.5"/>

  <!-- blush -->
  <ellipse cx="196" cy="312" rx="26" ry="16" fill="url(#cheek)"/>
  <ellipse cx="316" cy="312" rx="26" ry="16" fill="url(#cheek)"/>

  <!-- eyes -->
  <g>
    <ellipse cx="208" cy="280" rx="30" ry="38" fill="#ffffff"/>
    <ellipse cx="304" cy="280" rx="30" ry="38" fill="#ffffff"/>
    <circle cx="210" cy="284" r="22" fill="{eye}"/>
    <circle cx="302" cy="284" r="22" fill="{eye}"/>
    <circle cx="210" cy="286" r="11" fill="#241c33"/>
    <circle cx="302" cy="286" r="11" fill="#241c33"/>
    <circle cx="203" cy="276" r="7" fill="#ffffff"/>
    <circle cx="295" cy="276" r="7" fill="#ffffff"/>
    <circle cx="216" cy="293" r="4" fill="#ffffff" opacity="0.8"/>
    <circle cx="308" cy="293" r="4" fill="#ffffff" opacity="0.8"/>
  </g>

  <!-- eyebrows -->
  <path d="M184 244 Q208 234 234 244" stroke="{hair_shade}" stroke-width="5" fill="none" stroke-linecap="round"/>
  <path d="M278 244 Q302 234 328 244" stroke="{hair_shade}" stroke-width="5" fill="none" stroke-linecap="round"/>

  <!-- nose + mouth -->
  <path d="M252 312 Q256 318 260 312" stroke="{SKIN_SHADE}" stroke-width="3" fill="none" stroke-linecap="round"/>
  <path d="M238 342 Q256 360 274 342" stroke="#d8607a" stroke-width="5" fill="none" stroke-linecap="round"/>

  <!-- front hair / bangs -->
  <path d="M120 250 Q110 120 256 96 Q402 120 392 250 Q372 196 256 188 Q140 196 120 250 Z" fill="{hair}"/>
  <path d="{bang_path}" fill="{hair}"/>
  <path d="M150 180 Q150 300 132 360 Q120 300 124 220 Z" fill="{hair}"/>
  <path d="M362 180 Q362 300 380 360 Q392 300 388 220 Z" fill="{hair}"/>

  {acc}
</svg>'''


def rasterize(svg: str, out: Path, size: int) -> str:
    """Render SVG -> PNG. Tries cairosvg (best fidelity) then svglib+reportlab (pure-Python,
    works on Windows without system cairo). Returns the renderer name used."""
    errors = []
    try:
        import cairosvg
        cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(out),
                         output_width=size, output_height=size)
        return "cairosvg"
    except Exception as e:  # ImportError or missing system cairo
        errors.append(f"cairosvg: {e}")
    try:
        from reportlab.graphics import renderPM
        from svglib.svglib import svg2rlg
        tmp = out.with_suffix(".svg")
        tmp.write_text(svg, encoding="utf-8")
        drawing = svg2rlg(str(tmp))
        renderPM.drawToFile(drawing, str(out), fmt="PNG")
        return "svglib"
    except Exception as e:
        errors.append(f"svglib: {e}")
    raise RuntimeError("No SVG rasterizer worked. Install one: pip install -r requirements.txt "
                       "(cairosvg, or the pure-Python svglib+reportlab fallback). Details: "
                       + " | ".join(errors))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", default="agent")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--keep-svg", action="store_true")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    svg = build_svg(args.seed)

    if args.keep_svg:
        out.with_suffix(".svg").write_text(svg, encoding="utf-8")

    try:
        renderer = rasterize(svg, out, args.size)
    except RuntimeError as e:
        print(f"ERROR: {e}", flush=True)
        return 2

    if not args.keep_svg:
        out.with_suffix(".svg").unlink(missing_ok=True)
    print(f"AVATAR_PNG={out} renderer={renderer}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
