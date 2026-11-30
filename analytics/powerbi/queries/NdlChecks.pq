let
    // The 20 checks, measured across all pages and scored with the GOV.UK data quality issues framework
    Source = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/ndl/results/metadata-assessment.json"])),
    T = Table.FromRecords(Source[checks], {"id", "label", "source", "issue_type", "dimension", "applicable", "pass", "partial", "fail", "performance", "assessment"}, MissingField.UseNull),
    A = Table.ExpandRecordColumn(T, "assessment", {"target", "meets_target", "priority", "priority_score", "resolution"}, {"Target", "MeetsTarget", "Priority", "PriorityScore", "Resolution"}),
    R = Table.RenameColumns(A, {{"id", "CheckId"}, {"label", "Check"}, {"source", "Source"}, {"issue_type", "IssueType"}, {"dimension", "Dimension"}, {"applicable", "Applicable"}, {"pass", "Pass"}, {"partial", "Partial"}, {"fail", "Fail"}, {"performance", "Performance"}}),
    Result = Table.TransformColumnTypes(R, {{"CheckId", type text}, {"Check", type text}, {"Source", type text}, {"IssueType", type text}, {"Dimension", type text}, {"Applicable", Int64.Type}, {"Pass", Int64.Type}, {"Partial", Int64.Type}, {"Fail", Int64.Type}, {"Performance", type number}, {"Target", type number}, {"MeetsTarget", type logical}, {"Priority", type text}, {"PriorityScore", Int64.Type}, {"Resolution", type text}})
in
    Result
