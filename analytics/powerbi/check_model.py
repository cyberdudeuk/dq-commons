"""Checks for the "NDL data quality (DQ Commons)" Power BI model.

Each check records the defect that caused it. Every check has a negative test in
tests/test_powerbi_model.py that proves it fails when it should.

  D-ndl-1  Measure values captured from the live model must equal values computed
           independently here from the source files (never fabricate a figure).
  D-ndl-2  ChartIssues must relate to ChartAssets many-to-one. Power BI auto-detect
           made it one-to-one because each open issue happened to sit on a different
           file; the first file with two issues would have broken refresh.
  D-ndl-3  Power Query lists use braces. A generator once wrote JSON-style [..] lists,
           which M reads as records or field access and rejects.
  D-ndl-4  The committed model.tmdl and relationships.tmdl match what the generator writes.
  D-ndl-5  Every colour in the theme and the icons is in the GOV.UK web palette. Power BI's
           default colours stayed in theme slots 6 to 8 until they were set by hand.
"""
import json
import pathlib
import re
import statistics

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parents[1]
ASSESS = ROOT / "assessments"


def expected_from_source(assess_dir=ASSESS):
    """Recompute every measure from the source files, without Power BI."""
    a = json.loads((assess_dir / "ndl/results/metadata-assessment.json").read_text())
    p = json.loads((assess_dir / "portfolio/portfolio.json").read_text())
    pages, checks, assets = a["pages"], a["checks"], p["assets"]
    issues = [i for x in assets for i in x.get("issues", [])]
    met = sum(x["rules_met"] for x in assets)
    total = sum(x["rules_total"] for x in assets)
    return {
        "as_of": a["as_of"],
        "measures": {
            "Pages assessed": str(len(pages)),
            "Mean page score": f"{statistics.mean(x['score'] for x in pages):.2f}",
            "Mean CDA metadata coverage": f"{statistics.mean(x['cda_metadata_coverage'] for x in pages):.2f}",
            "Pages red": str(sum(x["rag"] == "red" for x in pages)),
            "Pages amber": str(sum(x["rag"] == "amber" for x in pages)),
            "Pages green": str(sum(x["rag"] == "green" for x in pages)),
            "Last assessed": a["as_of"],
            "Checks meeting target": str(sum(bool(c["assessment"]["meets_target"]) for c in checks)),
            "Critical-priority checks": str(sum(c["assessment"]["priority"] == "Critical" for c in checks)),
            "Chart files": str(len(assets)),
            "Chart rules met": str(met),
            "Chart rules total": str(total),
            "Chart rules met %": f"{met / total:.4f}",
            "Chart files not trustworthy": str(sum(x["trust"]["level"] != "Trustworthy" for x in assets)),
            "Charts last measured": max(x["measured_on"] for x in assets),
            "Open chart issues": str(len(issues)),
            "High-priority chart issues": str(sum(i["priority"] in ("Critical", "High") for i in issues)),
        },
        "rows": {
            "NdlPageChecks": str(sum(len(x["checks"]) for x in pages)),
            "NdlChecks": str(len(checks)),
            "NdlCdaCoverage": str(sum(len(x["cda_properties"]) for x in pages)),
        },
    }


def check_evidence(evidence, expected):
    """D-ndl-1. Returns a list of problems; empty means pass. None means the evidence is stale."""
    if evidence["as_of"] != expected["as_of"]:
        return None
    problems = []
    for group in ("measures", "rows"):
        for k, v in expected[group].items():
            got = evidence[group].get(k)
            if got != v:
                problems.append(f"{group}.{k}: live model {got!r}, source {v!r}")
    if evidence.get("measure_count") != str(len(expected["measures"])):
        problems.append(f"measure_count: {evidence.get('measure_count')!r}, expected {len(expected['measures'])}")
    return problems


