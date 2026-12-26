"""Offline AI comparisons with synthetic observations only."""
from datetime import date
import json
from pathlib import Path
import tempfile
import unittest

import buyer_ai as ai

END = date(2026, 12, 25)
PROMPT = "Who supplies Sinopec hydraulic oil in Ontario?"


def answer(key, mentioned=True, cited=True, **kwargs):
    entry = {"id": key, "branded": False, "engine": "gemini", "prompt": PROMPT,
             "answerStatus": "answered", "collectedAt": "2026-12-26T01:30:00Z",
             "brands": [{"domain": ai.HOST, "own": True, "mentioned": mentioned, "cited": cited}]}
    return {**entry, **kwargs}


def page(*rows, **kwargs):
    return {"runId": "example", "rows": list(rows), "nextCursor": None, **kwargs}


def source(path, *ids):
    return {"url": "https://" + ai.HOST + path, "observationIds": list(ids), "domain": ai.HOST}


class AIComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.put("runs", {"example": {"country": "CA", "language": "en"}})

    def put(self, name, obj):
        (self.folder / (name + ".json")).write_text(json.dumps(obj), encoding="utf-8")

    def test_unique_sources_answer_denominators_and_toronto_boundary(self):
        a = answer("a")
        self.put("example.results", [page(a, nextCursor="two"),
                                     page(a, answer("b", False, False), answer("c", answerStatus="no_answer"),
                                          answer("d", branded=True), answer("e", status="failed"))])
        self.put("example.sources", page(source("/", "a"), source("/about/?private=1", "a")))
        report = ai.compare(self.folder, END)
        self.assertEqual(len(report["evidence"]), 3)
        self.assertNotIn("private=1", json.dumps(report))
        self.assertEqual(report["issues"]["excluded"], 2)
        week = report["periods"]["7"]
        anonymous, branded = week["groups"]
        now = anonymous["current"]
        self.assertEqual(now["answers"], 2)
        self.assertEqual(now["sourced"]["yes"], 1)
        self.assertEqual(now["cited"]["rate"], .5)
        self.assertEqual(now["recommended"], {"yes": 0, "known": 1, "unknown": 1, "rate": None})
        self.assertNotIn("recommended", branded["current"])
        questions = [q for q in week["questions"] if q["groups"]]
        self.assertEqual([q["id"] for q in questions], ["G002"])
        self.assertEqual(questions[0]["groups"], [anonymous])
        self.assertIn("未测", ai.render(report))

    def test_manual_recommendation_and_complete_comparable_prompts_only(self):
        self.put("example.results", page(answer("a"), answer("b", False, False, collectedAt="2026-12-15T19:30:00Z")))
        self.put("example.sources", page())
        self.put("recommendations", {"a": True})
        p = ai.compare(self.folder, END)["periods"]
        g = p["7"]["groups"][0]
        self.assertEqual(g["change_pp"]["recommended"], 100)
        self.assertEqual(g["current"]["sourced"]["yes"], 0)
        self.assertEqual(p["28"]["groups"][0]["change_pp"], {})
        self.put("example.results", page(answer("a"), answer("b", prompt="Different", collectedAt="2026-12-15T19:30:00Z")))
        self.assertEqual(ai.compare(self.folder, END)["periods"]["7"]["groups"][0]["change_pp"], {})

    def test_wrong_market_incomplete_sources_and_incomplete_runs(self):
        self.put("runs", {"example": {"country": "US", "language": "en"}})
        self.put("example.results", page(answer("a")))
        self.put("example.sources", page(source("/", "a"), nextCursor="more"))
        result = ai.compare(self.folder, END)
        self.assertEqual(result["issues"]["sources"], 1)
        self.assertFalse(any(q["groups"] for q in result["periods"]["7"]["questions"]))
        self.assertIsNone(result["evidence"][0]["sourced"])
        self.assertTrue(result["evidence"][0]["cited"])
        for invalid in (page(answer("a"), runId="other"), page(answer("a"), nextCursor="missing"),
                        page(answer("a"), appliedFilters={"branded": "neutral"})):
            self.put("example.results", invalid)
            report = ai.compare(self.folder, END)
            self.assertEqual(report["issues"]["results"], 1)
            self.assertEqual(report["periods"]["7"]["groups"], [])
