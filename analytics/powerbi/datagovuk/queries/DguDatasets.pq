let
  /* Every dataset on data.gov.uk, read from the public catalogue API and assessed against checks.json. */
  Base = "https://data.gov.uk",
  Get = (start as number) => Json.Document(Web.Contents(Base, [RelativePath = "api/action/package_search", Query = [rows = "1000", start = Text.From(start), sort = "name asc"]]))[result],
  Population = Get(0)[count],
  Pages = List.Generate(() => 0, each _ < Population, each _ + 1000, each Get(_)[results]),
  Records = List.Combine(Pages),
  AssessedAt = DateTimeZone.RemoveZone(DateTimeZone.UtcNow()),
  /* a field may be top level (newer records) or in extras (harvested records) */
  Field = (r as record, k as text) => let top = Record.FieldOrDefault(r, k, null), ex = List.Select(Record.FieldOrDefault(r, "extras", {}) ?? {}, each [key] = k) in if top <> null and top <> "" then top else if List.Count(ex) > 0 then ex{0}[value] else null,
  /* filled in: text with content, a number, a non-empty list (temporal fields can be lists of dates) or a non-empty record */
  Stated = (v) => if v = null then false else if v is list then List.AnyTrue(List.Transform(v, each _ <> null and Text.Trim(Text.From(_)) <> "")) else if v is record then Record.FieldCount(v) > 0 else Text.Trim(Text.From(v)) <> "",
  Row = (r as record) => let
      org = Record.FieldOrDefault(r, "organization", null),
      res = Record.FieldOrDefault(r, "resources", {}) ?? {},
      fmts = List.Distinct(List.Select(List.Transform(res, each Text.Upper(Text.Trim(Record.FieldOrDefault(_, "format", "") ?? ""))), each _ <> "")),
      modified = try DateTime.FromText(Record.FieldOrDefault(r, "metadata_modified", null)) otherwise null,
      created = try DateTime.FromText(Record.FieldOrDefault(r, "metadata_created", null)) otherwise null,
      days = if modified = null then null else Duration.Days(AssessedAt - modified),
      notes = Record.FieldOrDefault(r, "notes", "") ?? "",
      licence = if Stated(Record.FieldOrDefault(r, "license_id", null)) then Record.FieldOrDefault(r, "license_id", null) else Field(r, "licence")
    in [
      DatasetId = Record.FieldOrDefault(r, "id", null),
      Name = Record.FieldOrDefault(r, "name", null),
      Title = Record.FieldOrDefault(r, "title", null),
      Publisher = if org = null then null else Record.FieldOrDefault(org, "title", null),
      PublisherSlug = if org = null then null else Record.FieldOrDefault(org, "name", null),
      Created = created,
      Modified = modified,
      DaysSinceModified = days,
      Resources = List.Count(res),
      Formats = Text.Combine(fmts, " | "),
      Harvested = Stated(Field(r, "harvest_source_title")) or Stated(Field(r, "harvest_object_id")),
      DescriptionLength = Text.Length(notes),
      AssessedAt = AssessedAt,
      #"DAM-1" = Stated(if org = null then null else Record.FieldOrDefault(org, "title", null)),
      #"DAM-4" = days <> null and days <= 365,
      #"NDL-1" = days <> null and days <= 183,
      #"NDL-2" = Stated(Field(r, "frequency-of-update")) or Stated(Field(r, "update_frequency")),
      #"CDA-2" = Stated(Field(r, "temporal_coverage-from")) or Stated(Field(r, "temporal_coverage-to")),
      #"CDA-3" = Stated(licence),
      #"DQ-1" = Stated(Field(r, "spatial")) or Stated(Field(r, "bbox-west-long")),
      #"FAIR-1" = List.ContainsAny(fmts, {"CSV", "TSV", "JSON", "GEOJSON", "JSON-LD", "XML", "RDF", "TTL", "ODS", "GPKG", "KML", "GML", "PARQUET"}),
      #"FAIR-2" = List.ContainsAny(fmts, {"API", "WMS", "WFS", "WCS", "WMTS", "OGC WMS", "OGC WFS", "OGC API", "ESRI REST", "ARCGIS GEOSERVICES REST API", "SPARQL"}),
      #"DGU-1" = List.Count(res) > 0,
      #"DGU-2" = Text.Length(notes) >= 100,
      #"DGU-3" = List.AnyTrue(List.Transform({"contact-email", "foi-email", "foi-web", "dcat_publisher_email", "maintainer_email", "author_email"}, each Stated(Field(r, _))))
    ],
  Table0 = Table.FromRecords(List.Transform(Records, Row)),
  Unique = Table.Distinct(Table0, {"DatasetId"}),
  Typed = Table.TransformColumnTypes(Unique, {{"DatasetId", type text}, {"Name", type text}, {"Title", type text}, {"Publisher", type text}, {"PublisherSlug", type text}, {"Created", type datetime}, {"Modified", type datetime}, {"DaysSinceModified", Int64.Type}, {"Resources", Int64.Type}, {"Formats", type text}, {"Harvested", type logical}, {"DescriptionLength", Int64.Type}, {"AssessedAt", type datetime}, {"DAM-1", type logical}, {"DAM-4", type logical}, {"CDA-2", type logical}, {"CDA-3", type logical}, {"NDL-1", type logical}, {"NDL-2", type logical}, {"DQ-1", type logical}, {"FAIR-1", type logical}, {"FAIR-2", type logical}, {"DGU-1", type logical}, {"DGU-2", type logical}, {"DGU-3", type logical}}),
  /* fail the refresh rather than load an error as a blank (defect D-dgu-1) */
  CheckColumns = {"DAM-1", "DAM-4", "CDA-2", "CDA-3", "NDL-1", "NDL-2", "DQ-1", "FAIR-1", "FAIR-2", "DGU-1", "DGU-2", "DGU-3"},
  Errors = Table.RowCount(Table.SelectRowsWithErrors(Typed, CheckColumns)),
  Checked = if Errors > 0 then error Error.Record("Assessment error", Text.From(Errors) & " records raised an error in a check column; fix the query before publishing figures.") else Typed,
  Result = Table.AddColumn(Checked, "CatalogueCount", each Population, Int64.Type)
in
  Result
