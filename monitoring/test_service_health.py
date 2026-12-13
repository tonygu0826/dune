import json
import unittest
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
            service = request.full_url.split("//")[1].split(".")[0]
            data = dict(status="ok", service=service, private="UNEXPECTED", tools=5,
                        configured=dict(sender=True, mailProvider=True, rateLimiter=True),
                        rate_limit=dict(configured=True))
            reply = MagicMock(status=200)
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

    def test_insights_only_requires_public_health(self):
        self.assertEqual(health.URLS["insights"], "https://energydune-insights.tonygu0826.workers.dev/health")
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
