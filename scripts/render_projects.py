#!/usr/bin/env python3
"""Render a linked README panel per project with a 15×15 pixel illustration."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from render_links import arrow

ROOT = Path(__file__).resolve().parents[1]
COLORS = ("#102218", "#0e4429", "#006d32", "#26a641", "#39d353")

# Each digit is a contribution intensity. Dots mark the inactive grid.
ICONS = {
    "aha": """
...............
......444......
....4444444....
...344...444...
...34.....44...
...34..4..44...
...33.....34...
....33...34....
.....33334.....
......334......
.......4.......
...221...122...
..32.......23..
...333444333...
...............
""",
    "bytebound": """
...............
...............
........3......
........4......
....3...4.3....
...4...3...4...
..4....4....4..
.4.....4.....4.
..4....4....4..
...4...3...4...
....3.4...3....
......4........
......3........
...............
...............
""",
    "cebucleanai": """
...............
.333.......333.
.3...........3.
.3........4..3.
.......3444....
.....344344....
....3443443....
....3434433....
....434333.....
....3..........
...3...........
.3...........3.
.3...........3.
.333.......333.
...............
""",
}


def pixel_art(slug):
    # A ripple from the map pin, a left-to-right code sweep, or a vertical leaf scan.
    phase = {
        "aha": lambda x, y: round(((x - 7)**2 + (y - 5)**2)**0.5 * 145),
        "bytebound": lambda x, y: x * 105,
        "cebucleanai": lambda x, y: y * 110,
    }[slug]
    cells = []
    for y, row in enumerate(ICONS[slug].split()):
        for x, pixel in enumerate(row):
            level = 0 if pixel == "." else int(pixel)
            motion = f' class="lit" style="animation-delay:{phase(x, y)}ms"' if level else ""
            cells.append(
                f'<rect x="{x*7}" y="{y*7}" width="6" height="6" rx="1" '
                f'fill="{COLORS[level]}"{motion}/>'
            )
    return "\n".join(cells)


def accent(slug):
    if slug == "aha":
        return """<circle cx="52" cy="38" r="4" stroke="#9affb2" fill="none" stroke-width="2">
<animate attributeName="r" values="4;35;35" dur="2.2s" repeatCount="indefinite"/>
<animate attributeName="opacity" values="1;0;0" dur="2.2s" repeatCount="indefinite"/>
</circle>"""
    if slug == "bytebound":
        return """<path d="M23 94h16" stroke="#afffc3" stroke-width="4">
<animateTransform attributeName="transform" type="translate" values="0 0;21 0;42 0;0 0"
calcMode="discrete" dur="1.8s" repeatCount="indefinite"/></path>"""
    return """<path d="M6 10H98" stroke="#afffc3" stroke-width="2" stroke-dasharray="6 1">
<animateTransform attributeName="transform" type="translate" values="0 0;0 82;0 0"
dur="3s" repeatCount="indefinite"/></path>"""


def render(project):
    name = escape(project["name"])
    description = escape(project["description"])
    stack = escape(" · ".join(project["stack"]))
    status = ""
    if project.get("status"):
        status = (f'<text x="{152 + len(project["name"]) * 18 + 16}" y="44" '
                  f'font-size="15" fill="#95b8a0">{escape(project["status"])}</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="144" viewBox="0 0 860 144" role="img" aria-labelledby="title description">
<title id="title">{name}</title>
<desc id="description">{description} {stack}</desc>
<style>
@media (prefers-reduced-motion:reduce) {{.moving {{display:none}}}}
@media (prefers-reduced-motion: no-preference) {{
  .lit {{ animation: sweep 2.8s ease-in-out infinite; }}
  @keyframes sweep {{
    0%, 26%, 100% {{ opacity: 1; }}
    7% {{ opacity: .4; }}
    14% {{ opacity: 1; fill: #bcffcc; }}
  }}
}}
</style>
<rect x=".5" y=".5" width="859" height="143" rx="12" fill="#09140d" stroke="#193322"/>
<g transform="translate(22 20)">
{pixel_art(project["slug"])}
<g class="moving">{accent(project["slug"])}</g>
</g>
<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">
<text x="152" y="45" fill="#e6f4ea" font-weight="700" font-size="29">{name}</text>
{status}
<text x="152" y="80" fill="#e6f4ea" font-size="18">{description}</text>
<text x="152" y="115" fill="#39d353" font-size="16">{stack}</text>
</g>
{arrow(808, 24)}
</svg>
"""


def main():
    target = ROOT / "projects"
    target.mkdir(exist_ok=True)
    for project in json.loads((ROOT / "projects.json").read_text(encoding="utf-8")):
        (target / (project["slug"] + ".svg")).write_text(render(project), encoding="utf-8")


if __name__ == "__main__":
    main()
