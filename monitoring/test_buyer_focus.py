from datetime import date
import unittest

import buyer_focus as focus
import strategy_check


class BuyerFocusTests(unittest.TestCase):
    def test_scope_is_a_view_and_unknown_is_not_a_gap(self):
        report = strategy_check.assess({}, {}, date(2026, 12, 26))
        self.assertEqual(len(set(focus.SHORT_IDS + focus.LONG_IDS)), 21)
        paths = set()
        for key, bank, count in (("short", "seo", 6), ("long", "seo", 15), ("questions", "geo", 6)):
            row = report["buyer_focus"][key]
            self.assertEqual(len(set(row["ids"])), count)
            self.assertEqual(len(row["unknown"]), count)
            self.assertFalse(row["gaps"] or row["matched"] or row["passed"])
            paths.update(report["banks"][bank]["items"][k]["path"] for k in row["ids"])
        self.assertEqual(len(paths), 8)
        self.assertEqual({"/fr" + p for p in paths if "/sinopec/" in p and not p.startswith("/fr/")},
                         {p for p in paths if p.startswith("/fr/products/sinopec/")})
        self.assertIn("长尾采购词", " ".join(focus.render(report)))

    def test_technical_and_body_checks_are_independent(self):
        report = strategy_check.assess({}, {}, date(2026, 12, 26))
        banks = report["banks"]
        banks["seo"]["items"]["S111"].update(technical="passed", signal="gap")
        banks["geo"]["items"]["G035"].update(technical="passed", signal="matched")
        result = focus.summarize(banks)
        self.assertEqual(result["short"]["gaps"], ["S111"])
        self.assertEqual(result["short"]["passed"], 1)
        self.assertEqual(result["questions"]["matched"], 1)
        self.assertEqual(len(result["short"]["unknown"]), 5)
