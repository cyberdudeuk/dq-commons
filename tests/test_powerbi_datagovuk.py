"""The data.gov.uk whole-population Power BI model: evidence and query checks, each with a negative test."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DGU = ROOT / "analytics" / "powerbi" / "datagovuk"
sys.path.insert(0, str(DGU))
import check_dgu_model as cm  # noqa: E402

EVIDENCE = json.loads(sorted((DGU / "evidence").glob("*-measures.json"))[-1].read_text())
QUERY = (DGU / "queries" / "DguDatasets.pq").read_text()


class NoBlanks(unittest.TestCase):
    """D-dgu-1: an error in a check is never loaded as a blank."""

    def test_evidence_has_no_blanks(self):
        self.assertEqual(cm.check_no_blanks(EVIDENCE), [])

    def test_fails_on_the_original_defect(self):
        bad = copy.deepcopy(EVIDENCE)
        bad["blank_check_values"]["CDA-2"] = 30308
        self.assertEqual(cm.check_no_blanks(bad), ["CDA-2: 30308 blank"])

    def test_query_fails_loudly(self):
        self.assertIn("Table.SelectRowsWithErrors(Typed, CheckColumns)", QUERY)
        self.assertIn("error Error.Record(", QUERY)


class Population(unittest.TestCase):
    """D-dgu-2: the whole catalogue is read once."""

    def test_passes(self):
        self.assertEqual(cm.check_population(EVIDENCE), [])

    def test_fails_on_short_read_or_duplicates(self):
        bad = copy.deepcopy(EVIDENCE)
        bad["population"]["assessed"] -= 1000
        self.assertTrue(cm.check_population(bad))
        bad = copy.deepcopy(EVIDENCE)
        bad["population"]["distinct_ids"] -= 1
        self.assertTrue(cm.check_population(bad))


class NoContactDetails(unittest.TestCase):
    """D-dgu-3: contact details are never loaded."""

    def test_query_passes(self):
        self.assertEqual(cm.check_no_contact_columns(QUERY), [])
        self.assertIn("DGU-3", cm.output_columns(QUERY))

    def test_fails_if_a_contact_column_is_added(self):
        bad = QUERY.replace("DatasetId = ", 'ContactEmail = Field(r, "contact-email"), DatasetId = ', 1)
        self.assertEqual(cm.check_no_contact_columns(bad), ["ContactEmail"])


class MeasuresMatchRaw(unittest.TestCase):
    """D-dgu-4: each check measure equals the share recomputed from its column."""

    def test_passes(self):
        self.assertEqual(cm.check_measures_match_raw(EVIDENCE), [])

    def test_fails_on_mismatch(self):
        bad = copy.deepcopy(EVIDENCE)
        k = next(iter(bad["checks"]))
        bad["checks"][k]["measure"] = "0.0000"
        self.assertTrue(cm.check_measures_match_raw(bad))

    def test_every_assessable_check_has_evidence(self):
        ids = {c["id"] for c in cm.CHECKS if c["assessable"]}
        self.assertEqual(set(EVIDENCE["checks"]), ids)


if __name__ == "__main__":
    unittest.main()
