"""Measures for "NDL data quality (DQ Commons)". Each carries a description, shown as its tooltip."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from tmdl_common import build  # noqa: E402
P, C = "1 NDL pages", "2 Chart data files"
M = {
 "NdlPages": [
  ("Pages assessed", "COUNTROWS(NdlPages)", "0", "Curated NDL data pages assessed against 20 checks.", P),
  ("Mean page score", "AVERAGE(NdlPages[score])", "0.0", "Average share of the 20 checks each page passes (0 to 100).", P),
  ("Mean CDA metadata coverage", "AVERAGE(NdlPages[cda_metadata_coverage])", "0.0", "Average share of the 13 critical data asset metadata properties each page shows (0 to 100).", P),
  ("Pages red", "CALCULATE(COUNTROWS(NdlPages), NdlPages[rag] = \"red\") + 0", "0", "Pages rated red by the assessment.", P),
  ("Pages amber", "CALCULATE(COUNTROWS(NdlPages), NdlPages[rag] = \"amber\") + 0", "0", "Pages rated amber by the assessment.", P),
  ("Pages green", "CALCULATE(COUNTROWS(NdlPages), NdlPages[rag] = \"green\") + 0", "0", "Pages rated green by the assessment.", P),
  ("Last assessed", "MAX(NdlPages[AssessedOn])", "dd mmm yyyy", "Date of the page assessment the figures come from.", P)],
 "NdlChecks": [
  ("Checks meeting target", "CALCULATE(COUNTROWS(NdlChecks), NdlChecks[MeetsTarget] = TRUE()) + 0", "0", "Checks whose performance across all pages meets the data quality issues framework target.", P),
  ("Critical-priority checks", "CALCULATE(COUNTROWS(NdlChecks), NdlChecks[Priority] = \"Critical\") + 0", "0", "Checks scored Critical priority (resolve immediately) under the framework.", P)],
 "ChartAssets": [
  ("Chart files", "COUNTROWS(ChartAssets)", "0", "NDL chart data files measured by the data quality pipeline.", C),
  ("Chart rules met", "SUM(ChartAssets[RulesMet])", "0", "Data quality rules met across the chart files.", C),
  ("Chart rules total", "SUM(ChartAssets[RulesTotal])", "0", "Data quality rules applied across the chart files.", C),
  ("Chart rules met %", "DIVIDE([Chart rules met], [Chart rules total])", "0%", "Share of chart data quality rules met.", C),
  ("Chart files not trustworthy", "CALCULATE(COUNTROWS(ChartAssets), ChartAssets[TrustLevel] <> \"Trustworthy\") + 0", "0", "Chart files whose trust level is below Trustworthy.", C),
  ("Charts last measured", "MAX(ChartAssets[MeasuredOn])", "dd mmm yyyy", "Most recent measurement date of the chart files.", C)],
 "ChartIssues": [
  ("Open chart issues", "COUNTROWS(ChartIssues) + 0", "0", "Open data quality issues on the chart files.", C),
  ("High-priority chart issues", "CALCULATE(COUNTROWS(ChartIssues), ChartIssues[Priority] IN {\"Critical\", \"High\"}) + 0", "0", "Open chart issues of Critical or High priority.", C)]}
# One-to-many links: each fact table points at the table that holds one row per key.
R = [
 ("NdlPageChecks_Page", "NdlPageChecks.PageId", "NdlPages.PageId", ()),
 ("NdlPageChecks_Check", "NdlPageChecks.CheckId", "NdlChecks.CheckId", ()),
 ("NdlCdaCoverage_Page", "NdlCdaCoverage.PageId", "NdlPages.PageId", ()),
 ("ChartIssues_Asset", "ChartIssues.AssetId", "ChartAssets.AssetId", ()),
 ("ChartRules_Asset", "ChartRules.AssetId", "ChartAssets.AssetId", ()),
 ("ChartHistory_Asset", "ChartHistory.AssetId", "ChartAssets.AssetId", ())]
here = pathlib.Path(__file__).parent
(here / "model.tmdl").write_text(build(M))
# Relationships are kept apart: auto-detect creates most of them when the model is first saved,
# and re-adding one on the same columns makes a second active path. Apply only what is missing or wrong.
(here / "relationships.tmdl").write_text(build({}, R))
print(sum(len(v) for v in M.values()), "measures")