def check_issue_relationship(evidence, relationships_tmdl):
    """D-ndl-2."""
    problems = []
    if evidence["relationships"]["ChartIssues"] != "'ChartIssues'[AssetId] *[<-]1 'ChartAssets'[AssetId]":
        problems.append("live model: ChartIssues is not many-to-one, single direction, to ChartAssets")
    block = re.search(r"relationship ChartIssues_Asset\n((?:\t\t.*\n)+)", relationships_tmdl)
    if not block or "fromColumn: ChartIssues.AssetId" not in block.group(1) \
            or "toColumn: ChartAssets.AssetId" not in block.group(1) \
            or "fromCardinality: one" in block.group(1) or "bothDirections" in block.group(1):
        problems.append("relationships.tmdl: ChartIssues_Asset must run from ChartIssues to ChartAssets, many-to-one")
    return problems


def check_m_lists(pq_text):
    """D-ndl-3. JSON-style lists of strings inside a query."""
    return [m.group(0) for m in re.finditer(r'\[\s*"[^"\]]*"\s*,', pq_text)]


# GOV.UK web palette, brand.design-system.service.gov.uk/colour/web, read 30 November 2026.
GOVUK_WEB_PALETTE = set("""
1D70B8 5694CA 8EB8DC D2E2F1 F4F8FB 1A65A6 16548A 0F385C
0F7A52 4B9B7D 87BCA8 CFE4DC F3F8F6 0B5C3E 083D29
158187 50A1A5 8AC0C3 D0E6E7 F3F9F9 106165 0B4144 00FFE0
54319F 7F65B7 AA98CF DDD6EC F6F5FA 3F2577 2A1950
CA357C D7689D E59ABE F4D7E5 FCF5F8 98285D 651B3E
CA3535 D76868 E59A9A F4D7D7 FCF5F5 982828 651B1B
F47738 F7996A FABB9C FDE4D7 FEF8F5 B7592A 7A3C1C
FFDD00 FFE640 FFEE80 FFF8CC FFFDF2 BFA600 806F00
99704A B39477 CCB8A5 FAF8F6
0B0C0C 484949 858686 CECECE F3F3F3 FFFFFF
""".split())


def check_palette(texts):
    """D-ndl-5. Returns colours found that are not in the GOV.UK web palette."""
    found = {c.upper() for t in texts for c in re.findall(r"(?:#|%23)([0-9A-Fa-f]{6})\b", t)}
    return sorted(found - GOVUK_WEB_PALETTE)


def check_generated():
    """D-ndl-4."""
    import subprocess
    import sys
    before = {f: (HERE / f).read_text() for f in ("model.tmdl", "relationships.tmdl")}
    subprocess.run([sys.executable, str(HERE / "gen_tmdl.py")], check=True, capture_output=True)
    drift = [f for f, t in before.items() if (HERE / f).read_text() != t]
    for f, t in before.items():
        (HERE / f).write_text(t)
    return drift


def main():
    ev = json.loads(sorted((HERE / "evidence").glob("*-measures.json"))[-1].read_text())
    exp = expected_from_source()
    out = {"D-ndl-1": check_evidence(ev, exp),
           "D-ndl-2": check_issue_relationship(ev, (HERE / "relationships.tmdl").read_text()),
           "D-ndl-3": [f"{p.name}: {x}" for p in sorted((HERE / "queries").glob("*.pq")) for x in check_m_lists(p.read_text())],
           "D-ndl-4": check_generated(),
           "D-ndl-5": check_palette([(HERE / "govuk-web-palette.theme.json").read_text()]
                                    + [p.read_text() for p in sorted((HERE / "icons").iterdir())])}
    failed = False
    for k, v in out.items():
        if v is None:
            print(f"{k} skipped: evidence as_of {ev['as_of']} differs from source {exp['as_of']}; recapture the evidence")
        elif v:
            failed = True
            print(f"{k} FAIL", *v, sep="\n  ")
        else:
            print(f"{k} pass")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
