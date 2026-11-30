let
    // The 8 NDL chart data files measured by the dq-pipeline workflow (portfolio.json)
    Source = Json.Document(Web.Contents("https://raw.githubusercontent.com", [RelativePath = "cyberdudeuk/dq-commons/main/assessments/portfolio/portfolio.json"])),
    T = Table.FromRecords(Source[assets], {"id", "title", "owner", "iri", "measured_on", "next_due", "rows", "rules_met", "rules_total", "overdue", "trust", "route", "operations"}, MissingField.UseNull),
    Tr = Table.ExpandRecordColumn(T, "trust", {"level", "sharing", "action_plan_required"}, {"TrustLevel", "Sharing", "ActionPlanRequired"}),
    Ro = Table.ExpandRecordColumn(Tr, "route", {"route"}, {"Route"}),
    Op = Table.ExpandRecordColumn(Ro, "operations", {"open_issues", "control_failure_rate", "cycles_measured"}, {"OpenIssues", "ControlFailureRate", "CyclesMeasured"}),
    R = Table.RenameColumns(Op, {{"id", "AssetId"}, {"title", "Asset"}, {"owner", "Owner"}, {"iri", "Iri"}, {"measured_on", "MeasuredOn"}, {"next_due", "NextDue"}, {"rows", "Rows"}, {"rules_met", "RulesMet"}, {"rules_total", "RulesTotal"}, {"overdue", "OverdueIssues"}}),
    Result = Table.TransformColumnTypes(R, {{"AssetId", type text}, {"Asset", type text}, {"Owner", type text}, {"Iri", type text}, {"MeasuredOn", type date}, {"NextDue", type date}, {"Rows", Int64.Type}, {"RulesMet", Int64.Type}, {"RulesTotal", Int64.Type}, {"OverdueIssues", Int64.Type}, {"TrustLevel", type text}, {"Sharing", type text}, {"ActionPlanRequired", type logical}, {"Route", type text}, {"OpenIssues", Int64.Type}, {"ControlFailureRate", type number}, {"CyclesMeasured", Int64.Type}})
in
    Result
