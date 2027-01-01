"""Commit Grid navigation and reusable motion accents."""
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

ROOT = Path(__file__).resolve().parents[1]
MOTION = """<style>
@media (prefers-reduced-motion:reduce) { .moving {display:none} }
@media (prefers-reduced-motion:no-preference) {
  .tile {animation:light 2.8s ease-in-out infinite}
  @keyframes light {0%,65%,100%{opacity:1} 35%{opacity:.5}}
}
</style>"""


def arrow(x, y):
    cells = "".join(
        f'<rect x="{i*5}" y="{j*5}" width="4" height="4" rx=".7"/>'
        for j in range(5) for i in range(5)
        if i+j == 4 or (j == 0 and i >= 1) or (i == 4 and j <= 3))
    return f"""<g transform="translate({x} {y})" fill="#39d353">
<g class="moving" fill="#afffc3"><animateTransform attributeName="transform" type="translate"
values="0 0;5 -5;0 0;0 0" keyTimes="0;.2;.4;1" dur="2.6s" repeatCount="indefinite"/>
<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;.2;.4;1" dur="2.6s" repeatCount="indefinite"/>{cells}</g>
<g>{cells}</g></g>"""


def buttons(links):
    folder = ROOT / "links"
    folder.mkdir(exist_ok=True)
    result = []
    for link in links:
        if not link["url"]:
            continue
        name = link["label"]
        slug = link["slug"]
        tiles = "".join(
            f'<rect class="tile" x="{24+i%2*15}" y="{22+i//2*15}" width="13" height="13" '
            f'rx="2" fill="{color}" style="animation-delay:{i*160}ms"/>'
            for i, color in enumerate(("#006d32", "#26a641", "#26a641", "#39d353")))
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="276" height="72" viewBox="0 0 276 72" role="img">
<title>{escape(name)}</title>
{MOTION}
<rect x=".5" y=".5" width="275" height="71" rx="12" fill="#09140d" stroke="#235332"/>
{tiles}
<text x="70" y="44" font-family="ui-monospace,Menlo,Consolas,monospace" font-size="22" font-weight="700" fill="#e6f4ea">{escape(name)}</text>
{arrow(226, 24)}
</svg>
"""
        (folder / f"{slug}.svg").write_text(svg)
        result.append(f'<p align="center"><a href={quoteattr(link["url"])}>'
                      f'<img src="./links/{slug}.svg" width="276" alt={quoteattr(name)} /></a></p>')
    return result
