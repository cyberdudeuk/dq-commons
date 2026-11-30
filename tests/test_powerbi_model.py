"""The NDL data quality Power BI model: live evidence matches the source, and each check fails when it should."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PBI = ROOT / "analytics" / "powerbi"
sys.path.insert(0, str(PBI))
import check_model as cm  # noqa: E402

EVIDENCE = json.loads(sorted((PBI / "evidence").glob("*-measures.json"))[-1].read_text())
RELS = (PBI / "relationships.tmdl").read_text()


class Evidence(unittest.TestCase):
    """D-ndl-1: figures shown in Power BI equal figures recomputed from the source files."""

    def test_live_model_matches_source(self):
        problems = cm.check_evidence(EVIDENCE, cm.expected_from_source())
        if problems is None:
            self.skipTest("evidence predates the current assessment; recapture it from the DAX query view")
        self.assertEqual(problems, [])

    def test_fails_on_a_wrong_figure(self):
        bad = copy.deepcopy(EVIDENCE)
        bad["measures"]["Pages red"] = "35"
        exp = cm.expected_from_source()
        bad["as_of"] = exp["as_of"]
        self.assertTrue(any("Pages red" in p for p in cm.check_evidence(bad, exp)))

    def test_fails_on_a_missing_measure(self):
        bad = copy.deepcopy(EVIDENCE)
        exp = cm.expected_from_source()
        bad["as_of"] = exp["as_of"]
        bad["measure_count"] = "16"
        self.assertTrue(any("measure_count" in p for p in cm.check_evidence(bad, exp)))

    def test_stale_evidence_is_reported_not_passed(self):
        bad = copy.deepcopy(EVIDENCE)
        bad["as_of"] = "1999-01-01"
        self.assertIsNone(cm.check_evidence(bad, cm.expected_from_source()))


class IssueRelationship(unittest.TestCase):
    """D-ndl-2: ChartIssues to ChartAssets is many-to-one, single direction."""

    def test_passes(self):
        self.assertEqual(cm.check_issue_relationship(EVIDENCE, RELS), [])

    def test_fails_on_auto_detected_one_to_one(self):
        bad = copy.deepcopy(EVIDENCE)
        bad["relationships"]["ChartIssues"] = "'ChartIssues'[AssetId] 1[<->]1 'ChartAssets'[AssetId]"
        self.assertTrue(cm.check_issue_relationship(bad, RELS))

    def test_fails_on_reversed_or_both_directions_in_script(self):
        reversed_ = RELS.replace("fromColumn: ChartIssues.AssetId", "fromColumn: ChartAssets.AssetId")
        self.assertTrue(cm.check_issue_relationship(EVIDENCE, reversed_))
        both = RELS.replace("\trelationship ChartIssues_Asset\n", "\trelationship ChartIssues_Asset\n\t\tcrossFilteringBehavior: bothDirections\n")
        self.assertTrue(cm.check_issue_relationship(EVIDENCE, both))


class MLists(unittest.TestCase):
    """D-ndl-3: Power Query lists use braces, not JSON brackets."""

    def test_queries_pass(self):
        for p in sorted((PBI / "queries").glob("*.pq")):
            self.assertEqual(cm.check_m_lists(p.read_text()), [], p.name)

    def test_fails_on_json_list(self):
        self.assertTrue(cm.check_m_lists('Table.FromRecords(x, ["a", "b"])'))


class Palette(unittest.TestCase):
    """D-ndl-5: theme and icon colours come from the GOV.UK web palette."""

    def test_theme_and_icons_pass(self):
        texts = [(PBI / "govuk-web-palette.theme.json").read_text()] + [p.read_text() for p in sorted((PBI / "icons").iterdir())]
        self.assertEqual(cm.check_palette(texts), [])

    def test_fails_on_a_power_bi_default(self):
        self.assertEqual(cm.check_palette(['{"dataColors": ["#1D70B8", "#D64550"]}']), ["D64550"])

    def test_fails_on_an_encoded_icon_colour(self):
        self.assertEqual(cm.check_palette(["stroke='%23118DFF'"]), ["118DFF"])


class Generated(unittest.TestCase):
    """D-ndl-4: committed scripts match the generator."""

    def test_no_drift(self):
        self.assertEqual(cm.check_generated(), [])

    def test_fails_on_hand_edit(self):
        f = PBI / "model.tmdl"
        original = f.read_text()
        try:
            f.write_text(original + "\n// hand edit\n")
            self.assertEqual(cm.check_generated(), ["model.tmdl"])
        finally:
            f.write_text(original)


if __name__ == "__main__":
    unittest.main()
