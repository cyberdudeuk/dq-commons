let
    // 84 curated NDL pages, each scored on 20 checks (DAM policy, CDA metadata guidance, NDL curation, DQAP, FAIR)
    Source = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/ndl/results/metadata-assessment.json"])),
    T = Table.FromRecords(Source[pages], {"collection", "slug", "title", "provider", "url", "score", "rag", "cda_metadata_coverage"}, MissingField.UseNull),
    Id = Table.AddColumn(T, "PageId", each [collection] & "/" & [slug], type text),
    Asof = Table.AddColumn(Id, "AssessedOn", each Date.FromText(Source[as_of]), type date),
    Result = Table.TransformColumnTypes(Asof, {{"collection", type text}, {"slug", type text}, {"title", type text}, {"provider", type text}, {"url", type text}, {"score", type number}, {"rag", type text}, {"cda_metadata_coverage", type number}})
in
    Result
