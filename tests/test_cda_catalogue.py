"""Tests for the critical data asset catalogue (catalogue/).

The build needs downloads that are not kept in git, so these tests check the committed outputs, the reference
files and the build's own rules, not a fresh harvest.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CAT = ROOT / "catalogue"
DATA = CAT / "data"
REF = CAT / "reference"
PURPOSES = {f"P{i}" for i in range(1, 8)}


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, CAT / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


class Outputs(unittest.TestCase):
    def test_every_csv_matches_its_csvw_description(self):
        meta = json.loads((DATA / "csv-metadata.json").read_text(encoding="utf-8"))
        names = {t["url"] for t in meta["tables"]}
        self.assertEqual(names, {p.name for p in DATA.glob("*.csv")})
        for t in meta["tables"]:
            with (DATA / t["url"]).open(encoding="utf-8") as f:
                header = next(csv.reader(f))
            self.assertEqual(header, [c["name"] for c in t["tableSchema"]["columns"]], t["url"])
            for c in t["tableSchema"]["columns"]:
                self.assertTrue(c["dc:description"], f"{t['url']}:{c['name']} needs a description")

    def test_every_candidate_is_marked_as_a_candidate(self):
        cands = rows(DATA / "candidate-critical-data-assets.csv")
        self.assertGreater(len(cands), 100)
        ids = [c["asset_id"] for c in cands]
        self.assertEqual(len(ids), len(set(ids)), "asset ids must be unique")
        for c in cands:
            self.assertTrue(c["status"].startswith("candidate (inferred): not designated"), c["asset_id"])
            self.assertIn(c["level"], {"strong candidate", "candidate"})
            self.assertTrue(c["purposes"], c["asset_id"])
            self.assertLessEqual(set(c["purposes"].split(";")), PURPOSES, c["asset_id"])
            self.assertRegex(c["asset_id"], r"^(T75|SVC|LA|DGU)-")
            self.assertRegex(c["uk_cda_metadata_known"], r"^\d+ of 11$")

    def test_all_top_75_services_are_candidates(self):
        cands = {c["asset_id"] for c in rows(DATA / "candidate-critical-data-assets.csv")}
        self.assertEqual({f"T75-{n:02d}" for n in range(1, 76)}, {c for c in cands if c.startswith("T75-")})

    def test_no_personal_data_or_contact_details(self):
        email = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
        phone = re.compile(r"\b0\d{3,4}[ -]?\d{3}[ -]?\d{3,4}\b")
        for p in [p for p in list(DATA.glob("*")) + list(REF.glob("*")) if p.is_file()]:
            text = p.read_text(encoding="utf-8")
            self.assertIsNone(email.search(text), f"email address in {p.name}")
            self.assertIsNone(phone.search(text), f"phone number in {p.name}")

    def test_summary_agrees_with_the_files(self):
        s = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(s["candidate_assets"]["total"], len(rows(DATA / "candidate-critical-data-assets.csv")))
        self.assertEqual(s["datagovuk"]["datasets"], len(rows(DATA / "datagovuk-datasets.csv")))
        self.assertEqual(s["local_authorities"]["authorities"], len(rows(DATA / "local-authorities.csv")))
        self.assertEqual(s["local_authorities"]["expected_asset_records"], len(rows(DATA / "local-authority-asset-gaps.csv")))
        self.assertEqual(s["organisations_in_scope"], len(rows(DATA / "organisations.csv")))
        self.assertRegex(s["fingerprint"], r"^[0-9a-f]{16}$")

    def test_every_council_is_covered(self):
        la = rows(DATA / "local-authorities.csv")
        self.assertEqual({r["gss_code"] for r in la}, {r["gss_code"] for r in rows(REF / "local-authorities.csv")})
        self.assertEqual({r["nation"] for r in la}, {"England", "Wales", "Scotland", "Northern Ireland"})
        for r in la:
            self.assertGreater(int(r["asset_types_expected"]), 0, r["authority"])

    def test_linked_data_parses_and_uses_the_purposes(self):
        doc = json.loads((DATA / "catalogue.jsonld").read_text(encoding="utf-8"))
        types = {t for n in doc["@graph"] for t in ([n["@type"]] if isinstance(n["@type"], str) else n["@type"])}
        self.assertLessEqual({"dcat:Catalog", "dcat:Dataset", "org:Organization"}, types)
        scheme = json.loads((DATA / "purposes.skos.jsonld").read_text(encoding="utf-8"))
        self.assertEqual({c["skos:notation"] for c in scheme["skos:hasTopConcept"]}, PURPOSES)

    def test_return_starter_uses_the_commons_layout_and_guesses_nothing(self):
        sys.path.insert(0, str(ROOT))
        from dqkit import cdareturn
        starter = rows(DATA / "cda-return-starter.csv")
        self.assertTrue(starter)
        self.assertEqual(list(starter[0]), list(cdareturn.COLUMNS))
        for r in starter:  # owners, stewards and quality results come from the owner, never from here
            for col in ("gds_dataowner", "gds_datasteward", "gds_iao", "gds_dqapstatus", "gds_dq_completeness"):
                self.assertEqual(r[col], "", col)


class Reference(unittest.TestCase):
    def test_council_asset_types(self):
        mod = load("build_catalogue")
        types = mod.load_types()
        self.assertEqual(len({t["id"] for t in types}), len(types))
        for t in types:
            for key in ("name", "description", "tiers", "nations", "purposes", "shared_with", "route", "source",
                        "datagovuk_keywords"):
                self.assertTrue(t.get(key), f"{t['id']} needs {key}")
            self.assertLessEqual(set(t["tiers"]), {"single", "lower", "upper", "ni-district", "strategic"}, t["id"])
            self.assertLessEqual(set(t["nations"]), {"England", "Wales", "Scotland", "Northern Ireland"}, t["id"])
            self.assertLessEqual(set(t["purposes"]), PURPOSES, t["id"])
            self.assertIn(t["open"], {"yes", "no", "aggregate", "partly"}, t["id"])
            self.assertIn(t["personal_data"], {"yes", "no", "partly", "aggregate"}, t["id"])
            self.assertTrue(t["source"].startswith("https://www.gov.uk/"), t["id"])
            if t["personal_data"] == "yes":
                self.assertNotEqual(t["open"], "yes", f"{t['id']} holds personal data, so it cannot be open")

    def test_receiving_organisations_are_on_gov_uk(self):
        types = yaml.safe_load((REF / "local-authority-asset-types.yaml").read_text(encoding="utf-8"))["types"]
        slugs = {r["govuk_slug"] for r in rows(DATA / "organisations.csv") if r["govuk_slug"]}
        for t in types:
            for s in t["shared_with"]:
                self.assertIn(s, slugs, f"{t['id']}: {s} is not a GOV.UK organisation")

    def test_local_authorities_reference(self):
        la = rows(REF / "local-authorities.csv")
        codes = [r["gss_code"] for r in la]
        self.assertEqual(len(codes), len(set(codes)))
        for r in la:
            self.assertRegex(r["gss_code"], r"^[ENSW]\d{8}$")
        self.assertEqual(sum(1 for r in la if r["nation"] == "Scotland"), 32)
        self.assertEqual(sum(1 for r in la if r["nation"] == "Wales"), 22)
        self.assertEqual(sum(1 for r in la if r["nation"] == "Northern Ireland"), 11)

    def test_standards_applied_point_at_the_knowledge_base(self):
        known = {s["id"] for s in yaml.safe_load((ROOT / "knowledge/standards-catalogue.yaml").read_text(encoding="utf-8"))["standards"]}
        fw = yaml.safe_load((ROOT / "knowledge/frameworks.yaml").read_text(encoding="utf-8"))
        fw = fw if isinstance(fw, list) else fw.get("frameworks", fw)
        known |= {f"framework:{f['id']}" for f in fw}
        std = rows(REF / "standards-applied.csv")
        self.assertEqual({r["domain"] for r in std}, {"data", "digital", "tech", "cyber"})
        for r in std:
            if r["standard_id"]:
                self.assertIn(r["standard_id"], known)
            self.assertTrue(r["url"].startswith("https://"), r["standard"])
            self.assertIn(r["status"], {"applied", "partly applied", "referenced", "not applicable"})

    def test_related_repositories(self):
        rel = rows(REF / "related-repositories.csv")
        self.assertEqual({r["organisation"] for r in rel}, {"co-cddo", "gds-dtx", "alphagov", "cyberdudeuk"})
        names = [r["repository"] for r in rel]
        self.assertEqual(len(names), len(set(names)))
        for r in rel:
            self.assertEqual(r["repository"].split("/")[0], r["organisation"])
            self.assertIn(r["priority"], {"core", "adjacent"})
            if r["repository"] != "cyberdudeuk/dq-commons":
                self.assertTrue(r["evidence"] and r["connection"], r["repository"])


class Rules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = load("build_catalogue")

    def test_series_key_drops_dates(self):
        k = self.b.series_key
        self.assertEqual(k("UK Public Procurement Notices - April 2021"), k("UK Public Procurement Notices - May 2022"))
        self.assertEqual(k("Spend over 500 Q1 2019"), k("Spend over 500 Q3 2020"))

    def test_purpose_words(self):
        p = self.b.purposes_for
        self.assertIn("P7", p("national fraud initiative matches"))
        self.assertIn("P5", p("official statistics on pupils"))
        self.assertNotIn("P1", p("taxonomy of habitats"), "tax must be a whole word")

    def test_metadata_check_counts_only_what_is_known(self):
        known, missing = self.b.metadata_check(
            {"title": "A", "asset_id": "X", "owner": "Org", "evidence_url": "", "purposes": "P1", "source": "data.gov.uk",
             "note": "", "licence": "uk-ogl"}, issued="2026-01-01")
        self.assertEqual(known, "5 of 11")  # title, owner, date issued, licence and access rights (open)
        self.assertIn("security classification", missing)
        self.assertIn("description", missing)

    def test_harvest_never_asks_for_contact_fields(self):
        h = load("harvest")
        for f in h.DATASET_FIELDS + h.PUBLISHER_FIELDS:
            self.assertNotRegex(f, r"email|contact|maintainer|author|phone|foi")


class Standards(unittest.TestCase):
    """The DCAT-AP-UK and Metadata Exchange Model records (catalogue/check_standards.py)."""

    @classmethod
    def setUpClass(cls):
        cls.s = load("check_standards")
        cls.cands = rows(DATA / "candidate-critical-data-assets.csv")
        cls.dcat = json.loads((DATA / "candidates.dcat-ap-uk.json").read_text(encoding="utf-8"))
        cls.mem = json.loads((DATA / "candidates.mem.json").read_text(encoding="utf-8"))
        cls.conf = rows(DATA / "standards-conformance.csv")
        cls.lists = json.loads(cls.s.MEM_FILE.read_text(encoding="utf-8"))

    def test_one_record_per_candidate_in_each_standard(self):
        ids = [c["asset_id"] for c in self.cands]
        self.assertEqual([r["identifier"] for r in self.dcat], ids)
        self.assertEqual([r["identifier"].rsplit("/", 1)[1] for r in self.mem], ids)
        self.assertEqual([r["asset_id"] for r in self.conf], ids)

    def test_nothing_only_the_owner_knows_is_invented(self):
        for r in self.dcat:
            self.assertNotIn("criticalDataAsset", r, "candidates are never marked as designated")
            for p in ("contactPoint", "securityClassification", "accrualPeriodicity", "version"):
                self.assertNotIn(p, r)
        for r in self.mem:
            for p in ("contactPoint", "securityClassification", "updateFrequency", "version"):
                self.assertNotIn(p, r)
        for r in self.conf:
            self.assertIn("contactPoint", r["owner_to_supply"].split(";"))

    def test_missing_values_never_stand_in_for_mandatory_properties(self):
        profile = json.loads((CAT / "vendor/dcat-ap-uk/profile.json").read_text(encoding="utf-8"))
        mandatory = {x["p"] for x in profile["classes"]["Dataset"]["props"] if x["ob"] == "M"}
        for r in self.dcat:
            for mv in r.get("missingValue", []):
                self.assertNotIn(mv["missingProperty"], mandatory, r["id"])
                self.assertNotIn(mv["missingProperty"], r, r["id"])

    def test_mem_values_come_from_the_models_lists(self):
        orgs = set(self.lists["organisations"])
        for r in self.mem:
            if "publisher" in r:
                self.assertIn(r["publisher"], orgs)
                self.assertLessEqual(set(r["creator"]), orgs)
            if "accessRights" in r:
                self.assertIn(r["accessRights"], self.lists["enums"]["AccessRightsValues"])
        self.assertIn("contactPoint", self.lists["required"])
        self.assertTrue(self.lists["commit"])

    def test_mappings_are_cautious(self):
        base = {k: "" for k in self.cands[0]}
        c = dict(base, asset_id="DGU-x", title="t", source="data.gov.uk", licence="uk-ogl", personal_data="likely",
                 owner_org_id="gss:E06000001", last_updated="2026-01-02T10:00:00")
        r = self.s.dcat_record(c)
        self.assertEqual(r["personalData"], "ukcl:personal-data/unknown", "likely is not confirmed")
        self.assertEqual(r["accessRights"], "ukcl:access-rights/open")
        self.assertEqual(r["licence"], "ukcl:licences/ogl-3")
        self.assertEqual(r["modified"], "2026-01-02")
        self.assertIn("Not designated", r["description"])
        m = self.s.mem_record(c, self.lists)
        self.assertNotIn("publisher", m, "councils are not in the model's list, so none is given")
        svc = dict(c, source="GOV.UK service", licence="")
        self.assertNotIn("accessRights", self.s.dcat_record(svc), "access to service records is for the owner to say")

    def test_council_gap_in_the_model_is_reported(self):
        gss = {c["asset_id"] for c in self.cands if c["owner_org_id"].startswith("gss:")}
        self.assertTrue(gss)
        for r in self.conf:
            if r["asset_id"] in gss:
                self.assertEqual(r["mem_publisher_listed"], "no")
                self.assertIn("councils are not in its list", r["gap_in_standard"])

    @unittest.skipUnless(shutil.which("node"), "Node.js is needed to run the DCAT-AP-UK validator")
    def test_committed_results_match_the_validator(self):
        sample = self.dcat[:: max(1, len(self.dcat) // 25)]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "sample.json"
            path.write_text(json.dumps(sample), encoding="utf-8")
            got = self.s.run_dcat(path)
        conf = {r["asset_id"]: r for r in self.conf}
        for rec, res in zip(sample, got, strict=True):
            row = conf[rec["identifier"]]
            self.assertEqual(res["level"], row["dcat_ap_uk_level"])
            self.assertEqual(";".join(res["missing"]), row["dcat_ap_uk_missing"])
            self.assertEqual(";".join(res["if_designated_also"]), row["dcat_ap_uk_if_designated_also"])


class Wiring(unittest.TestCase):
    def test_mirror_and_agent_read_the_catalogue(self):
        cfg = yaml.safe_load((ROOT / ".onelake-mirror.yaml").read_text(encoding="utf-8"))
        self.assertIn("catalogue/data", cfg["include"])
        self.assertIn("catalogue/data/", (ROOT / "managed-agents/agents/dq-report-lead.md").read_text(encoding="utf-8"))

    def test_weekly_workflow_is_least_privilege(self):
        wf = yaml.safe_load((ROOT / ".github/workflows/cda-catalogue.yml").read_text(encoding="utf-8"))
        self.assertEqual(wf["permissions"], {"contents": "read"})
        job = wf["jobs"]["build"]
        self.assertEqual(job["permissions"], {"contents": "write"})
        self.assertIn("cyberdudeuk/dq-commons", job["if"])
        for step in job["steps"]:
            if "uses" in step:
                self.assertRegex(step["uses"], r"@[0-9a-f]{40}", "actions must be pinned to a commit")


class History(unittest.TestCase):
    """history.csv: the National Data Library estate over time, one row per weekly build."""

    def setUp(self):
        self.bc = load("build_catalogue")
        self.summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_latest_row_agrees_with_summary(self):
        last = rows(DATA / "history.csv")[-1]
        expected = {k: str(v) for k, v in self.bc.history_row(self.summary).items()}
        self.assertEqual(last, expected)

    def test_dates_are_unique_and_in_order(self):
        built = [r["built"] for r in rows(DATA / "history.csv")]
        self.assertEqual(built, sorted(set(built)))

    def test_same_day_rebuild_replaces_and_new_day_appends(self):
        path = self.tmp / "history.csv"
        self.bc.record_history(self.summary, path)
        self.bc.record_history(self.summary, path)
        self.assertEqual(len(rows(path)), 1, "a same-day rebuild must not add a second row")
        later = json.loads(json.dumps(self.summary))
        later["built"] = "2099-01-01"
        later["datagovuk"]["datasets"] += 1
        out = self.bc.record_history(later, path)
        self.assertEqual([r["built"] for r in out], [self.summary["built"], "2099-01-01"])
        self.assertEqual(len(rows(path)), 2, "earlier rows must be kept")

    def test_missing_field_fails_instead_of_writing_a_blank(self):
        # Negative test: proves the guard fails when it should.
        path = self.tmp / "history.csv"
        for blank in ("delete", None, ""):
            broken = json.loads(json.dumps(self.summary))
            if blank == "delete":
                del broken["datagovuk"]["datasets"]
            else:
                broken["datagovuk"]["datasets"] = blank
            with self.subTest(value=blank), self.assertRaises(KeyError):
                self.bc.record_history(broken, path)
            self.assertFalse(path.exists(), "nothing may be written when a field is missing or blank")

    def test_history_is_not_in_the_fingerprint(self):
        # A week that finds nothing new must still save nothing, so the history file cannot change the fingerprint.
        src = (CAT / "build_catalogue.py").read_text(encoding="utf-8")
        block = src[src.index("h = hashlib.sha256()"):src.index("summary = {")]
        self.assertNotIn("history", block)


class HarvestFields(unittest.TestCase):
    """D-CAT-01: extras asked for by their bare names come back empty, silently. D-CAT-02: '[]' is not recorded."""

    def setUp(self):
        sys.path.insert(0, str(CAT))
        self.addCleanup(sys.path.remove, str(CAT))
        self.h = load("harvest")
        self.bc = load("build_catalogue")

    def test_extras_are_requested_with_their_prefix(self):
        fl = self.h.request_fields()
        for f in ("frequency-of-update", "UKLP", "temporal_coverage-from", "temporal_coverage-to"):
            self.assertIn(f"extras_{f}", fl)
            self.assertNotIn(f, fl, f"{f} asked for by its bare name returns nothing (D-CAT-01)")
        self.assertIn("res_url", fl, "resources are counted from res_url; num_resources is never returned")

    def test_no_contact_field_is_requested(self):
        contact = ("email", "contact", "foi", "maintainer", "author", "phone")
        for f in self.h.request_fields():
            self.assertFalse(any(c in f.lower() for c in contact), f)

    def test_tidy_counts_resources_and_drops_links(self):
        r = self.h.tidy_dataset({"name": "x", "res_url": ["https://a", "https://b"], "extras_UKLP": "True",
                                 "extras_frequency-of-update": "monthly", "notes": "n", "res_format": ["CSV"]})
        self.assertEqual(r["num_resources"], 2)
        self.assertEqual(r["UKLP"], "True")
        self.assertEqual(r["frequency-of-update"], "monthly")
        self.assertNotIn("res_url", r)

    def test_coverage_values(self):
        cv = self.bc.coverage_values
        self.assertEqual(cv("[]"), [], "'[]' is not a recorded coverage (D-CAT-02)")
        self.assertEqual(cv('["2013-12-31"]'), ["2013-12-31"])
        self.assertEqual(cv(["", None]), [])
        self.assertEqual(cv(1997), ["1997"])
        self.assertEqual(self.bc.as_date('["2013-12-31"]'), "2013-12-31")
        self.assertEqual(self.bc.as_date('["1997"]'), "", "a bare year is not a date")
        self.assertEqual(self.bc.as_date([2001]), "")

    def test_committed_catalogue_has_resources_and_coverage(self):
        # Negative-tested: the 5 December file (every dataset 0 resources, no coverage) fails this check.
        problems = dataset_field_problems(rows(DATA / "datagovuk-datasets.csv"))
        self.assertEqual(problems, [])


def dataset_field_problems(ds: list[dict]) -> list[str]:
    """Fields that cannot plausibly be this empty across the whole catalogue (D-CAT-01, D-CAT-02)."""
    n = len(ds)
    share = {c: sum(1 for r in ds if r.get(c) not in (None, "", "0", "no")) / n
             for c in ("resources", "spatial_metadata", "update_frequency", "coverage_recorded")}
    out = [f"{c}: only {v:.1%} filled" for c, v in share.items() if v < 0.10]
    # The Power BI model measured 37.42% independently (analytics/powerbi/datagovuk/evidence, 30 November 2026);
    # counting '[]' as recorded gave 52.95% (D-CAT-02), so the band is 25% to 50%.
    cov = share["coverage_recorded"]
    if not 0.25 <= cov <= 0.50:
        out.append(f"coverage_recorded: {cov:.1%} is outside 25% to 50% (is '[]' counted as recorded?)")
    return out


class HarvestParity(unittest.TestCase):
    """The harvest CSV against the Power BI model's own measured check rates (its latest evidence file).

    Nine checks must agree within 1.5 points (the two were measured days apart). CDA-3 and DQ-1 cannot match yet:
    data.gov.uk's search index does not return every licence and spatial extra (KNOWN_GAPS), and DGU-3 reads
    contact fields, which the harvest never downloads."""

    MATCHED = ("DAM-1", "DAM-4", "NDL-1", "NDL-2", "CDA-2", "FAIR-1", "FAIR-2", "DGU-1", "DGU-2")
    KNOWN_GAPS = ("CDA-3", "DQ-1", "DGU-3")

    def setUp(self):
        self.bc = load("build_catalogue")

    def test_licence_text(self):
        self.assertEqual(self.bc.licence_text('["Open Government Licence"]'), "Open Government Licence")
        self.assertEqual(self.bc.licence_text("[]"), "")
        self.assertTrue(self.bc.is_open_licence("Contains public sector information licensed under the Open Government Licence v3.0"))
        self.assertTrue(self.bc.is_open_licence("uk-ogl"))
        self.assertFalse(self.bc.is_open_licence("Personal Use; PSMA Sharing Constraint"))
        self.assertFalse(self.bc.is_open_licence(""))

    def test_licence_text_removes_contacts(self):
        got = self.bc.licence_text('["Ask dovemarine@example.ac.uk or call 0191 208 6000 for terms"]')
        self.assertNotIn("@", got)
        self.assertNotIn("0191", got)
        self.assertIn("[contact removed]", got)

    def test_rates_match_the_model(self):
        self.assertEqual(parity_problems(rows(DATA / "datagovuk-datasets.csv"), self.MATCHED), [])

    def test_parity_check_fails_on_the_old_file(self):
        import io
        import subprocess
        old = subprocess.run(["git", "show", "a5ad8fc:catalogue/data/datagovuk-datasets.csv"], cwd=ROOT,
                             capture_output=True, text=True)
        if old.returncode != 0:
            self.skipTest("history not available in a shallow clone")
        problems = parity_problems(list(csv.DictReader(io.StringIO(old.stdout))), ("DGU-1", "NDL-2", "CDA-2"))
        self.assertEqual(len(problems), 3, problems)


OPEN_FMT = {"CSV", "TSV", "JSON", "GEOJSON", "JSON-LD", "XML", "RDF", "TTL", "ODS", "GPKG", "KML", "GML", "PARQUET"}
API_FMT = {"API", "WMS", "WFS", "WCS", "WMTS", "OGC WMS", "OGC WFS", "OGC API", "ESRI REST",
           "ARCGIS GEOSERVICES REST API", "SPARQL"}


def harvest_rates(ds: list[dict], built: str) -> dict:
    from datetime import date
    asof = date.fromisoformat(built)

    def age(r):
        try:
            return (asof - date.fromisoformat(r["modified"])).days
        except ValueError:
            return None
    n = len(ds)
    tests = {
        "DAM-1": lambda r: r["publisher"] != "",
        "DAM-4": lambda r: age(r) is not None and age(r) <= 365,
        "NDL-1": lambda r: age(r) is not None and age(r) <= 183,
        "NDL-2": lambda r: r.get("update_frequency", "") != "",
        "CDA-2": lambda r: r.get("coverage_recorded") == "yes",
        "FAIR-1": lambda r: bool(OPEN_FMT & set(r["formats"].split(";"))),
        "FAIR-2": lambda r: bool(API_FMT & set(r["formats"].split(";"))),
        "DGU-1": lambda r: r["resources"] not in ("0", ""),
        "DGU-2": lambda r: r.get("description_100_plus") == "yes",
    }
    return {k: sum(1 for r in ds if f(r)) / n for k, f in tests.items()}


def parity_problems(ds: list[dict], checks) -> list[str]:
    import glob
    ev = json.loads(Path(sorted(glob.glob(str(ROOT / "analytics/powerbi/datagovuk/evidence/*-measures.json")))[-1]).read_text())
    built = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))["built"]
    got = harvest_rates(ds, built)
    out = []
    for k in checks:
        want = float(ev["checks"][k]["raw"])
        if abs(got[k] - want) > 0.015:
            out.append(f"{k}: harvest {got[k]:.4f}, model {want:.4f}")
    return out


if __name__ == "__main__":
    unittest.main()
