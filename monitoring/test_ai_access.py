import json
import unittest
from monitoring import ai_access, audit

SITE = "https://energydune.com"
RULES = "".join(f"User-agent: {agent}\n" for agent in ai_access.TRAINING) + """Disallow: /api/
Disallow: /documents/sinopec/
Disallow: /assets/sinopec/
Allow: /

User-agent: *
Disallow: /api/
Allow: /
"""


class AIAccessTests(unittest.TestCase):
    def setUp(self):
        terms = {"en": SITE + "/terms.html#ai-use", "fr": SITE + "/terms-fr.html#ai-use"}
        shared = {"schema_version": 1, "languages": ["en", "fr"], "terms": terms,
                  "ai_use": {"en": "Permitted", "fr": "Autorisé"}}
        rows = [{"slug": str(i), "compare_with": str((i+1) % 17), "name": "Oil", "grade": "32",
                 "en": {"url": f"{SITE}/products/sinopec/{i}/", "description": "Oil"},
                 "fr": {"url": f"{SITE}/fr/products/sinopec/{i}/", "description": "Huile"}} for i in range(17)]
        self.urls = {row[lang]["url"] for row in rows for lang in ("en", "fr")}
        item = {lang: {"url": rows[0][lang]["url"], "question": "?", "answer": "a", "description": "d"}
                for lang in ("en", "fr")}
        self.resources = {"robots": {"body": RULES}}
        for key, data in (("products", dict(shared, products=rows)), ("faq", dict(shared, questions=[item])),
                          ("company", dict(shared, company=dict(item, name="DUNE", legal_name="DUNE")))):
            self.resources[key] = {"status": 200, "headers": {"content-type": "application/json"}, "body": json.dumps(data)}
        for key, links in (("llms", [SITE + path for path in ai_access.FEEDS.values()]),
                           ("llms_full", [*self.urls, *terms.values()])):
            self.resources[key] = {"status": 200, "headers": {"content-type": "text/plain; charset=utf-8"},
                                   "body": "DUNE " + " ".join(links)}

    def inspect(self, rules=RULES):
        self.resources["robots"] = {"status": 200 if rules else 503, "body": rules or ""}
        return ai_access.inspect(SITE, self.resources, self.urls, audit._RobotsPolicy(rules) if rules else None,
                                 audit.CRAWLERS, audit._issue)

    def test_bilingual_feeds_and_exclusions(self):
        result, issues = self.inspect()
        self.assertEqual(issues, [])
        self.assertEqual(len(set(audit.CRAWLERS)), 16)
        self.assertTrue(result["api_excluded"] and result["training_assets_excluded"])
        self.assertEqual(len(result["feeds"]), 5)
        self.assertTrue(all(item["valid"] and item["blocked"] == [] for item in result["feeds"].values()))
        self.assertIn("/products.json", "\n".join(ai_access.render(result, {})))

    def test_unknown_permissions_and_failed_feed(self):
        self.resources["products"]["status"] = 503
        self.resources["company"]["body"] = "PRIVATE invalid"
        self.resources["faq"]["body"] = self.resources["faq"]["body"].replace(SITE, "https://example.org")
        self.resources["llms_full"]["body"] = "DUNE"
        result, issues = self.inspect(None)
        self.assertEqual(len(issues), 4)
        self.assertIsNone(result["feeds"]["products.json"]["valid"])
        self.assertFalse(result["feeds"]["faq.json"]["valid"])
        self.assertIsNone(result["feeds"]["faq.json"]["blocked"])
        self.assertIsNone(result["api_excluded"])
        self.assertNotIn("PRIVATE", str((issues, result)))

    def test_usage_signals_are_not_path_rules(self):
        result, issues = self.inspect(RULES + "Content-Signal: search=yes, ai-train=no # ai-input=no")
        self.assertEqual(result["restrictive_signals"], ["ai-train"])
        self.assertEqual([i["code"] for i in issues], ["ai-signal"])
        self.assertEqual(result["feeds"]["company.json"]["blocked"], [])

    def test_detect_specific_regressions(self):
        result, issues = self.inspect(RULES + "\nUser-agent: GPTBot\nDisallow: /products.json\nAllow: /api/\n")
        self.assertFalse(result["api_excluded"])
        self.assertEqual(result["feeds"]["products.json"]["blocked"], ["GPTBot"])
        self.assertIn("robots-block-gptbot", {i["code"] for i in issues})
        self.assertFalse(self.inspect("User-agent: *\nAllow: /")[0]["training_assets_excluded"])
