"""Power Query (M) for the Power BI semantic model "NDL data quality (DQ Commons)".

Every table reads the files this repository's own scripts publish (scripts/run_ndl_assessment.py and the
dq-pipeline workflow), straight from GitHub. The repository is public, so the model uses an anonymous Web
connection: no credentials, and nothing here that is not already published. Base URL is static and paths
go in RelativePath, so the Power BI service can refresh it.
"""
import pathlib
OUT = pathlib.Path(__file__).parent / "queries"; OUT.mkdir(exist_ok=True)
RAW = 'Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/%s"])'
MA = "Json.Document(" + RAW % "ndl/results/metadata-assessment.json" + ")"
PF = "Json.Document(" + RAW % "portfolio/portfolio.json" + ")"
Q = {}
Q["NdlPages"] = f'''let
    // 84 curated NDL pages, each scored on 20 checks (DAM policy, CDA metadata guidance, NDL curation, DQAP, FAIR)
    Source = {MA},
    T = Table.FromRecords(Source[pages], {{"collection", "slug", "title", "provider", "url", "score", "rag", "cda_metadata_coverage"}}, MissingField.UseNull),
    Id = Table.AddColumn(T, "PageId", each [collection] & "/" & [slug], type text),
    Asof = Table.AddColumn(Id, "AssessedOn", each Date.FromText(Source[as_of]), type date),
    Result = Table.TransformColumnTypes(Asof, {{{{"collection", type text}}, {{"slug", type text}}, {{"title", type text}}, {{"provider", type text}}, {{"url", type text}}, {{"score", type number}}, {{"rag", type text}}, {{"cda_metadata_coverage", type number}}}})
in
    Result'''
Q["NdlPageChecks"] = f'''let
    // One row per page and check: pass, partial or fail, with the issue type it would raise
    Source = {MA},
    Pages = Table.FromRecords(Source[pages], {{"collection", "slug", "checks"}}, MissingField.UseNull),
    Id = Table.AddColumn(Pages, "PageId", each [collection] & "/" & [slug], type text),
    Rows = Table.ExpandListColumn(Table.SelectColumns(Id, {{"PageId", "checks"}}), "checks"),
    Out = Table.ExpandRecordColumn(Rows, "checks", {{"id", "status", "issue_type", "dimension", "impact"}}, {{"CheckId", "Status", "IssueType", "Dimension", "Impact"}}),
    Result = Table.TransformColumnTypes(Out, {{{{"CheckId", type text}}, {{"Status", type text}}, {{"IssueType", type text}}, {{"Dimension", type text}}, {{"Impact", Int64.Type}}}})
in
    Result'''
Q["NdlChecks"] = f'''let
    // The 20 checks, measured across all pages and scored with the GOV.UK data quality issues framework
    Source = {MA},
    T = Table.FromRecords(Source[checks], {{"id", "label", "source", "issue_type", "dimension", "applicable", "pass", "partial", "fail", "performance", "assessment"}}, MissingField.UseNull),
    A = Table.ExpandRecordColumn(T, "assessment", {{"target", "meets_target", "priority", "priority_score", "resolution"}}, {{"Target", "MeetsTarget", "Priority", "PriorityScore", "Resolution"}}),
    R = Table.RenameColumns(A, {{{{"id", "CheckId"}}, {{"label", "Check"}}, {{"source", "Source"}}, {{"issue_type", "IssueType"}}, {{"dimension", "Dimension"}}, {{"applicable", "Applicable"}}, {{"pass", "Pass"}}, {{"partial", "Partial"}}, {{"fail", "Fail"}}, {{"performance", "Performance"}}}}),
    Result = Table.TransformColumnTypes(R, {{{{"CheckId", type text}}, {{"Check", type text}}, {{"Source", type text}}, {{"IssueType", type text}}, {{"Dimension", type text}}, {{"Applicable", Int64.Type}}, {{"Pass", Int64.Type}}, {{"Partial", Int64.Type}}, {{"Fail", Int64.Type}}, {{"Performance", type number}}, {{"Target", type number}}, {{"MeetsTarget", type logical}}, {{"Priority", type text}}, {{"PriorityScore", Int64.Type}}, {{"Resolution", type text}}}})
in
    Result'''
Q["NdlCdaCoverage"] = f'''let
    // Each page against the 13 critical data asset metadata properties
    Source = {MA},
    Pages = Table.FromRecords(Source[pages], {{"collection", "slug", "cda_properties"}}, MissingField.UseNull),
    Id = Table.AddColumn(Pages, "PageId", each [collection] & "/" & [slug], type text),
    Props = Table.AddColumn(Id, "P", each Record.ToTable([cda_properties])),
    Rows = Table.ExpandTableColumn(Table.SelectColumns(Props, {{"PageId", "P"}}), "P", {{"Name", "Value"}}, {{"Property", "Status"}}),
    Result = Table.TransformColumnTypes(Rows, {{{{"Property", type text}}, {{"Status", type text}}}})
in
    Result'''
