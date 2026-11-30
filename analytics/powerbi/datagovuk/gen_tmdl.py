"""Measures for "data.gov.uk catalogue - DAM Policy and data quality". Each has a description (its tooltip)."""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from tmdl_common import build  # noqa: E402

CHECKS = [c for c in json.loads((HERE / "checks.json").read_text()) if c["assessable"]]
T = "DguDatasets"
H, C, P = "1 Population", "2 Checks", "3 Scores"
n = len(CHECKS)
score_expr = "AVERAGEX(DguDatasets, (" + " + ".join(f"INT({T}[{c['id']}])" for c in CHECKS) + f") / {n} * 100)"
all_expr = f"COUNTROWS(FILTER({T}, " + " && ".join(f"{T}[{c['id']}]" for c in CHECKS) + ")) + 0"
M = {T: [
    ("Datasets assessed", f"COUNTROWS({T})", "#,0", "Dataset records read from the data.gov.uk catalogue API at the last refresh.", H),
    ("Datasets in catalogue", f"MAX({T}[CatalogueCount])", "#,0", "Dataset count the catalogue reported at the start of the last refresh.", H),
    ("Share of catalogue read", "DIVIDE([Datasets assessed], [Datasets in catalogue])", "0.0%", "Datasets assessed as a share of the catalogue count. Below 100% means records were added, removed or skipped while paging.", H),
    ("Publishers", f"DISTINCTCOUNT({T}[Publisher])", "#,0", "Publishing organisations with at least one dataset.", H),
    ("Harvested datasets", f"CALCULATE(COUNTROWS({T}), {T}[Harvested] = TRUE()) + 0", "#,0", "Records harvested from another catalogue (for example the UK Location Programme) rather than entered on data.gov.uk.", H),
    ("Last assessed", f"MAX({T}[AssessedAt])", "dd mmm yyyy hh:nn", "When the catalogue was last read (UTC).", H),
    ("Mean dataset score", score_expr, "0.0", f"Average share of the {n} assessable checks each dataset meets (0 to 100).", P),
    ("Datasets meeting every check", all_expr, "#,0", f"Datasets that meet all {n} assessable checks.", P),
  ] + [
    (f"{c['id']} met %", f"DIVIDE(CALCULATE(COUNTROWS({T}), {T}[{c['id']}] = TRUE()) + 0, COUNTROWS({T}))", "0.0%", f"{c['label']}: share of datasets that meet it. {c['basis']}", C)
    for c in CHECKS
  ] + [
    ("Check met %", "SWITCH(SELECTEDVALUE(DguChecks[CheckId]), " + ", ".join(f'"{c["id"]}", [{c["id"]} met %]' for c in CHECKS) + ")", "0.0%",
     "Share of datasets meeting the check in context. Blank for checks the catalogue cannot assess.", C),
  ]}
here = HERE
(here / "model.tmdl").write_text(build(M))
print(sum(len(v) for v in M.values()), "measures")
