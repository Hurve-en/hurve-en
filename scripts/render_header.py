#!/usr/bin/env python3
"""Build the profile header from the committed ASCII portrait, no photo needed."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
RAMP = " .`:-=+*cs#%@"
GREENS = ("#102317", "#193322", "#0e4429", "#006d32", "#16933f", "#26a641", "#39d353")
# Seven rows per glyph, each row a five-bit mask from left to right.
TYPE = {
    "H": (17, 17, 17, 31, 17, 17, 17),
    "u": (0, 0, 17, 17, 17, 19, 13),
    "r": (0, 0, 22, 25, 16, 16, 16),
    "v": (0, 0, 17, 17, 17, 10, 4),
    "e": (0, 0, 14, 17, 31, 16, 14),
    "n": (0, 0, 22, 25, 17, 17, 17),
}


def portrait():
    lines = ET.parse(ROOT / "ascii-portrait.svg").findall(".//{*}text[@textLength]")
    # Sample the original 5:9 character cells into square pixels, cropping at
    # the shoulders. Preserve the spaces so the glasses and hair stay aligned.
    size = 40
    source_width = len(lines[0].text)
    source_height = round(source_width * 5 / 9)
    for y in range(size):
        row = []
        top, bottom = round(y * source_height / size), round((y + 1) * source_height / size)
        for x in range(size):
            left, right = round(x * source_width / size), round((x + 1) * source_width / size)
            samples = [RAMP.index(c) for line in lines[top:bottom] for c in line.text[left:right]]
            brightness = sum(samples) / len(samples)
            row.append(min(6, round(brightness * 0.63)))
        yield row


def wordmark(name):
    for y in range(7):
        row = []
        for letter in name:
            row.extend(6 if TYPE[letter][y] & mask else 0 for mask in (16, 8, 4, 2, 1))
            row.append(0)
        yield row[:-1]


def matrix(rows, pitch, gap):
    # A single path per shade keeps the portrait small and animation lightweight.
    paths = [[] for _ in GREENS]
    side = pitch - gap
    for y, row in enumerate(rows):
        for x, level in enumerate(row):
            paths[level].append(f"M{x*pitch} {y*pitch}h{side}v{side}h-{side}Z")
    return "\n".join(
        f'<path fill="{GREENS[i]}" d="{"".join(cells)}"/>'
        for i, cells in enumerate(paths) if cells
    )


def main():
    profile = json.loads((ROOT / "profile.json").read_text())
    name = profile["name"]
    headline = escape(profile["headline"])
    username = escape(profile["username"])
    handle = escape(profile["handle"])
    if set(name) <= TYPE.keys() and len(name) <= 7:
        title = "".join(
            f'<g transform="translate({i*78} 0)"><g class="letter" '
            f'style="animation-delay:{i*135}ms">{matrix(wordmark(c), 13, 2)}</g></g>'
            for i, c in enumerate(name)
        )
    else:
        title = f'<text y="80" font-weight="bold" font-size="80" fill="#39d353">{escape(name)}</text>'
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="280" viewBox="0 0 860 280" role="img" aria-labelledby="title">
<title id="title">{escape(name)} (@{username}) — CS student · {headline}</title>
<style>
@media (prefers-reduced-motion:reduce) {{.scan {{display:none}}}}
text {{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}
@media (prefers-reduced-motion: no-preference) {{
  @keyframes wave {{
    0%, 20%, 100% {{transform:translateY(0)}}
    9% {{transform:translateY(-9px)}}
  }}
  @keyframes blink {{50% {{opacity:0}}}}
  .letter {{animation:wave 4s ease-in-out infinite}}
  .cursor {{animation:blink 1.2s steps(1) infinite}}
}}
</style>
<rect x=".5" y=".5" width="859" height="279" rx="12" fill="#09140d" stroke="#193322"/>
<g transform="translate(22 21)">
{matrix(portrait(), 6, 1)}
<g class="scan" opacity="0">
<animateTransform attributeName="transform" type="translate" values="0 4;0 236;0 236" keyTimes="0;.85;1" dur="3.6s" repeatCount="indefinite"/>
<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.06;.78;.85;1" dur="3.6s" repeatCount="indefinite"/>
<path d="M0 0H239" stroke="#7bff95" stroke-width="2" stroke-dasharray="5 1"/>
<path d="M0 -4H239" stroke="#39d353" stroke-width="4" stroke-dasharray="5 1" opacity=".45"/>
</g>
</g>
<g transform="translate(300 0)">
<text y="51" font-size="16" fill="#95b8a0">~/{handle} $ whoami</text>
<rect class="cursor" x="{(len(profile['handle'])+11)*10}" y="37" width="9" height="16" fill="#39d353"/>
<g transform="translate(0 73)">
{title}
</g>
<text y="208" font-size="18" font-weight="bold" fill="#e6f4ea">{headline}</text>
<text y="243" font-size="18" fill="#39d353">CS student · @{username}</text>
</g>
</svg>
"""
    (ROOT / "header.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
