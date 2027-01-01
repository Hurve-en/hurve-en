import json
from hashlib import sha256
import re
import unittest
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

from scripts.fetch_contributions import compute_stats, last_year, parse_calendar
from scripts.fetch_repositories import summarize
from scripts.render_heatmap_svg import render, streaks, date_span

ROOT = Path(__file__).resolve().parents[1]


def calendar(counts):
    return [{"date": (date(2026, 1, 1) + timedelta(days=i)).isoformat(),
             "count": n, "level": int(bool(n))} for i, n in enumerate(counts)]


class ProfileTests(unittest.TestCase):
    def test_window_and_streaks(self):
        days = last_year(calendar([4] * 369 + [0]))
        self.assertEqual(len(days), 365)
        stats = compute_stats(days)
        self.assertEqual(stats["active_days"], 364)
        self.assertEqual(stats["total"], 1456)
        self.assertEqual(stats["current_streak"], 364)
        self.assertEqual(stats["longest_streak"], 364)
        self.assertEqual(compute_stats(calendar([1, 0, 0]))["current_streak"], 0)

    def test_bad_data_rejected(self):
        with self.assertRaises(ValueError):
            last_year(calendar([0] * 364))
        days = calendar([1] * 365)
        days[19] = days[20]
        with self.assertRaises(ValueError):
            last_year(days)
        with self.assertRaises(ValueError):
            parse_calendar('<td data-date="2026-01-01"></td>')

    def test_graph_all_weekday_offsets(self):
        for i in range(7):
            days = last_year(calendar([0] * (365 + i)))
            svg = ElementTree.fromstring(render(days, compute_stats(days)))
            weeks = svg.findall('.//{*}g[@class="week"]')
            self.assertEqual(len(weeks), 53)
            self.assertEqual(sum(len(w.findall("{*}rect")) for w in weeks), 365)

    def test_streak_dates_and_outlines(self):
        self.assertEqual(streaks(calendar([0, 0])), (None, None))
        self.assertEqual(streaks(calendar([1, 1, 0, 1, 1, 0])), ((3, 4), (0, 1)))
        self.assertEqual(streaks(calendar([1, 1, 0, 0])), (None, (0, 1)))
        days = calendar([0]*360 + [1, 1, 1, 0, 1])
        stats = compute_stats(days)
        svg = ElementTree.fromstring(render(days, stats))
        self.assertEqual(len(svg.findall('.//{*}rect[@class="longest"]')), stats["longest_streak"])
        self.assertEqual(date_span(days, streaks(days)[0]), "Dec 31, 2026")

    def test_contact_buttons(self):
        readme = (ROOT / "README.md").read_text()
        row = next(line for line in readme.splitlines() if "links/portfolio.svg" in line)
        self.assertIn("links/linkedin.svg", row)
        self.assertEqual(row.count('width="49%"'), 2)
        self.assertNotIn("<br", row)
        for link in json.loads((ROOT / "links.json").read_text())["links"]:
            file = "links/" + link["slug"] + ".svg"
            self.assertIn(f'<a href="{link["url"]}"><img src="./{file}?v=', readme)
            svg = ElementTree.parse(ROOT / file).getroot()
            self.assertEqual(svg.findtext("{*}title"), link["label"])
            self.assertEqual(svg.get("width"), "360")
            self.assertIsNotNone(svg.find(".//{*}animateTransform"))

    def test_language_aggregation(self):
        repo = {"stargazerCount": 2, "languages": {"pageInfo": {"hasNextPage": False},
                "edges": [{"size": 17, "node": {"name": "Python"}}]}}
        self.assertEqual(summarize([repo, repo]),
                         {"repositories": 2, "stars": 4, "bytes": {"Python": 34}})
        with self.assertRaises(ValueError):
            summarize([])

    def test_asset_versions(self):
        assets = re.findall(r'src="\./([^?]+)\?v=([0-9a-f]+)"', (ROOT / "README.md").read_text())
        self.assertEqual(len(assets), 10)
        for path, version in assets:
            self.assertEqual(version, sha256((ROOT / path).read_bytes()).hexdigest()[:12])

    def test_generated_assets(self):
        data = json.loads((ROOT / "data/contributions.json").read_text())
        self.assertEqual(data["stats"], compute_stats(last_year(data["days"])))
        readme = (ROOT / "README.md").read_text()
        files = re.findall(r'<img src="\./([^?]+)\?v=[0-9a-f]{12}" width="860" alt="[^"]+"', readme)
        self.assertEqual(len(files), 8)
        self.assertIn("projects/title.svg", files)
        self.assertEqual(files[-3:], ["projects/aha.svg", "projects/bytebound.svg",
                                     "projects/cebucleanai.svg"])
        for file in files:
            svg = ElementTree.parse(ROOT / file).getroot()
            self.assertEqual(svg.get("width"), "860")
            self.assertTrue(svg.findtext("{*}title"))
            css = svg.findtext("{*}style")
            self.assertRegex(css, r"prefers-reduced-motion:\s*no-preference")
            self.assertIn("infinite", css)
            self.assertNotIn("animation:", css.split("@media")[0])
