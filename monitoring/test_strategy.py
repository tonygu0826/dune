import csv
from datetime import date, timedelta
import unittest
from unittest.mock import patch

import strategy_check as plan
from audit import _page


class StrategyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lock, cls.banks = plan.load()
        cls.day = date(2026, 12, 13)

    def test_scope_and_original_control(self):
        self.assertEqual(self.lock["plan"], "DUNE-P1-2026-12-13-v1")
        self.assertEqual(len(self.banks["seo"]), 300)
        self.assertEqual(len(self.banks["geo"]), 100)
        with (plan.ROOT / "queries.csv").open(encoding="utf-8") as stream:
            controls = list(csv.DictReader(stream))
        self.assertEqual(len(controls), 20)
        by_term = {row["text"]: row for row in self.banks["seo"]}
        for c in controls:
            s = by_term[c["query"]]
            self.assertEqual(s["language"], c["language"])
            self.assertEqual(s["path"], c["candidate_target_path"])
        for kind, rows in self.banks.items():
            self.assertEqual(len({r["path"] for r in rows}), 60)
            self.assertEqual(len({r["path"] for r in rows if "/products/sinopec/" in r["path"]
                                  and not r["path"].endswith("sinopec/")}), 34)
            for change in [{"language": "xx"}, {"path": "//example.org/"}, {"evidence": "oil|"},
                           {"text": rows[1]["text"].upper()}, {"market": "UK"}, {"id": rows[1]["id"]}]:
                bad = [dict(rows[0], **change)] + rows[1:]
                with self.assertRaises(ValueError):
                    plan.validate(kind, bad, self.lock["paths"])

    def test_reverse_mapping_matches_both_banks(self):
        with (plan.FOLDER / "pages.csv").open(encoding="utf-8") as stream:
            pages = list(csv.DictReader(stream))
        self.assertEqual([p["url"] for p in pages], [plan.ORIGIN + p for p in self.lock["paths"]])
        for page in pages:
            path = page["url"][len(plan.ORIGIN):]
            self.assertEqual(page["scope"], "policy" if path in plan.LEGAL else "business")
            for kind, rows in self.banks.items():
                ids = [row["id"] for row in rows if row["path"] == path]
                self.assertEqual(ids, page[kind + "_ids"].split())
                self.assertEqual(len(ids), int(page[kind + "_count"]))

    def test_index_inspection_schedule(self):
        all_extras = []
        for i in range(10):
            batch = plan.inspection_batch(self.lock["paths"], self.day + timedelta(days=i))
            self.assertEqual(batch[:4], [plan.ORIGIN + p for p in plan.FOCUS])
            self.assertEqual(len(set(batch)), 10)
            all_extras.extend(batch[4:])
        self.assertEqual(len(set(all_extras)), 60)
        self.assertEqual(plan.inspection_batch(self.lock["paths"], self.day),
                         plan.inspection_batch(self.lock["paths"], self.day + timedelta(days=10)))

    def test_visible_evidence_requires_full_tokens(self):
        html = """<html><head><title>Canada</title></head><body>industrial<main>
        <nav>USA</nav><h1>Huile</h1>huile L-HV 46 <p hidden>Toronto</p><script>warehouse</script>
        <p>Québec</p><footer>California</footer></main></body></html>"""
        p = _page({"url": plan.ORIGIN + "/", "headers": {"content-type": "text/html"},
                   "status": 200, "body": html})
        normalized = " " + plan._normalize(p["_main"]) + " "
        self.assertEqual(plan.missing_terms("oil~huile|L HV 46|quebec", normalized), [])
        self.assertEqual(plan.missing_terms("Canada|USA|industrial|Toronto|warehouse|California|4|HV 460", normalized),
                         ["Canada", "USA", "industrial", "Toronto", "warehouse", "California", "4", "HV 460"])

    def test_failed_crawl_and_plan_change_do_not_invent_gaps(self):
        absent = plan.assess({}, {}, self.day)
        self.assertIsNone(absent["missing_pages"])
        for kind, bank in absent["banks"].items():
            self.assertEqual(bank["content_unknown"], bank["total"])
            self.assertEqual(bank["content_gap"], 0)
            self.assertIsNone(bank["changes"])
        self.assertIn("扩展检查未完成", " ".join(plan.render({"status": "unavailable"})))

    def test_content_signal_changes_and_technical_failure(self):
        target = "/lubricants/"
        def mock(site, queries):
            return {"keyword_tests": [{"on_site_status": "passed" if q["candidate_target_path"] == target else "unknown",
                                       "checks": []} for q in queries]}
        with patch.object(plan, "evaluate", mock):
            a = plan.assess({}, {plan.ORIGIN + target: "industrial lubricants"}, self.day)
            b = plan.assess({}, {plan.ORIGIN + target: "lubricants"}, self.day, a)
            self.assertIn("S111", b["banks"]["seo"]["changes"]["lost"])
            a["plan"] = "superseded"
            c = plan.assess({}, {}, self.day, a)
            self.assertIsNone(c["banks"]["seo"]["changes"])
        incomplete = plan.assess({"summary": {"sitemap_valid": True}, "pages": []}, {}, self.day)
        self.assertEqual(incomplete["status"], "attention")
        self.assertEqual(incomplete["banks"]["geo"]["failed"], 100)
        self.assertEqual(incomplete["banks"]["seo"]["content_unknown"], 300)
