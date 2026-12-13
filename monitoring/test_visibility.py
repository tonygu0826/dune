"""Synthetic fixtures only. These tests never access a search engine."""
import csv
from datetime import datetime
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bing_visibility import collect_bing
from sources import SourceError, _bing_fetch
from visibility import collect, render, write_report

NOW = datetime.fromisoformat("2026-12-12T20:10:00-05:00")
with Path(__file__).with_name("queries.csv").open(encoding="utf-8", newline="") as stream:
    QUERIES = list(csv.DictReader(stream))


class PrivateVisibilityTests(unittest.TestCase):
    def test_disconnected_does_not_infer_rank_or_citation(self):
        with patch("bing_visibility._bing_fetch") as fetch, patch("google_visibility._make_google_session") as api:
            data = collect(QUERIES, NOW, {})
            fetch.assert_not_called()
            api.assert_not_called()
        self.assertEqual(len(data["google"]["queries"]), 20)
        self.assertNotIn("citations", data["bing_ai"])
        self.assertNotIn("average_position", json.dumps(data))
        self.assertIn("引用统计未接入", render(data))

    def test_bing_top_terms_keep_market_and_date(self):
        sample = {"Date": "2026-12-10", "Query": "LUBRICANTS", "Clicks": 3,
                  "Impressions": 20, "AvgImpressionPosition": 5.4}
        rows = [{**sample, "Date": "2026-12-03", "AvgImpressionPosition": 12},
                {**sample, "Query": "private unrelated term"}, sample]
        with patch("bing_visibility._bing_fetch", return_value=rows) as fetch:
            data = collect(QUERIES, NOW, {"BING_WEBMASTER_API_KEY": "SYNTHETIC"})
        fetch.assert_called_once_with("SYNTHETIC", "GetQueryStats")
        bing = data["bing"]
        self.assertEqual(bing["country"], "ALL")
        self.assertEqual([row["date"] for row in bing["snapshots"]], ["2026-12-10", "2026-12-03"])
        self.assertEqual(bing["snapshots"][0]["queries"]["lubricants"]["average_position"], 5.4)
        self.assertNotIn("private unrelated", json.dumps(data))
        self.assertIn("平均位置 5.40", render(data))
        self.assertNotIn("SYNTHETIC", render(data))

    def test_missing_top_term_or_provider_error(self):
        row = {"Date": "2026-12-05", "Query": "lubricants", "Clicks": 3, "Impressions": 8}
        with patch("bing_visibility._bing_fetch", return_value=[row, {**row, "Date": "2026-12-12", "Query": "random"}]):
            self.assertEqual(collect_bing("k", QUERIES, NOW.date())["status"], "not_measured")
        for rows in ([row, row], [{**row, "Date": "2030-01-01"}], [None]):
            with patch("bing_visibility._bing_fetch", return_value=rows):
                self.assertEqual(collect_bing("k", QUERIES, NOW.date())["status"], "error")
        with patch("bing_visibility._bing_fetch", side_effect=RuntimeError("SECRET")):
            self.assertNotIn("SECRET", json.dumps(collect_bing("k", QUERIES, NOW.date())))
        with self.assertRaises(SourceError):
            _bing_fetch("k", "Unknown")

    def timeline(self, text):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ai.csv"
            path.write_text(text, encoding="utf-8-sig")
            return collect(QUERIES, NOW, {}, bing_ai=path)

    def test_only_recorded_dates_count(self):
        data = self.timeline("Date,Total Citations,Site\n2026-12-01,0,energydune.com\n2026-12-03,7,energydune.com\n")
        result = data["bing_ai"]
        self.assertFalse(result["complete"])
        self.assertEqual(result["observed_days"], 2)
        self.assertEqual(result["citations"], 7)
        self.assertIn("日期有缺口", render(data))
        self.assertIn("合计引用 7 次", render(data))
        zero = self.timeline("Date,Citations\n2026-12-01,0\n")
        self.assertIn("合计引用 0 次", render(zero))

    def test_wrong_site_wrong_scope_and_duplicates_do_not_become_zero(self):
        header = "Date,Citations\n"
        for csv_text in (header, "Date,Site,Citations\n2026-12-03,notenergydune.com,9\n",
                         "Date,Citations,Page\n2026-12-01,5,/\n", header + "2026-12-01,5\n" * 2,
                         header + "2026-12-30,2\n", header + "2026-12-01,-1\n", header + "not-a-date,1\n"):
            result = self.timeline(csv_text)["bing_ai"]
            self.assertEqual(result["status"], "error")
            self.assertNotIn("citations", result)

    def test_private_files_and_public_report_separation(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict("os.environ", {}, clear=True):
            directory = Path(temp) / "private"
            write_report(directory, QUERIES, NOW)
            for name in ["visibility.json", "visibility.md"]:
                self.assertEqual((directory / name).stat().st_mode & 0o777, 0o600)
            import run
            public = Path(temp) / "public"
            private_row = {"google": {"status": "ok", "query": "PRIVATE_MARKER"}}
            with patch("sources.collect_sources", return_value=private_row), patch("run.collect_site", side_effect=OSError), \
                    patch("sys.argv", ["run.py", "--output", str(public), "--private-metrics",
                                       "--private-output", str(directory)]):
                run.main()
            self.assertIn("PRIVATE_MARKER", (directory / "search-metrics.json").read_text())
            for path in public.iterdir():
                self.assertNotIn("PRIVATE_MARKER", path.read_text())
                self.assertNotIn("visibility.json", path.read_text())
