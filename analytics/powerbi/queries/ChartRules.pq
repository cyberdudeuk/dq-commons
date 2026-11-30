let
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
    Result
