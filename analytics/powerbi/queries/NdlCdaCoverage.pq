let
    // Each page against the 13 critical data asset metadata properties
    Source = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/ndl/results/metadata-assessment.json"])),
    Pages = Table.FromRecords(Source[pages], {"collection", "slug", "cda_properties"}, MissingField.UseNull),
    Id = Table.AddColumn(Pages, "PageId", each [collection] & "/" & [slug], type text),
    Props = Table.AddColumn(Id, "P", each Record.ToTable([cda_properties])),
    Rows = Table.ExpandTableColumn(Table.SelectColumns(Props, {"PageId", "P"}), "P", {"Name", "Value"}, {"Property", "Status"}),
    Result = Table.TransformColumnTypes(Rows, {{"Property", type text}, {"Status", type text}})
in
    Result
