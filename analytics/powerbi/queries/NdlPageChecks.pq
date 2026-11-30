let
    // One row per page and check: pass, partial or fail, with the issue type it would raise
    Source = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/ndl/results/metadata-assessment.json"])),
    Pages = Table.FromRecords(Source[pages], {"collection", "slug", "checks"}, MissingField.UseNull),
    Id = Table.AddColumn(Pages, "PageId", each [collection] & "/" & [slug], type text),
    Rows = Table.ExpandListColumn(Table.SelectColumns(Id, {"PageId", "checks"}), "checks"),
    Out = Table.ExpandRecordColumn(Rows, "checks", {"id", "status", "issue_type", "dimension", "impact"}, {"CheckId", "Status", "IssueType", "Dimension", "Impact"}),
    Result = Table.TransformColumnTypes(Out, {{"CheckId", type text}, {"Status", type text}, {"IssueType", type text}, {"Dimension", type text}, {"Impact", Int64.Type}})
in
    Result
