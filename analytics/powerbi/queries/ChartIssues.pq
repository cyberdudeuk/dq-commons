let
    // Open data quality issues on the chart files, with priority and resolution timescale
    Source = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/portfolio/portfolio.json"])),
    T = Table.FromRecords(Source[assets], {"id", "issues"}, MissingField.UseNull),
    Rows = Table.ExpandListColumn(T, "issues"),
    Kept = Table.SelectRows(Rows, each [issues] <> null),
    Out = Table.ExpandRecordColumn(Kept, "issues", {"rule", "label", "issue_type", "dimension", "priority", "resolution", "performance", "target", "cycles_open", "overdue"}, {"RuleId", "Issue", "IssueType", "Dimension", "Priority", "Resolution", "Performance", "Target", "CyclesOpen", "Overdue"}),
    R = Table.RenameColumns(Out, {{"id", "AssetId"}}),
    Result = Table.TransformColumnTypes(R, {{"AssetId", type text}, {"RuleId", type text}, {"Issue", type text}, {"IssueType", type text}, {"Dimension", type text}, {"Priority", type text}, {"Resolution", type text}, {"Performance", type number}, {"Target", type number}, {"CyclesOpen", Int64.Type}, {"Overdue", type logical}})
in
    Result
