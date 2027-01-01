#!/usr/bin/env python3
"""Render aligned weekly totals and a daily contribution grid from the same year."""
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTE = ["#102218", "#0e4429", "#006d32", "#26a641", "#39d353"]
INK, MUTED, ACCENT = "#e6f4ea", "#95b8a0", PALETTE[-1]
PITCH, LEFT, TOP = 15, 40, 219


def label(x, y, text, size=13, color=MUTED, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{text}</text>')


def square(x, y, size, level):
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" '
            f'rx="2" fill="{PALETTE[level]}"/>')


def render(days, stats):
    first = date.fromisoformat(days[0]["date"])
    last = date.fromisoformat(days[-1]["date"])
    # The fetcher verifies consecutive dates. Pad only the first and final
    # columns so weekly bars and calendar cells share a Sunday-based axis.
    offset = (first.weekday() + 1) % 7
    weeks = [[] for _ in range(53)]
    for index, day in enumerate(days, start=offset):
        col, row = divmod(index, 7)
        weeks[col].append((row, day))
    weekly = [sum(d["count"] for _, d in week) for week in weeks]
    peak = max(weekly)

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 365" width="860" height="365" '
        'role="img" aria-labelledby="title desc" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">',
        '<title id="title">GitHub contribution activity</title>',
        f'<desc id="desc">{first} to {last}. {stats["total"]:,} contributions across '
        f'{stats["active_days"]} days. Current streak {stats["current_streak"]} days. '
        f'Longest streak {stats["longest_streak"]} days. Peak week {peak:,} contributions.</desc>',
        '<style>@keyframes trace{0%,6%,100%{opacity:0}1%{opacity:1}}'
        '@media (prefers-reduced-motion:no-preference){.marker{animation:trace 6s ease-out infinite}}</style>',
        '<rect x=".5" y=".5" width="859" height="364" rx="12" fill="#09140d" stroke="#193322"/>',
        label(56, 36, "Activity", 18, INK, weight=700),
        label(159, 36, "git shortlog", 14),
        label(831, 36, f"{first:%d %b %Y} – {last:%d %b %Y}", 14, anchor="end"),
        '<path d="M28 52H832 M28 127H832" stroke="#193322"/>',
    ]
    for i, level in enumerate([2, 4, 1, 3, 2, 4]):
        out.append(square(28 + i % 3 * 8, 23 + i // 3 * 8, 6, level))

    metrics = [
        ("Contributions", f'{stats["total"]:,}'),
        ("Active days", stats["active_days"]),
        ("Current streak", f'{stats["current_streak"]}d'),
        ("Longest streak", f'{stats["longest_streak"]}d'),
    ]
    for i, (name, value) in enumerate(metrics):
        x = 28 + i * 207
        out.append(label(x, 87, value, 27, ACCENT if not i else INK, weight=700))
        out.append(label(x, 109, name, 14))

    out.append(label(LEFT, 149, f"Weekly totals · peak {peak:,}"))
    out.append(label(678, 149, "Less"))
    for level in range(5):
        out.append(square(716 + level * 16, 138, 12, level))
    out.append(label(800, 149, "More"))
    for row, initial in [(1, "M"), (3, "W"), (5, "F")]:
        out.append(label(21, TOP + row * PITCH + 10, initial))

    last_label = -4
    for col, week in enumerate(weeks):
        x = LEFT + col * PITCH
        out.append('<g class="week">')
        # Highlight one column at a time without changing the values or bar heights.
        out.append(f'<path class="marker" opacity="0" style="animation-delay:{col*85}ms" '
                   f'd="M{x-1} 217h14v106h-14Z" fill="none" stroke="#8affaa" stroke-width="1.5"/>')
        if weekly[col]:
            height = max(1, round(weekly[col] * 45 / peak))
            out.append(f'<rect x="{x}" y="{205 - height}" width="12" height="{height}" '
                       f'rx="1" fill="{ACCENT}"><title>{weekly[col]:,} this week</title></rect>')
        for row, day in week:
            out.append(square(x, TOP + row * PITCH, 12, day["level"]))
            dt = date.fromisoformat(day["date"])
            if (dt == first or dt.day == 1) and col - last_label >= 3 and col < 52:
                out.append(label(x, 343, dt.strftime("%b")))
                last_label = col
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    data = json.loads((ROOT / "data" / "contributions.json").read_text())
    output = render(data["days"], data["stats"])
    (ROOT / "contrib-heatmap.svg").write_text(output, encoding="utf-8")
    print("wrote contrib-heatmap.svg")


if __name__ == "__main__":
    main()
