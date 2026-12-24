import base64
import hashlib
import json
import unittest
from email.message import Message
from unittest.mock import MagicMock, patch

import audit
import security_baseline as security

ORIGIN = "https://energydune.com"
ENDPOINT = "https://energydune.com/api/enquiries"
EVENTS = "https://energydune.com/api/analytics"
POLICY = ("default-src 'none'; base-uri 'none'; object-src 'none'; script-src 'self'; "
          "style-src 'self'; img-src 'self'; worker-src 'none'; form-action 'self'; connect-src ")
HEADERS = {"strict-transport-security": "max-age=300; includeSubDomains",
           "content-security-policy": "frame-ancestors 'none'", "x-content-type-options": "nosniff",
           "permissions-policy": "camera=(), microphone=()"}


def html(mail=False, legal=False, privacy=False, guide=False):
    target = "'none'" if legal else (ENDPOINT + " " if mail else "") + EVENTS
    endpoint = f'<meta name="dune-enquiry-endpoint" content="{ENDPOINT}">' if mail else ''
    names = [] if legal else ["app.js"]
    if guide:
        names = ["quote-state.js", "equipment.js"]
    if not legal or privacy:
        names.append("tracking.js")
    script = ''.join(f'<script src="/{name}?v=1234567890ab" integrity="sha384-{"a" * 64}"></script>'
                     for name in names)
    return (f'<html><head><meta http-equiv="Content-Security-Policy" content="{POLICY}{target}">'
            f'<meta name="referrer" content="no-referrer">{endpoint}{script}'
            '<script type="application/ld+json">{"@type":"WebPage"}</script></head></html>')


def page(path, body, headers=None, status=200):
    return audit._page({"url": ORIGIN + path, "status": status, "body": body,
                        "headers": {"content-type": "text/html"},
                        "security_headers": security.response_checks(headers or {})})


def site(*pages):
    return {"pages": list(pages), "summary": {"sitemap_valid": True}}


