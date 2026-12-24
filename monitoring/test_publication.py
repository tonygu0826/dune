import hashlib
import unittest
from unittest.mock import patch

import publication as pub


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.paths = ["CNAME", ".nojekyll", "404.html", "index.html", "mail/index.html", "fr/mail/index.html",
                      "robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt", "company.json", "faq.json", "products.json"]
        self.files = {p: ("a"*40, 3) for p in self.paths}
        self.pages = [{"url": "https://energydune.com/" + p.removesuffix("index.html"), "status": 200,
                       "sha256": hashlib.sha256(b"abc").hexdigest()} for p in self.paths[3:]]
        self.site = {"pages": self.pages, "resources": {}, "summary": {"sitemap_valid": True}}

    @patch("publication.git", return_value=b"abc")
    def test_file_match_and_live_mismatch(self, git):
        result = pub.compare(self.site, self.files, self.files)
        self.assertEqual((result["status"], result["live_ok"], result["source_ok"]), ("ok", 10, 13))
        self.pages[-1]["sha256"] = "a" * 64
        self.assertEqual(pub.compare(self.site, self.files, self.files)["status"], "attention")
        self.pages[-1]["sha256"] = hashlib.sha256(b"abc").hexdigest()
        self.pages[0]["sha256"] = "b" * 64
        self.assertEqual(pub.compare(self.site, self.files, self.files)["status"], "attention")
        self.pages[0]["status"] = None
        self.assertEqual(pub.compare(self.site, self.files, self.files)["status"], "incomplete")
        self.assertEqual(pub.compare(self.site, {}, self.files)["status"], "attention")
        self.assertEqual(pub.compare(self.site, self.files, {})["status"], "attention")

    @patch("publication.tree")
    @patch("publication.git")
    def test_compare_previous_history_or_mark_shallow_unknown(self, git, tree):
        git.return_value = b"true"
        self.assertEqual(pub.inspect(self.site, None), {"status": "unknown"})
        tree.return_value = self.files

        def fake(*args):
            if args[0] == "merge-base":
                raise pub.subprocess.CalledProcessError(1, "git")
            if args[0] == "cat-file":
                return b"abc"
            if args[1] == "--is-shallow-repository":
                return b"false"
            return pub.BASE[args[1].removeprefix("refs/remotes/origin/")].encode()

        git.side_effect = fake
        self.assertEqual(pub.inspect(self.site, None)["status"], "ok")
        self.assertEqual(self.site["release_refs"], pub.BASE)
        previous = {"release_refs": dict(pub.BASE, main="a"*40)}
        result = pub.inspect(self.site, previous)
        self.assertEqual(result["status"], "attention")
        self.assertFalse(result["history"]["main"])
        self.assertIn("main", str(pub.render(result)))
        self.assertIsNone(pub.ancestry("invalid", "a"*40))
