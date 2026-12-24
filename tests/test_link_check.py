"""Link checker: identifiers are not links, and a rate limit is not a broken page.

Defect (dq-commons#71, December 2026 link check): the two xAPI extension keys in portal/src/pages/learn.html were
reported as broken 404s, though they are identifiers that are never fetched, and four working github.com pages were
reported as broken because GitHub answered 503 to the checker. Each test has a deliberate break.
"""
import importlib.util
import re
import unittest
import unittest.mock as mock
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_links", ROOT / "scripts" / "check_links.py")
cl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cl)


def answering(code):
    def fake(req, timeout=20):
        raise urllib.error.HTTPError(req.full_url, code, "x", {}, None)
    return fake


class LinkCheck(unittest.TestCase):
    def test_xapi_extension_keys_are_not_collected(self):
        found = cl.collect()
        self.assertFalse([u for u in found if "/dq-commons/xapi/" in u])
        # deliberate break: without the identifier rule the keys in learn.html would be collected
        with mock.patch.object(cl, "IDENTIFIERS", ("https://never.invalid/",)):
            self.assertTrue([u for u in cl.collect() if "/dq-commons/xapi/" in u])

    def test_vocabulary_namespace_is_not_collected(self):
        # The dqc: namespace in knowledge/ontology.yaml is an identifier, reported as a 404 in #71
        ns = "https://cyberdudeuk.github.io/ndl-dq-assurance/vocab#"
        self.assertNotIn(ns, cl.collect())
        with mock.patch.object(cl, "IDENTIFIERS", ("https://never.invalid/",)):
            self.assertIn(ns, cl.collect())

    def test_moved_projects_use_their_new_address(self):
        # Five projects moved to gds-dtx on 9 December 2026. GitHub does not redirect Pages sites, so old addresses break.
        old = re.compile(r"https://cyberdudeuk\.github\.io/(dam-capability-playbooks|dam-policy-explorer|dcat-ap-uk|dsit-aoc-2026|github-repos-asset-catalogue)\b")
        self.assertFalse([u for u in cl.collect() if old.match(u)])
        # deliberate break: the pattern must catch an old address and leave this site's own alone
        self.assertTrue(old.match("https://cyberdudeuk.github.io/github-repos-asset-catalogue/#tooling"))
        self.assertFalse(old.match("https://cyberdudeuk.github.io/dq-commons/"))

    def test_rate_limit_and_busy_server_are_checked_by_hand(self):
        for code in (429, 503):
            with mock.patch.object(cl.urllib.request, "urlopen", answering(code)):
                self.assertEqual(cl.check("https://example.org/a")[2], "check by hand", code)

    def test_a_missing_page_is_still_broken(self):
        # deliberate break of the rule above: a 404 must never be softened to "check by hand"
        with mock.patch.object(cl.urllib.request, "urlopen", answering(404)):
            self.assertEqual(cl.check("https://example.org/a")[2], "broken")


if __name__ == "__main__":
    unittest.main()
