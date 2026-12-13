import json
import unittest
from email.message import Message
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

import service_health as health


class HealthTests(unittest.TestCase):
    def test_only_fixed_gets_and_status_labels(self):
        def opened(request, timeout):
            self.assertEqual(request.get_method(), "GET")
            self.assertIsNone(request.data)
            self.assertIn(request.full_url, health.URLS.values())
            self.assertTrue(request.full_url.endswith("/health"))
            self.assertFalse(request.has_header("Authorization"))
            self.assertEqual(timeout, 5)
            self.assertEqual(request.get_header("Cache-control"), "no-cache")
            service = {
                "https://energydune.com/api/enquiries/health": "energydune-enquiries",
                "https://energydune.com/api/analytics/health": "energydune-insights",
                "https://energydune-mcp.tonygu0826.workers.dev/health": "energydune-mcp",
            }[request.full_url]
            data = dict(status="ok", service=service, private="UNEXPECTED", tools=5,
                        configured=dict(sender=True, mailProvider=True, rateLimiter=True),
                        rate_limit=dict(configured=True))
            reply = MagicMock(status=200, headers=Message())
            reply.headers["CF-Cache-Status"] = "DYNAMIC"
            reply.__enter__.return_value = reply
            reply.geturl.return_value = request.full_url
            reply.read.return_value = json.dumps(data).encode()
            return reply

        with patch("service_health.build_opener") as opener:
            opener.return_value.open.side_effect = opened
            services = health.collect()
            self.assertEqual(opener.return_value.open.call_count, 3)
        self.assertEqual(services, {"enquiries": "ok", "mcp": "ok", "insights": "ok"})
        self.assertIn("访问统计服务正常", str(health.render(services)))
        self.assertNotIn("UNEXPECTED", str(health.render(services)))

    def test_challenge_or_cached_health_is_unverified_without_fallback(self):
        with patch("service_health.build_opener") as opener:
            call = opener.return_value.open
            response = call.return_value.__enter__.return_value
            response.status = 200
            response.geturl.return_value = health.URLS["insights"]
            for key, value in (("CF-Mitigated", "challenge"), ("CF-Cache-Status", "HIT"),
                               ("CF-Cache-Status", "STALE"), ("CF-Cache-Status", "UPDATING")):
                response.headers = Message()
                response.headers[key] = value
                self.assertEqual(health.check("insights"), "unknown")
            response.read.assert_not_called()
            call.side_effect = HTTPError("", 503, "", {"cf-mitigated": "challenge"}, None)
            self.assertEqual(health.check("insights"), "unknown")
            self.assertEqual(call.call_count, 5)
            self.assertTrue(all(c.args[0].full_url == health.URLS["insights"] for c in call.call_args_list))

    def test_insights_only_requires_public_health(self):
        self.assertEqual(health.URLS["insights"], "https://energydune.com/api/analytics/health")
        self.assertEqual(health.evaluate("insights", {"status": "ok"}), "ok")
        self.assertEqual(health.evaluate("insights", {"status": "degraded"}), "attention")
        self.assertEqual(health.evaluate("insights", {"status": "ok", "service": "other"}), "unknown")
        self.assertEqual(health.evaluate("insights", {}), "unknown")

    def test_unknown_and_unconfigured_are_not_healthy(self):
        self.assertEqual(health.evaluate("mcp", {}), "unknown")
        self.assertEqual(health.evaluate("mcp", dict(service="energydune-mcp", status="ok", tools=5)), "attention")
        self.assertEqual(health.evaluate("enquiries", dict(service="energydune-enquiries", status="unconfigured")), "attention")
        with patch("service_health.build_opener") as opener:
            for error in [TimeoutError(), HTTPError("", 302, "", {}, None), HTTPError("", 503, "", {}, None)]:
                opener.return_value.open.side_effect = error
                self.assertEqual(health.check("mcp"), "attention" if getattr(error, "code", None) == 503 else "unknown")
        self.assertIsNone(health.NoRedirect().redirect_request(None))