Q["ChartAssets"] = f'''let
    // The 8 NDL chart data files measured by the dq-pipeline workflow (portfolio.json)
    Source = {PF},
    T = Table.FromRecords(Source[assets], {{"id", "title", "owner", "iri", "measured_on", "next_due", "rows", "rules_met", "rules_total", "overdue", "trust", "route", "operations"}}, MissingField.UseNull),
    Tr = Table.ExpandRecordColumn(T, "trust", {{"level", "sharing", "action_plan_required"}}, {{"TrustLevel", "Sharing", "ActionPlanRequired"}}),
    Ro = Table.ExpandRecordColumn(Tr, "route", {{"route"}}, {{"Route"}}),
    Op = Table.ExpandRecordColumn(Ro, "operations", {{"open_issues", "control_failure_rate", "cycles_measured"}}, {{"OpenIssues", "ControlFailureRate", "CyclesMeasured"}}),
    R = Table.RenameColumns(Op, {{{{"id", "AssetId"}}, {{"title", "Asset"}}, {{"owner", "Owner"}}, {{"iri", "Iri"}}, {{"measured_on", "MeasuredOn"}}, {{"next_due", "NextDue"}}, {{"rows", "Rows"}}, {{"rules_met", "RulesMet"}}, {{"rules_total", "RulesTotal"}}, {{"overdue", "OverdueIssues"}}}}),
    Result = Table.TransformColumnTypes(R, {{{{"AssetId", type text}}, {{"Asset", type text}}, {{"Owner", type text}}, {{"Iri", type text}}, {{"MeasuredOn", type date}}, {{"NextDue", type date}}, {{"Rows", Int64.Type}}, {{"RulesMet", Int64.Type}}, {{"RulesTotal", Int64.Type}}, {{"OverdueIssues", Int64.Type}}, {{"TrustLevel", type text}}, {{"Sharing", type text}}, {{"ActionPlanRequired", type logical}}, {{"Route", type text}}, {{"OpenIssues", Int64.Type}}, {{"ControlFailureRate", type number}}, {{"CyclesMeasured", Int64.Type}}}})
in
    Result'''
Q["ChartIssues"] = f'''let
    // Open data quality issues on the chart files, with priority and resolution timescale
    Source = {PF},
    T = Table.FromRecords(Source[assets], {{"id", "issues"}}, MissingField.UseNull),
    Rows = Table.ExpandListColumn(T, "issues"),
    Kept = Table.SelectRows(Rows, each [issues] <> null),
    Out = Table.ExpandRecordColumn(Kept, "issues", {{"rule", "label", "issue_type", "dimension", "priority", "resolution", "performance", "target", "cycles_open", "overdue"}}, {{"RuleId", "Issue", "IssueType", "Dimension", "Priority", "Resolution", "Performance", "Target", "CyclesOpen", "Overdue"}}),
    R = Table.RenameColumns(Out, {{{{"id", "AssetId"}}}}),
    Result = Table.TransformColumnTypes(R, {{{{"AssetId", type text}}, {{"RuleId", type text}}, {{"Issue", type text}}, {{"IssueType", type text}}, {{"Dimension", type text}}, {{"Priority", type text}}, {{"Resolution", type text}}, {{"Performance", type number}}, {{"Target", type number}}, {{"CyclesOpen", Int64.Type}}, {{"Overdue", type logical}}}})
in
    Result'''
Q["ChartRules"] = '''let
    // Every rule on every chart file, read from each file's results.json (paths built from the asset list)
    Ids = ChartAssets[AssetId],
    One = (id as text) as table =>
        let
            J = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/ndl/results/" & id & ".results.json"])),
            T = Table.FromRecords(J[results], {"id", "check", "description", "dimension", "performance", "failed", "assessment"}, MissingField.UseNull),
            A = Table.ExpandRecordColumn(T, "assessment", {"target", "meets_target", "priority", "priority_score"}, {"Target", "MeetsTarget", "Priority", "PriorityScore"})
        in
            Table.AddColumn(A, "AssetId", each id, type text),
    All = Table.Combine(List.Transform(Ids, One)),
    R = Table.RenameColumns(All, {{"id", "RuleId"}, {"check", "Measure"}, {"description", "Rule"}, {"dimension", "Dimension"}, {"performance", "Performance"}, {"failed", "FailedRecords"}}),
    Result = Table.TransformColumnTypes(R, {{"RuleId", type text}, {"Measure", type text}, {"Rule", type text}, {"Dimension", type text}, {"Performance", type number}, {"FailedRecords", Int64.Type}, {"Target", type number}, {"MeetsTarget", type logical}, {"Priority", type text}, {"PriorityScore", Int64.Type}})
in
    Result'''
Q["ChartHistory"] = '''let
    // Each measurement cycle of each rule (portfolio/history), for trends as cycles accumulate
    Ids = ChartAssets[AssetId],
    One = (id as text) as table =>
        let
            C = Csv.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/portfolio/history/" & id & ".history.csv"]), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
            H = Table.PromoteHeaders(C, [PromoteAllScalars = true])
        in
            Table.AddColumn(H, "AssetId", each id, type text),
    All = Table.Combine(List.Transform(Ids, One)),
    R = Table.RenameColumns(All, {{"date", "MeasuredOn"}, {"rule_id", "RuleId"}, {"value", "Value"}, {"target", "Target"}, {"meets_target", "MeetsTarget"}}),
    Result = Table.TransformColumnTypes(R, {{"MeasuredOn", type date}, {"RuleId", type text}, {"Value", type number}, {"Target", type number}, {"MeetsTarget", type logical}}, "en-GB")
in
    Result'''
for n, m in Q.items():
    (OUT / f"{n}.pq").write_text(m + "\n")
print(len(Q), "queries")
