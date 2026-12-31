"""Facts typed into pages agree with their source.

Defects, found on 31 December 2026 when the portal was compared with a data quality standards paper:
- the tooling page said the toolkit has 15 checks (it has 17), 43 issue types (45) and 8 dimensions (11);
- docs/CONFORMANCE.md dated the data asset management policy 16 April 2026; GOV.UK and the baseline page say 27 May 2026;
- six entries placed the Government Digital Service in DSIT, after it moved to DCMS in November 2026;
- the baseline page referred to "earlier AI Mode answers", which no reader had seen.
Each test has a deliberate break.
"""
import importlib.util
import re
import unittest
from pathlib import Path

from dqkit.rules import CHECKS

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "portal" / "src" / "pages"
COUNT = re.compile(r"\b\d+ (?:checks, exact|issue types and|dimensions in CSV)")
OLD_DEPARTMENT = re.compile(r"Government Digital Service \(DSIT\)")


def policy_dates(text):
    return re.findall(r"^\| \[Data asset management policy in government\].*\| (\d+ \w+ \d{4}) \|$", text, re.M)


class PageFacts(unittest.TestCase):
    def test_tooling_counts_are_worked_out_not_typed(self):
        page = (PAGES / "tooling.html").read_text(encoding="utf-8")
        self.assertIsNone(COUNT.search(page))
        self.assertIsNotNone(COUNT.search("dqkit: 15 checks, exact scoring"))  # deliberate break
        spec = importlib.util.spec_from_file_location("portal_build", ROOT / "scripts" / "build_dq_portal.py")
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        tokens = build.count_tokens()
        self.assertEqual(tokens["__N_CHECKS__"], str(len(CHECKS)))
        for name in tokens:
            self.assertIn(name, page)

    def test_policy_date_matches_the_key_dates(self):
        text = (ROOT / "docs" / "CONFORMANCE.md").read_text(encoding="utf-8")
        self.assertEqual(policy_dates(text), ["27 May 2026"])
        self.assertIn("'2026-05-27', what: Data asset management policy published",
                      (ROOT / "knowledge" / "stakeholders.yaml").read_text(encoding="utf-8"))
        self.assertNotEqual(policy_dates(text.replace("27 May 2026", "16 April 2026")), ["27 May 2026"])  # deliberate break

    def test_gds_is_not_placed_in_its_old_department(self):
        for f in sorted((ROOT / "knowledge").glob("*.yaml")):
            self.assertIsNone(OLD_DEPARTMENT.search(f.read_text(encoding="utf-8")), f.name)
        self.assertIsNotNone(OLD_DEPARTMENT.search("publisher: Government Digital Service (DSIT)"))  # deliberate break

    def test_no_reference_to_unpublished_answers(self):
        for f in sorted(PAGES.glob("*.html")):
            self.assertNotIn("AI Mode", f.read_text(encoding="utf-8"), f.name)


if __name__ == "__main__":
    unittest.main()
