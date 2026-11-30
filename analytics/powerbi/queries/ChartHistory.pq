let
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
    Result
