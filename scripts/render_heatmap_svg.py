#!/usr/bin/env python3
"""Render aligned weekly totals and a daily contribution grid from the same year."""
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTE = ["#102218", "#0e4429", "#006d32", "#26a641", "#39d353"]
INK, MUTED, ACCENT = "#e6f4ea", "#95b8a0", PALETTE[-1]
PITCH, LEFT, TOP = 10.5, 59, 128


def label(x, y, text, size=13, color=MUTED, anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{text}</text>')


def square(x, y, size, level):
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" '
            f'rx="2" fill="{PALETTE[level]}"/>')


def streaks(days):
    """Return inclusive endpoints, taking the first longest streak on ties."""
    runs = []
    start = None
    for index, day in enumerate(days):
        if day["count"] and start is None:
            start = index
        if start is not None and (not day["count"] or index == len(days)-1):
            runs.append((start, index if day["count"] else index-1))
            start = None
    longest = max(runs, key=lambda pair: pair[1]-pair[0], default=None)
    current = runs[-1] if runs and runs[-1][1] >= len(days)-2 else None
    return current, longest


def date_span(days, span):
    if span is None:
        return "No streak"
    a, b = [date.fromisoformat(days[i]["date"]) for i in span]
    if a == b:
        return f"{a:%b %d, %Y}"
    left = a.strftime("%b %d" if a.year == b.year else "%b %d, %Y")
    return f"{left} – {b:%b %d, %Y}"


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

    current, longest = streaks(days)
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 284" width="860" height="284" '
        'role="img" aria-labelledby="title desc" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">',
        '<title id="title">GitHub contribution activity</title>',
        f'<desc id="desc">{first} to {last}. {stats["total"]:,} contributions across '
        f'{stats["active_days"]} days. Current streak {stats["current_streak"]} days. '
        f'Longest streak {stats["longest_streak"]} days. Peak week {peak:,} contributions.</desc>',
        '<style>@keyframes trace{0%,7%,100%{opacity:0}2%{opacity:1}}'
        '@media (prefers-reduced-motion:no-preference){.marker{animation:trace 5s ease-out infinite}}</style>',
        '<rect x=".5" y=".5" width="859" height="283" rx="12" fill="#09140d" stroke="#193322"/>',
        label(56, 36, "Contributions", 18, INK, weight=700),
        label(218, 36, "last 365 days", 14),
        label(831, 36, f"{first:%d %b %Y} – {last:%d %b %Y}", 14, anchor="end"),
        '<path d="M28 52H832" stroke="#193322"/>',
        '<path d="M631 66V264" stroke="#193322" stroke-width="3" stroke-dasharray="4 4"/>',
    ]
    for i, level in enumerate([2, 4, 1, 3, 2, 4]):
        out.append(square(28 + i % 3 * 8, 23 + i // 3 * 8, 6, level))

    for i, (title, value, note) in enumerate([
        ("Total contributions", f'{stats["total"]:,}', f'{stats["active_days"]} active days'),
        ("Current streak", stats["current_streak"], date_span(days, current)),
        ("Longest streak", stats["longest_streak"], date_span(days, longest)),
    ]):
        y = 79 + i*69
        count = str(value) if i == 0 else f"{value} day" + ("" if value == 1 else "s")
        out.extend([label(650, y, title, 14), label(650, y+25, count, 22, ACCENT if i == 2 else INK, weight=700),
                    label(650, y+43, note, 11)])
    for row, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        out.append(label(23, TOP + row * PITCH + 9, name, 12))

    last_label = -4
    for col, week in enumerate(weeks):
        x = LEFT + col * PITCH
        out.append('<g class="week">')
        if weekly[col]:
            height = max(1, round(weekly[col] * 31 / peak))
            out.append(f'<rect x="{x}" y="{118-height}" width="8.5" height="{height}" '
                       f'rx="1" fill="#26a641"><title>{weekly[col]:,} this week</title></rect>')
        for row, day in week:
            y = TOP + row * PITCH
            out.append(square(x, y, 8.5, day["level"]))
            index = col*7 + row - offset
            if longest and longest[0] <= index <= longest[1]:
                out.append(f'<rect class="longest" x="{x}" y="{y}" width="8.5" height="8.5" '
                           'rx="2" fill="none" stroke="#adf2b9" stroke-width=".85"/>')
            dt = date.fromisoformat(day["date"])
            if (dt == first or dt.day == 1) and col - last_label >= 3 and col < 51:
                out.append(label(x, 76, dt.strftime("%b"), 12))
                last_label = col
        out.append(f'<path class="marker" opacity="0" style="animation-delay:{col*80}ms" '
                   f'd="M{x} 121h8.5v4h-8.5Z M{x} 203h8.5v4h-8.5Z" fill="#afffc3"/>')
        out.append("</g>")
    out.extend(['<rect x="59" y="221" width="10" height="10" rx="2" fill="#26a641" stroke="#adf2b9"/>',
                label(77, 231, "Longest streak", 13), label(461, 231, "Less", 12),
                label(581, 231, "More", 12),
                label(59, 260, f"Weekly totals · Peak week: {peak:,} contributions", 13, INK)])
    for level in range(5):
        out.append(square(500+level*15, 221, 10, level))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    data = json.loads((ROOT / "data" / "contributions.json").read_text())
    output = render(data["days"], data["stats"])
    (ROOT / "contrib-heatmap.svg").write_text(output, encoding="utf-8")
    print("wrote contrib-heatmap.svg")


if __name__ == "__main__":
    main()
