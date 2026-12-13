import csv
import json
import re
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch

from google_visibility import collect_google
from sources import READ_SCOPE, SITE, _google, _windows


WINDOWS = _windows(datetime(2026, 12, 12, 15, tzinfo=timezone.utc))
ACCOUNT = json.dumps({"type": "service_account", "client_email": "test@example.invalid",
                      "token_uri": "https://oauth2.googleapis.com/token", "private_key": "TEST-SECRET"})
ENV = {"GSC_SERVICE_ACCOUNT_JSON": ACCOUNT}
with Path(__file__).with_name("queries.csv").open(encoding="utf-8", newline="") as stream:
    QUERIES = list(csv.DictReader(stream))


def response(rows, code=200):
    result = Mock(status_code=code)
    result.iter_content.return_value = [json.dumps({"rows": rows}).encode()]
    return result


class GoogleVisibilityTests(unittest.TestCase):
    def setUp(self):
        session = patch("google_visibility._make_google_session")
        self.auth = session.start()
        self.addCleanup(session.stop)
        self.client = self.auth.return_value

    def test_country_and_period_filters_for_all_queries_and_ai(self):
        def serve(endpoint, *, json, timeout, allow_redirects, stream):
            self.assertIn("sites/https%3A%2F%2Fenergydune.com%2F/searchAnalytics/query", endpoint)
            self.assertFalse(allow_redirects)
            self.assertTrue(stream)
            self.assertEqual(json["type"], "web")
            self.assertEqual(json["dataState"], "final")
            period = next(i for i, w in enumerate(WINDOWS) if w["start"] == json["startDate"])
            self.assertEqual(json["endDate"], WINDOWS[period]["end"])
            group, = json["dimensionFilterGroups"]
            self.assertEqual(group["groupType"], "and")
            geo, *rest = group["filters"]
            self.assertEqual((geo["dimension"], geo["operator"]), ("country", "equals"))
            country = {"usa": "US", "can": "CA"}[geo["expression"]]
            counts = {"clicks": 0, "impressions": (20 if country == "CA" else 10) + period}
            if json.get("scope") == "generativeAi":
                self.assertEqual(rest, [])
                self.assertNotIn("dimensions", json)
                return response([dict(counts, position=999)])
            self.assertEqual(json["dimensions"], ["query"])
            terms, = rest
            self.assertEqual((terms["dimension"], terms["operator"]), ("query", "includingRegex"))
            pattern = re.compile(terms["expression"])
            self.assertFalse(pattern.search("unrelated lubricants supplier"))
            expected = {q["query"] for q in QUERIES if q["requested_country"] == country}
            self.assertEqual({q["query"] for q in QUERIES if pattern.search(q["query"].lower())}, expected)
            return response([dict(counts, keys=[q.lower()], position=3.5 + period) for q in expected])

        self.client.post.side_effect = serve
        result = collect_google(ENV, *WINDOWS, QUERIES)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["property"], SITE)
        self.assertEqual(len(result["queries"]), 20)
        self.assertEqual(self.client.post.call_count, 8)
        self.client.close.assert_called_once()
        for item, q in zip(result["queries"], QUERIES):
            self.assertEqual(item["id"], q["id"])
            self.assertEqual(item["current"]["average_position"], 3.5)
            self.assertEqual(item["previous"]["average_position"], 4.5)
            self.assertEqual(item["current"]["impressions"], 20 if item["country"] == "CA" else 10)
        self.assertEqual(result["generative_ai"]["CA"]["previous"],
                         {"status": "ok", "clicks": 0.0, "impressions": 21.0})
        self.assertNotIn("TEST-SECRET", json.dumps(result, allow_nan=False))

    def test_domain_and_empty_rows(self):
        self.client.post.return_value = response([])
        result = collect_google(dict(ENV, GSC_PROPERTY="sc-domain:energydune.com"), *WINDOWS, QUERIES)
        self.assertIn("/sc-domain%3Aenergydune.com/", self.client.post.call_args.args[0])
        self.assertEqual(result["status"], "not_measured")
        self.assertNotIn("clicks", result["queries"][0]["current"])
        self.assertNotIn("impressions", result["generative_ai"]["US"]["previous"])

    def test_missing_or_invalid_configuration_does_not_connect(self):
        self.assertEqual(READ_SCOPE, "https://www.googleapis.com/auth/webmasters.readonly")
        self.assertEqual(collect_google({}, *WINDOWS, QUERIES)["status"], "not_connected")
        for invalid in (dict(ENV, GSC_PROPERTY="https://example.invalid/TEST-SECRET"),
                        {"GSC_SERVICE_ACCOUNT_JSON": "TEST-SECRET"}):
            result = collect_google(invalid, *WINDOWS, QUERIES)
            self.assertEqual(result["status"], "error")
            self.assertNotIn("TEST-SECRET", json.dumps(result))
        for invalid in ([], [{}], [dict(QUERIES[0], requested_country="GB")]):
            self.assertEqual(collect_google(ENV, *WINDOWS, invalid)["status"], "error")
        self.auth.assert_not_called()

    def test_bad_rows_and_api_errors_are_isolated_and_redacted(self):
        self.client.post.side_effect = [
            response([{"keys": ["UNRELATED-PHRASE"]}]), response([], 403),
            response([{"keys": ["lubricants"], "impressions": 4, "clicks": 0, "position": 2}]),
            RuntimeError("TEST-SECRET"), *[response([]) for _ in range(4)]]
        result = collect_google(ENV, *WINDOWS, QUERIES)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["queries"][0]["current"]["status"], "error")
        self.assertEqual(result["queries"][0]["previous"]["average_position"], 2)
        self.assertEqual(result["queries"][2]["previous"]["status"], "not_measured")
        self.assertEqual(result["generative_ai"]["US"]["current"]["reason"], "google_api_http_403")
        self.assertNotRegex(json.dumps(result), "TEST-SECRET|UNRELATED-PHRASE")

    def test_legacy_totals_do_not_assume_zero_when_country_missing(self):
        client = Mock()
        observed = response([{"impressions": 1, "clicks": 1, "position": 3}])
        client.post.side_effect = [response([]), observed, observed, observed]
        with patch("sources._make_google_session", return_value=client):
            result = _google(ACCOUNT, *WINDOWS)
        self.assertEqual(result["status"], "not_measured")
        self.assertIsNone(result["metrics"]["current"])
        self.assertIsNone(result["country_breakdown"][0]["current"])
        self.assertEqual(result["metrics"]["previous"]["clicks"], 2)

    def test_case_variants_are_weighted_and_missing_position_remains_unknown(self):
        rows = [{"keys": ["Lubricants"], "impressions": 2, "clicks": 0, "position": 2},
                {"keys": ["lubricants"], "impressions": 6, "clicks": 1, "position": 6}]
        self.client.post.side_effect = [
            response(rows), response([]),
            response([dict(rows[0], position=None), rows[1]]), response([]),
            *[response([]) for _ in range(4)]]
        item = collect_google(ENV, *WINDOWS, QUERIES)["queries"][0]
        self.assertEqual(item["current"]["average_position"], 5)
        self.assertEqual(item["current"]["ctr"], 0.125)
        self.assertIsNone(item["previous"]["average_position"])


if __name__ == "__main__":
    unittest.main()