class SecurityTests(unittest.TestCase):
    def test_approved_scripts_deduplicate_and_compare_raw_bytes(self):
        payload = b"test script\r\n"
        version = hashlib.sha256(payload).hexdigest()[:12]
        digest = base64.b64encode(hashlib.sha384(payload).digest()).decode("ascii")
        js = "".join(f'<script src="/{name}?v={version}" integrity="sha384-{digest}"></script>'
                     for name in ("catalogue.js", "quote-state.js"))
        paths = ("/", "/mail/", "/fr/mail/", "/guides/lubricant-selection/", "/fr/guides/lubricant-selection/")
        xml = "<urlset>" + "".join(f"<url><loc>{ORIGIN}{p}</loc></url>" for p in paths) + "</urlset>"

        def fetch(url, origin):
            guide = url in security.GUIDES
            body = html(url.endswith("/mail/"), guide=guide).replace('1234567890ab', version).replace('a' * 64, digest)
            if not guide:
                body = body.replace("</head>", js + "</head>")
            return {"url": url, "status": 200, "headers": {"content-type": "text/html"},
                    "body": xml if url.endswith(".xml") else body}

        def script(request, timeout):
            self.assertEqual(timeout, 5)
            self.assertEqual(request.get_method(), "GET")
            response = MagicMock(status=200)
            response.geturl.return_value = request.full_url
            response.__enter__.return_value = response
            response.read.return_value = payload
            return response

        with patch("audit._fetch", side_effect=fetch), patch("audit.build_opener") as opener:
            get = opener.return_value.open
            get.side_effect = script
            current = audit.collect_site()
            self.assertEqual(sorted(call.args[0].full_url for call in get.call_args_list),
                             sorted(f"{ORIGIN}/{name}?v={version}" for name in security.ASSETS))
            self.assertNotIn(digest, json.dumps(current))
            self.assertEqual(current["asset_checks"], dict.fromkeys(security.ASSETS, True))
            previous = security.summarize(current, None)
            self.assertEqual(previous["status"], "ok")
            self.assertEqual(previous["assets"]["ok"], 5)
            self.assertIn("匹配 5/5", "\n".join(security.render(previous)))
            self.assertFalse(audit._check_script("equipment.js", {(version, "sha384-" + "a" * 64)}))
            self.assertFalse(audit._check_script("equipment.js", {("0" * 12, "sha384-" + digest)}))
            self.assertFalse(audit._check_script("app.js", {(version, "sha384-" + "1" * 64)}))
            self.assertFalse(audit._check_script("app.js", {("0" * 12, "sha384-" + digest)}))
            changed = dict(current, asset_checks={"app.js": False})
            result = security.summarize(changed, current)
            self.assertEqual(result["status"], "attention")
            self.assertEqual(result["assets"]["regressions"], ["app.js"])
            self.assertIn("app.js 不符", "\n".join(security.render(result)))
            get.side_effect = TimeoutError("private")
            unavailable = security.summarize(audit.collect_site(), current)
            self.assertEqual(unavailable["status"], "incomplete")
            self.assertEqual(unavailable["assets"]["status"], "unknown")
            self.assertEqual(unavailable["assets"]["regressions"], [])
            self.assertNotIn("private", json.dumps(unavailable))

    def test_equipment_script_is_required_in_order_on_both_guides_only(self):
        guide = html(guide=True)
        for path in ("/guides/lubricant-selection/", "/fr/guides/lubricant-selection/"):
            with self.subTest(path=path):
                good = page(path, guide)
                self.assertTrue(good["security"]["integrity"])
                self.assertTrue(good["security"]["csp"])
                old = html().replace("app.js", "quote-state.js")
                self.assertFalse(page(path, old)["security"]["integrity"])
                swapped = guide.replace("quote-state.js", "tmp.js").replace(
                    "equipment.js", "quote-state.js").replace("tmp.js", "equipment.js")
                self.assertFalse(page(path, swapped)["security"]["integrity"])
                bad = guide.replace("equipment.js?v=1234567890ab", "equipment.js?v=wrong")
                change = security.summarize(site(page(path, bad)), site(good))
                self.assertEqual(change["regressions"], {"integrity": 1})
        for other in ("/", "/fr/products/sinopec/", "/mail/", "/privacy.html", "/terms.html"):
            self.assertFalse(page(other, guide)["security"]["integrity"])

    def test_equipment_conflicting_pins_fail_without_network_and_raise_regression(self):
        pins = {("a" * 12, "sha384-" + "a" * 64), ("a" * 12, "sha384-" + "b" * 64)}
        with patch("audit.build_opener") as opener:
            check = audit._check_script("equipment.js", pins)
            self.assertFalse(check)
            opener.assert_not_called()
        previous = {"asset_checks": dict.fromkeys(security.ASSETS, True)}
        changed = {"asset_checks": {**previous["asset_checks"], "equipment.js": check}}
        result = security.summarize(changed, previous)
        self.assertEqual(result["status"], "attention")
        self.assertEqual(result["assets"]["regressions"], ["equipment.js"])

    def test_script_requests_are_bounded_and_confined(self):
        pins = {("1" * 12, "sha384-" + "a" * 64)}
        with patch("audit.build_opener") as opener:
            self.assertIsNone(audit._check_script("other.js", pins))
            self.assertFalse(audit._check_script("app.js", {("1&other", "x")}))
            self.assertFalse(audit._check_script("app.js", pins | {("1" * 12, "x")}))
            self.assertIsNone(audit._check_script("app.js", set()))
            opener.assert_not_called()
            self.assertIsNone(audit._NoRedirect().redirect_request(None, None, 301, "", {}, ORIGIN + "/"))
            response = opener.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.geturl.return_value = ORIGIN + "/unexpected"
            self.assertIsNone(audit._check_script("app.js", pins))
            response.read.assert_not_called()
            response.geturl.return_value = ORIGIN + "/app.js?v=" + "1" * 12
            response.read.return_value = b"x" * (256 * 1024 + 1)
            self.assertIsNone(audit._check_script("app.js", pins))
            response.read.assert_called_once_with(256 * 1024 + 1)
        for src in ("//example.org/a.js", "/unexpected.js?v=1234567890ab", "/app.js?v=1234567890ab&more"):
            observed = page("/", html().replace("/app.js?v=1234567890ab", src))
            self.assertFalse(observed["security"]["integrity"])
            self.assertEqual([pin[0] for pin in observed["_pins"]], ["tracking.js"])

    def test_existing_get_keeps_only_derived_header_results(self):
        response = MagicMock(status=200, headers=Message())
        response.__enter__.return_value = response
        for key, value in HEADERS.items():
            response.headers[key.title()] = value
        response.headers["Set-Cookie"] = "PRIVATE"
        response.headers["Content-Type"] = "text/html"
        response.read.return_value = html().encode()
        with patch("audit.build_opener") as opener:
            opener.return_value.open.return_value = response
            result = audit._fetch(ORIGIN + "/", ORIGIN)
            opener.return_value.open.assert_called_once()
        self.assertEqual(result["security_headers"], dict.fromkeys(security.HEADERS, True))
        self.assertNotIn("PRIVATE", str(result))
        self.assertNotIn("frame-ancestors", str(result))

    def test_64_pages_and_separate_platform_pending(self):
        pages = [page(path, html(True)) for path in ("/mail/", "/fr/mail/")]
        pages += [page(f"/p/{i}/", html()) for i in range(58)]
        pages += [page(url[len(ORIGIN):], html(legal=True, privacy=url in security.PRIVACY))
                  for url in security.LEGAL]
        result = security.summarize(site(*pages), None)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["platform_status"], "pending")
        self.assertEqual(result["regressions"], {})
        text = "\n".join(security.render(result))
        for part in ("页面 CSP 64/64", "脚本完整性标记 62/62", "询盘目标 2/2", "HSTS 0/64", "平台响应头（待办）"):
            self.assertIn(part, text)

    def test_only_published_apex_targets_are_accepted(self):
        for path in ("/mail/", "/fr/mail/"):
            for other in ("/api/enquiries", ENDPOINT + "/", ENDPOINT + "/health",
                          "https://energydune-enquiries.tonygu0826.workers.dev/enquiries"):
                observed = page(path, html(True).replace(ENDPOINT, other))["security"]
                self.assertFalse(observed["csp"])
                self.assertFalse(observed["enquiry"])
            for other in ("'self'", "/api/analytics", EVENTS + "/health",
                          "https://energydune-insights.tonygu0826.workers.dev/events"):
                observed = page(path, html(True).replace(EVENTS, other))["security"]
                self.assertFalse(observed["csp"])
                self.assertTrue(observed["enquiry"])

    def test_edge_challenge_does_not_look_like_a_code_or_policy_regression(self):
        response = MagicMock(status=200, headers=Message())
        response.headers["Cf-Mitigated"] = "challenge"
        response.headers["CF-Ray"] = "PRIVATE"
        response.__enter__.return_value = response
        response.geturl.return_value = ORIGIN + "/app.js?v=" + "1" * 12
        with patch("audit.build_opener") as opener:
            opener.return_value.open.return_value = response
            resource = audit._fetch(ORIGIN + "/", ORIGIN)
            self.assertIsNone(audit._check_script("app.js", {("1" * 12, "sha384-" + "a" * 64)}))
        response.read.assert_not_called()
        self.assertNotIn("PRIVATE", str(resource))
        observed = audit._page(resource)
        self.assertEqual(observed["security"], {})
        self.assertEqual(observed["issues"][0]["severity"], "critical")
        self.assertIsNone(observed["sha256"])

    def test_tracking_script_and_connect_scope(self):
        privacy = html(legal=True, privacy=True)
        terms = html(legal=True)
        for path in ("/privacy.html", "/privacy-fr.html"):
            self.assertFalse(page(path, terms)["security"]["integrity"])
            changed = privacy.replace("connect-src 'none'", "connect-src " + EVENTS)
            self.assertFalse(page(path, changed)["security"]["csp"])
        for path in ("/terms.html", "/terms-fr.html"):
            self.assertNotIn("integrity", page(path, terms)["security"])
            self.assertFalse(page(path, privacy)["security"]["integrity"])
        for path in ("/", "/fr/", "/mail/", "/fr/mail/"):
            original = html(mail=path.endswith("/mail/"))
            missing = original.replace("tracking.js", "app.js")
            self.assertFalse(page(path, missing)["security"]["integrity"])
            changed = original.replace(EVENTS, EVENTS + "/other")
            self.assertFalse(page(path, changed)["security"]["csp"])
        self.assertFalse(page("/", html().replace(EVENTS, ENDPOINT + " " + EVENTS))["security"]["csp"])
        no_event = html(True).replace(" " + EVENTS, "")
        self.assertFalse(page("/mail/", no_event)["security"]["csp"])
        self.assertTrue(page("/mail/", no_event)["security"]["enquiry"])

    def test_changed_declarations_and_headers_only_count_confirmed_regressions(self):
        old = site(page("/mail/", html(True), HEADERS))
        body = (html(True).replace(ENDPOINT, "https://example.org/PRIVATE")
                .replace("no-referrer", "origin").replace("/app.js?v=1234567890ab", "//example.org/PRIVATE")
                .replace("sha384-", "invalid-"))
        changed = site(page("/mail/", body, {"strict-transport-security": "max-age=0"}))
        result = security.summarize(changed, old)
        self.assertEqual(result["status"], "attention")
        self.assertEqual(set(result["regressions"]), (set(security.PAGE) | set(security.HEADERS)) - {"https"})
        self.assertNotIn("PRIVATE", json.dumps([result, changed]))
        self.assertIn("询盘目标 1 页", "\n".join(security.render(result)))
        self.assertFalse(security.summarize(changed, site({"url": ORIGIN + "/mail/"}))["regressions"])

    def test_unavailable_incomplete_and_missing_are_not_passed(self):
        old = site(page("/", html(), HEADERS))
        for status in (None, 503):
            result = security.summarize(site(page("/", "", status=status)), old)
            self.assertEqual(result["platform_status"], "unknown")
            self.assertNotIn("csp", result["regressions"])
            self.assertEqual(result["status"], "unknown" if status is None else "attention")
        self.assertEqual(security.summarize(old, None)["status"], "incomplete")  # mail pages absent
        self.assertEqual(security.summarize({}, old)["status"], "unknown")
        self.assertFalse(page("/", "<html></html>")["security"]["csp"])
        self.assertFalse(page("/", html(True))["security"]["enquiry"])
        self.assertFalse(page("/", html().replace("</head>", "<script></script></head>"))["security"]["scripts"])
        self.assertTrue(security.response_checks({"x-frame-options": "SAMEORIGIN"})["framing"])
        self.assertFalse(security.response_checks({"content-security-policy": "frame-ancestors *"})["framing"])


if __name__ == "__main__":
    unittest.main()
