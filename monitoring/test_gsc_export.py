import csv
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZIP_DEFLATED, ZipFile

from gsc_export import read_export
from sources import SourceError

TODAY = date(2026, 12, 12)
with Path(__file__).with_name("queries.csv").open(encoding="utf-8", newline="") as stream:
    TERMS = list(csv.DictReader(stream))
FILTERS = "\ufeffFilter,Value\nSearch type,Web\nDate,12/9/26 - 12/10/26\n"
CHART = "Date,Clicks,Impressions,CTR,Position\n2026-12-10,4,2000,0.2%,2.3\n2026-12-09,1,100,1%,4\n"
ROWS = ('Top queries,Clicks,Impressions,CTR,Position\nLUBRICANTS,3,"1,234",0.24%,2.5\n'
        'lubricants canada,0,200,0%,3\nprivate customer query,1,12,8%,6\n')


class ExportTests(unittest.TestCase):
    def parse(self, filters=FILTERS, chart=CHART, rows=ROWS, extra=None):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "private-site.zip"
            with ZipFile(path, "w", ZIP_DEFLATED) as archive:
                archive.writestr("Filters.csv", filters)
                archive.writestr("Chart.csv", chart)
                archive.writestr("Queries.csv", rows)
                for name, text in (extra or {}).items():
                    archive.writestr(name, text)
            result = read_export(path, TERMS, TODAY)
            self.assertEqual(list(Path(directory).iterdir()), [path])
            return result

    def test_country_scope_and_exact_terms(self):
        us = self.parse(FILTERS + "Country,United States\n")
        self.assertEqual((us["start"], us["end"], us["country"]), ("2026-12-09", "2026-12-10", "US"))
        self.assertEqual(us["queries"], [{"query": "lubricants", "clicks": 3,
                                          "impressions": 1234, "average_position": 2.5}])
        ca = self.parse(FILTERS + "Country,Canada\n")
        self.assertEqual(ca["country"], "CA")
        self.assertEqual(ca["queries"][1]["query"], "lubricants Canada")
        self.assertNotIn("private customer", json.dumps(ca))

    def test_global_remains_global_and_missing_queries_stay_missing(self):
        result = self.parse("Filter,Value\nSearch type,Web\nDate,Last 7 days\n",
                            extra={"Pages.csv": "Top pages,Clicks\nhttps://energydune.com/,3\n"})
        self.assertEqual(result["country"], "ALL")
        self.assertFalse(result["site_verified"])
        self.assertEqual(len(result["queries"]), 2)
        self.assertEqual(self.parse(rows=ROWS.splitlines()[0] + "\nunrelated,1,2,50%,1\n")["queries"], [])

    def test_reject_ai_non_web_extra_filters_wrong_dates_and_duplicates(self):
        for bad in (FILTERS.replace("Web", "Video"), FILTERS + "Scope,Generative AI\n",
                    FILTERS + "Country,France\n", FILTERS + "Query,lubricants\n",
                    FILTERS + "Search type,Web\n", FILTERS.replace("12/9/26", "12/1/26"),
                    "Filter,Value\nSearch type,Web\nDate,Last 1 day\n"):
            with self.subTest(bad=bad), self.assertRaises(SourceError):
                self.parse(bad)
        for bad in (CHART + "2026-12-09,1,100,1%,4\n", CHART.replace("12-10", "12-15")):
            with self.assertRaises(SourceError):
                self.parse(chart=bad)
        for bad in (ROWS + "lubricants,3,4,75%,3\n", ROWS.replace("2.5", "NaN")):
            with self.assertRaises(SourceError):
                self.parse(rows=bad)

    def test_archive_checks_and_redaction(self):
        for extra in ({"Pages.csv": "Top pages\nhttps://notenergydune.com/\n"},
                      {"queries.csv": ROWS}, {"../Queries.csv": ROWS},
                      {"large.csv": "x" * (4 * 1024 * 1024 + 1)}):
            with self.assertRaises(SourceError):
                self.parse(extra=extra)
        with self.assertRaises(SourceError) as caught:
            read_export(Path("private-file-does-not-exist.zip"), TERMS, TODAY)
        self.assertNotIn("private-file", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
