"""Synthetic, offline tests. No live data or credentials required."""
from contextlib import redirect_stderr
from datetime import date, timedelta
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import buyer_metrics as bm

END = date(2026, 12, 21)
TODAY = END + timedelta(days=3)


def page(name, *rows):
    days = 28 if "28" in name else 7
    stop = END - timedelta(days=days if name.endswith("prev") else 0)
    return {"ok": True, "siteUrl": bm.PROPERTY, "dimensions": bm.DIMENSIONS[name[0]],
            "scope": "generativeAi" if name.startswith("a") else "overall",
            "startDate": (stop - timedelta(days=days - 1)).isoformat(), "endDate": stop.isoformat(),
            "rows": list(rows), "rowCount": len(rows), "hasMore": False}


def row(*keys, imp=4, clicks=1, pos=8):
    return {"keys": list(keys), "impressions": imp, "clicks": clicks, "position": pos}


class BuyerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def put(self, name, data):
        (self.folder / (name + ".json")).write_text(json.dumps(data), encoding="utf-8")

    def test_planned_markets_only_weighted_positions_and_change_signs(self):
        self.put("q7", [dict(page("q7", row("usa", "Lubricants", pos=2)), hasMore=True, nextStartRow=1),
                        dict(page("q7", row("usa", "lubricants", imp=12, pos=6),
                                  row("can", "lubricants", imp=100), row("usa", "DUNE ENERGY"),
                                  row("can", "Sinopec AW 46 hydraulic oil"), row("usa", "private query")),
                             startRow=1)])
        self.put("q7prev", page("q7prev", row("usa", "lubricants", imp=10, pos=7)))
        self.put("c7", page("c7", row("usa", imp=50)))
        self.put("a7", page("a7", row("can", pos=None, clicks=0)))
        report = bm.compare(self.folder, TODAY)
        week = report["periods"]["7"]
        self.assertEqual(week["web"]["US"]["current"]["impressions"], 50)
        self.assertEqual(week["google_ai"]["CA"]["current"]["clicks"], 0)
        self.assertIsNone(week["google_ai"]["CA"]["current"]["average_position"])
        self.assertEqual(len(week["queries"]), 21)
        self.assertEqual(sum(r["tail"] == "short" for r in week["queries"]), 6)
        main = next(r for r in week["queries"] if r["id"] == "S111")
        self.assertEqual(main["current"]["average_position"], 5)
        self.assertEqual(main["change"]["impressions"], 6)
        self.assertEqual(main["change"]["clicks"], 1)
        self.assertEqual(main["change"]["position_gain"], 2)
        self.assertAlmostEqual(main["change"]["ctr_pp"], 2.5)
        self.assertEqual(week["groups"]["US"]["short"]["change"], main["change"])
        self.assertEqual(week["groups"]["US"]["DUNE"]["observed"], [1, 0])
        self.assertEqual(week["groups"]["CA"]["long"]["observed"], [1, 0])
        self.assertEqual(week["groups"]["CA"]["SINOPEC"]["observed"], [1, 0])
        self.assertIsNone(week["groups"]["CA"]["generic"]["current"])
        self.assertNotIn("private query", json.dumps(report) + bm.render(report))

    def test_28_days_mismatched_sets_never_create_zeroes_or_deltas(self):
        self.put("q28", page("q28", row("usa", "hydraulic oil")))
        self.put("q28prev", page("q28prev", row("usa", "lubricants")))
        before = page("c28prev", row("usa"))
        self.put("c28prev", before)
        report = bm.compare(self.folder, TODAY)
        month = report["periods"]["28"]
        self.assertEqual(month["previous"]["end"], before["endDate"])
        self.assertIsNone(month["web"]["US"]["current"])
        self.assertIsNone(month["web"]["US"]["change"])
        self.assertIsNone(month["groups"]["US"]["short"]["change"])
        self.assertEqual(report["periods"]["7"]["groups"]["CA"]["short"]["observed"], [None, None])
        self.assertIn("—", bm.render(report))

    def test_malformed_input_isolated_and_redacted(self):
        self.put("c7", page("c7", row("can")))
        self.put("q28", page("q28", row("usa", "lubricants")))
        sample = row("usa", "lubricants")
        for override in ({"scope": "generativeAi"}, {"dimensions": ["country"]},
                         {"type": "image"}, {"dataState": "all"}, {"minPosition": 2},
                         {"siteUrl": "private_url"}, {"filters": [1]}, {"startRow": 1},
                         {"hasMore": True}, {"startDate": END.isoformat()},
                         {"rows": [sample, sample], "rowCount": 2}, {"rowCount": 99},
                         {"rows": [row("usa", "lubricants", pos=0)]}):
            self.put("q7", dict(page("q7", sample), **override))
            report = bm.compare(self.folder, TODAY, END)
            self.assertIn("q7", report["issues"])
            self.assertNotIn("q28", report["issues"])
            self.assertNotIn("private_url", json.dumps(report))
            self.assertEqual(report["periods"]["7"]["web"]["CA"]["current"]["clicks"], 1)

    def test_public_workflow_cannot_write_private_report(self):
        with patch.dict("os.environ", {"GITHUB_ACTIONS": "true"}), redirect_stderr(io.StringIO()), \
                patch("sys.argv", ["buyer_metrics.py", "--input", str(self.folder),
                                   "--output", str(self.folder)]), self.assertRaises(SystemExit):
            bm.main()
        self.assertFalse(list(self.folder.iterdir()))
