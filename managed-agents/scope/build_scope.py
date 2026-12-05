"""Build the agent's scope lists from GOV.UK's public APIs.

Run from the repository root:   python managed-agents/scope/build_scope.py

It reads (no key needed):
  - the GOV.UK search API: every service start page (national "transaction" and council "local_transaction")
    and every step-by-step journey ("step_by_step_nav")
  - the GOV.UK content API: the browse topics, and the steps and links inside each step-by-step journey
  - the GOV.UK search API again: service assessment reports ("service_standard_report")

It writes, in managed-agents/scope/:
  govuk-services.csv                 every GOV.UK service start page, with its life event or organisation stage
  life-events-and-lifecycles.csv     cradle-to-grave life events for people and households, and lifecycle
                                     stages for organisations, each with its services, organisations and journeys
  whole-of-government-journeys.csv   GOV.UK's step-by-step journeys, with the organisations and services in each
  top-75-services.csv                adds to each of the top 75: the matching GOV.UK page, what GOV.UK says about it
                                     now (title, organisations, last updated), its latest service assessment
                                     report, its stage and its journeys

The stage list and the mapping from GOV.UK browse topics to stages (STAGES below) are a judgement by the
Data Quality Commons, not a government classification: review and change them here, then run this again.
"""
from __future__ import annotations

import csv
import json
import re
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOVUK = "https://www.gov.uk"
UA = {"User-Agent": "dq-commons-scope-builder/1.0 (open source data quality toolkit)"}

# id, audience, stage name, GOV.UK browse topics (second level) that evidence it, note
STAGES = [
    ("C01", "Person or household", "Having a baby and early years",
     ["childcare-parenting/pregnancy-birth", "births-deaths-marriages/register-offices", "births-deaths-marriages/child-benefit",
      "childcare-parenting/childcare", "childcare-parenting/financial-help-children", "benefits/families"], ""),
    ("C02", "Person or household", "Fostering, adoption and children in care",
     ["childcare-parenting/fostering-adoption-surrogacy", "births-deaths-marriages/child-adoption"], ""),
    ("C03", "Person or household", "Going to school",
     ["education/school-admissions-transport", "education/school-life", "childcare-parenting/schools-education"], ""),
    ("C04", "Person or household", "Young people and leaving care",
     ["justice/young-people"],
     "GOV.UK has no browse topic or step-by-step journey for leaving care: a gap for care leavers, who rely on many services at once."),
    ("C05", "Person or household", "Further and higher education",
     ["education/find-course", "education/student-finance", "education/universities-higher-education"], ""),
    ("C06", "Person or household", "Starting work and working life",
     ["working/finding-job", "working/contract-working-hours", "working/tax-minimum-wage", "working/rights-trade-unions",
      "working/time-off", "working/armed-forces", "benefits/looking-for-work"], ""),
    ("C07", "Person or household", "Learning to drive and owning a vehicle",
     ["driving/learning-to-drive", "driving/driving-licences", "driving/vehicle-tax-mot-insurance", "driving/number-plate",
      "driving/buy-sell-scrap-vehicle", "driving/highway-code-road-safety", "driving/disability-health-condition",
      "driving/vehicle-and-driver-information", "driving/penalty-points-fines-bans", "driving/driving-uk-and-abroad",
      "driving/clean-air-zones-emissions-electric-vehicles", "driving/parking-public-transport-environment"], ""),
    ("C08", "Person or household", "Money, tax, benefits and debt",
     ["tax/income-tax", "tax/national-insurance", "tax/self-assessment", "tax/capital-gains", "tax/dealing-with-hmrc",
      "tax/court-claims-debt-bankruptcy", "benefits/low-income", "benefits/manage-your-benefit"], ""),
    ("C09", "Person or household", "Housing and moving home",
     ["housing-local-services/council-housing-association", "housing-local-services/renting-property",
      "housing-local-services/buying-owning-property", "housing-local-services/council-tax", "housing-local-services/household-energy",
      "housing-local-services/repossessions-evictions", "housing-local-services/recycling-rubbish", "housing-local-services/noise-neighbours",
      "housing-local-services/local-councils", "housing-local-services/streets-roads-pavements-buildings",
      "housing-local-services/safety-environment"], ""),
    ("C10", "Person or household", "Relationships, marriage and separation",
     ["births-deaths-marriages/marriage-divorce", "births-deaths-marriages/register-offices", "childcare-parenting/divorce-separation-legal"], ""),
    ("C11", "Person or household", "Illness, disability and being unable to work",
     ["benefits/unable-to-work", "benefits/disability", "disabilities/benefits", "disabilities/equipment", "disabilities/rights",
      "disabilities/work"], ""),
    ("C12", "Person or household", "Caring for someone",
     ["benefits/help-for-carers", "disabilities/carers"], ""),
    ("C13", "Person or household", "Losing a job", ["working/redundancies-dismissals"], ""),
    ("C14", "Person or household", "Crime, justice and victims",
     ["justice/your-rights-legal-support", "justice/courts-sentencing-tribunals", "justice/reporting-crimes",
      "justice/compensation-victim-support", "justice/penalties-sentences-police", "justice/prisons-probation"], ""),
    ("C15", "Person or household", "Citizenship, voting and civic life",
     ["citizenship/citizenship", "citizenship/voting", "citizenship/government"], ""),
    ("C16", "Person or household", "Coming to and settling in the UK",
     ["visas-immigration/what-you-need-to-do", "visas-immigration/tourist-short-stay-visas", "visas-immigration/work-visas",
      "visas-immigration/student-visas", "visas-immigration/family-visas", "visas-immigration/eu-eea-swiss",
      "visas-immigration/ukrainian-nationals", "visas-immigration/commonwealth-british-nationals-overseas",
      "visas-immigration/settle-in-the-uk", "visas-immigration/asylum", "visas-immigration/immigration-appeals",
      "visas-immigration/arriving-in-the-uk"], ""),
    ("C17", "Person or household", "Travelling and living abroad",
     ["abroad/living-abroad", "abroad/passports", "abroad/travel-abroad"], ""),
    ("C18", "Person or household", "Retirement and later life",
     ["working/state-pension", "working/workplace-personal-pensions", "births-deaths-marriages/lasting-power-attorney"], ""),
    ("C19", "Person or household", "Death and bereavement",
     ["births-deaths-marriages/death", "births-deaths-marriages/register-offices", "benefits/bereavement", "tax/inheritance-tax"], ""),
    ("C20", "Person or household", "Flooding, emergencies and the countryside",
     ["environment-countryside/flooding-extreme-weather", "environment-countryside/coasts", "environment-countryside/countryside",
      "environment-countryside/boats-waterways", "environment-countryside/fishing-hunting", "environment-countryside/treasure-wrecks"], ""),
    ("O01", "Organisation", "Starting up and registering",
     ["business/start-your-business", "business/running-charity", "citizenship/charities-honours"], ""),
    ("O02", "Organisation", "Tax, accounts and returns",
     ["business/business-tax-returns", "tax/vat"], ""),
    ("O03", "Organisation", "Employing people",
     ["business/employ-people", "employing-people/contracts", "employing-people/dismissals-redundancies", "employing-people/health-safety",
      "employing-people/payroll", "employing-people/pensions", "employing-people/recruiting-hiring", "employing-people/time-off",
      "employing-people/trade-unions"], ""),
    ("O04", "Organisation", "Running and complying: licences, safety, waste, land and property",
     ["business/keep-your-business-running", "business/business-waste", "environment-countryside/recycling-waste-management",
      "environment-countryside/farming-land-management", "environment-countryside/wildlife-biodiversity", "housing-local-services/landlords",
      "housing-local-services/planning-permission-regulations-information", "driving/businesses", "driving/drivers-lorries-buses",
      "driving/teaching-people-to-drive", "driving/driving-enforcing-the-law", "driving/manufacture-adapt-vehicle"], ""),
    ("O05", "Organisation", "Operating in a regulated sector",
     ["business/construction-property-management", "business/food-hospitality-retail", "business/commercial-transport-logistics",
      "business/manufacturing-industry", "business/energy-utility-suppliers", "business/professional-financial-services",
      "business/healthcare-life-sciences-social-care", "business/farming-forestry-fishing", "business/media-creative-entertainment",
      "business/childcare-education-providers", "business/space-aerospace", "business/mining-quarrying-extraction"], ""),
    ("O06", "Organisation", "Trading internationally", ["business/buying-selling-outside-great-britain"], ""),
    ("O07", "Organisation", "Growing, innovating and protecting the organisation",
     ["business/grow-your-business", "business/business-innovation-protection-cyber-security"], ""),
    ("O08", "Organisation", "Getting through financial difficulty",
     ["business/business-debt-continuity-options", "tax/court-claims-debt-bankruptcy"], ""),
    ("O09", "Organisation", "Selling, transferring or closing", ["business/sell-transfer-your-business"], ""),
]

# Each GOV.UK step-by-step journey, by its path, to a stage (a judgement: review it)
JOURNEY_STAGE = {
    "/get-childcare": "C01", "/get-undergraduate-student-loan": "C05", "/start-a-job": "C06",
    "/learn-to-drive-a-car": "C07", "/buy-a-vehicle": "C07", "/get-personalised-private-number-plate": "C07",
    "/tell-dvla-changed-address": "C09", "/drive-abroad": "C17",
    "/how-to-claim-universal-credit": "C08", "/challenge-appeal-benefit-decision": "C08",
    "/how-to-claim-new-style-jsa": "C13", "/how-to-claim-new-style-esa": "C11",
    "/get-a-divorce": "C10", "/come-uk-married": "C10", "/apply-marriage-visitor-visa": "C10",
    "/vote-uk-election": "C15", "/plan-for-retirement": "C18", "/when-someone-dies": "C19",
    "/visit-uk-holiday-family-friends": "C16", "/eusettledstatus": "C16", "/study-uk-student-visa": "C16",
    "/visit-uk-research": "C16", "/visit-uk-medical-treatment": "C16", "/apply-short-term-study-visa": "C16",
    "/study-uk-child-student-visa": "C16", "/apply-parent-child-student-visa": "C16", "/bring-your-pet-to-great-britain": "C16",
    "/report-treasure-step-by-step": "C20",
    "/set-up-limited-company": "O01", "/set-up-as-sole-trader": "O01", "/set-up-a-charity": "O01",
    "/apply-for-and-manage-a-gov-uk-domain-name": "O01",
    "/get-ready-to-employ-someone": "O03", "/employ-someone": "O03",
    "/become-car-driving-instructor": "O04", "/mot-lorry-bus-trailer": "O04",
    "/import-goods-into-uk": "O06", "/export-goods": "O06", "/import-customs-declaration": "O06",
    "/export-customs-declaration": "O06", "/transport-goods-from-uk-by-road": "O06", "/visit-uk-business-trip": "O06",
}

# Top 75 services checked by hand where the automatic title match is wrong or weak
# Manual links, each checked by hand against GOV.UK (December 2026). A full https address means the
# service lives off GOV.UK. Optional third item: stages, where GOV.UK gives the page no browse topic.
TOP75_OVERRIDES = {
    1: ("/guidance/using-the-civil-service-jobs-website", "manual: GOV.UK guidance for the Civil Service Jobs website", "C06"),
    2: ("", "staff-facing: no public GOV.UK start page expected"),
    3: ("", "staff-facing: run by the Civil Service pension scheme, not on GOV.UK"),
    6: ("/get-help-export-query", "manual: GOV.UK start page for export queries (its accessibility statement names this service)", "O06"),
    7: ("https://www.great.gov.uk/learn/", "manual: on great.gov.uk, not GOV.UK", "O06"),
    8: ("/kings-awards-for-enterprise", "manual: GOV.UK guide page", "O07"),
    10: ("/find-compare-schools-colleges", "manual: GOV.UK start page", "C03"),
    11: (None, "", "C03"),
    12: ("/apply-for-teacher-training", "manual: GOV.UK start page for the application step of Get into teaching", "C05;C06"),
    13: ("https://nationalcareers.service.gov.uk/", "manual: on its own service.gov.uk site", "C05;C06;C13"),
    16: ("/register-prs-energy-standard-exemption", "manual: GOV.UK start page", "O04"),
    17: ("/guidance/combined-heat-and-power-quality-assurance-chpqa-programme", "manual: GOV.UK guidance page", "O05"),
    21: (None, "", "O06"),
    22: (None, "", "O06"),
    23: (None, "", "O06"),
    26: ("/guidance/register-your-waste-exemptions", "manual: GOV.UK guidance page", "O04"),
    27: ("/get-flood-warnings", "manual: GOV.UK start page", "C20"),
    28: ("/apply-for-photo-id-voter-authority-certificate", "manual: GOV.UK start page", "C15"),
    35: ("", "used by MOT testers: no public GOV.UK start page expected"),
    38: ("/pension-credit", "manual: GOV.UK guide page", "C18"),
    41: ("/access-to-work", "manual: GOV.UK guide page", "C06;C11"),
    45: ("/funeral-payments", "manual: GOV.UK guide page", "C19"),
    51: ("/universal-credit", "manual: GOV.UK guide page for Universal Credit; the service itself is behind sign-in"),
    52: ("/foreign-travel-advice", "manual: GOV.UK travel advice index", "C17"),
    55: ("/claim-tax-refund", "manual: GOV.UK start page", "C08"),
    58: ("/tell-hmrc-change-of-details", "manual: GOV.UK guide page", "C08"),
    60: ("/renew-adult-passport", "manual: GOV.UK guide page", "C17"),
    62: ("/skilled-worker-visa", "manual: GOV.UK guide page (Student visa: /student-visa)", "C05;C16"),
    64: ("/indefinite-leave-to-remain", "manual: GOV.UK guide page", "C16"),
    66: ("/register-birth", "manual: GOV.UK guide page (deaths: /register-a-death)", "C01;C19"),
    67: ("/evisa/view-evisa-get-share-code-prove-immigration-status", "manual: GOV.UK start page", "C16"),
    68: ("/get-copy-military-records-of-service", "manual: GOV.UK guide page", "C19"),
    69: (None, "", "C14;C08"),
    72: ("", "staff-facing: no public GOV.UK start page expected"),
    73: ("", "staff-facing: no public GOV.UK start page expected"),
}

STOP = {"a", "an", "and", "the", "for", "to", "of", "your", "my", "in", "on", "or", "if", "you", "with", "uk", "s"}


def get(path: str, params: dict | None = None) -> dict:
    url = GOVUK + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    return {}


def search(doc_type: str) -> list[dict]:
    fields = ["title", "link", "description", "organisations", "mainstream_browse_pages", "content_store_document_type",
              "public_timestamp"]
    out, start = [], 0
    while True:
        page = get("/api/search.json", {"filter_content_store_document_type": doc_type, "count": 1000, "start": start, "fields": fields})
        out += page.get("results", [])
        start += 1000
        if start >= page.get("total", 0):
            return out


def org_names(item: dict) -> list[str]:
    return sorted({o.get("title", "") for o in item.get("organisations", []) if o.get("title")})


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower().replace("’", "").replace("'", "")) if w not in STOP}


def similarity(a: str, b: str) -> float:
    x, y = words(a), words(b)
    return len(x & y) / len(x | y) if x and y else 0.0


# Service assessment matches checked by hand (December 2026): wrong service, and weak matches confirmed
ASSESSMENT_REJECTED = {3, 6, 15, 45, 48, 65}
ASSESSMENT_CONFIRMED = {24, 27, 44, 53}

REPORT_WORDS = {"alpha", "beta", "live", "assessment", "assessments", "report", "review", "reassessment", "reassessed",
                "discovery", "phase", "stage", "private", "public"}


def latest_assessment(names: list[str], reports: list[dict]) -> tuple[dict | None, str]:
    """The most recent GOV.UK service assessment report whose title matches one of the names."""
    def score(report: dict) -> float:
        title = " ".join(w for w in re.findall(r"[A-Za-z0-9’']+", report["title"]) if w.lower() not in REPORT_WORDS)
        return max(similarity(title, n) for n in names if n)
    scored = [(score(r), r) for r in reports]
    best = max((sc for sc, _ in scored), default=0.0)
    if best < 0.34:
        return None, ""
    near = [r for sc, r in scored if sc >= max(best - 0.1, 0.34)]
    latest = max(near, key=lambda r: r.get("public_timestamp", ""))
    return latest, "match" if best >= 0.5 else "weak match: check"


def write(name: str, header: list[str], rows: list[list]) -> None:
    with open(HERE / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote {name}: {len(rows)} rows")


def main() -> None:
    topic_stage = defaultdict(list)
    for sid, _aud, _name, topics, _note in STAGES:
        for t in topics:
            topic_stage[t].append(sid)
    stage_by_id = {s[0]: s for s in STAGES}

    # 1. Services
    services = search("transaction") + search("local_transaction")
    by_link = {s["link"]: s for s in services}

    # 2. Step-by-step journeys and the services linked from their steps
    journeys = []
    service_journeys = defaultdict(list)
    for j in sorted(search("step_by_step_nav"), key=lambda r: r["title"]):
        item = get("/api/content" + j["link"])
        steps = item.get("details", {}).get("step_by_step_nav", {}).get("steps", [])
        links = set()
        for step in steps:
            for block in step.get("contents", []):
                for c in block.get("contents", []) if block.get("type") == "list" else []:
                    href = c.get("href", "")
                    if href.startswith("/"):
                        links.add(href.split("#")[0].split("?")[0])
        orgs = org_names(j) or sorted({o.get("title", "") for o in item.get("links", {}).get("organisations", [])})
        linked = sorted(link for link in links if link in by_link)
        for link in linked:
            service_journeys[link].append(j["link"])
        journeys.append({"link": j["link"], "title": j["title"].strip(), "orgs": orgs, "steps": len(steps), "services": linked})

    # 3. Top 75: match each to a GOV.UK page, and add what GOV.UK says about it now
    reports = search("service_standard_report")
    with open(HERE / "top-75-services.csv", encoding="utf-8") as f:
        top75 = list(csv.DictReader(f))
    top75_by_link = defaultdict(list)
    for row in top75:
        n = int(row["number"])
        override = TOP75_OVERRIDES.get(n, (None, "", ""))
        manual_stages = override[2] if len(override) > 2 else ""
        if override[0] is not None:
            link, method = override[0], override[1]
        else:
            found = get("/api/search.json", {"q": row["service"], "count": 10,
                                             "fields": ["title", "link", "content_store_document_type", "mainstream_browse_pages"]})
            candidates = [r for r in found.get("results", []) if r.get("link", "").startswith("/") and not r["link"].startswith("/government/")]
            candidates += [s for s in services if similarity(s["title"], row["service"]) >= 0.5]
            best = max(candidates, key=lambda r: similarity(r["title"], row["service"]), default=None)
            score = round(similarity(best["title"], row["service"]), 2) if best else 0.0
            if best and score >= 0.5:
                link, method = best["link"], f"automatic title match ({score}) to '{best['title']}'"
            elif best and score >= 0.25:
                link, method = best["link"], f"weak title match ({score}) to '{best['title']}': check"
            else:
                link, method = "", "no match found on GOV.UK: may be staff-facing or renamed"
        page = by_link.get(link) or {}
        if link.startswith("/") and not page.get("public_timestamp"):
            info = get("/api/search.json", {"filter_link": link, "fields": ["title", "organisations", "public_timestamp",
                                                                          "mainstream_browse_pages"]}).get("results", [])
            page = info[0] if info else {}
        if link.startswith("/") and not page:  # some pages are not in the search index: ask the content API
            try:
                item = get("/api/content" + link)
                page = {"title": item.get("title", ""), "public_timestamp": item.get("public_updated_at", ""),
                        "organisations": item.get("links", {}).get("organisations", [])}
            except OSError:
                page = {}
        if link.startswith("/"):
            row["govuk_page_status"] = "live on GOV.UK" if page else "not found in GOV.UK search: check it still exists"
        else:
            row["govuk_page_status"] = "off GOV.UK" if link else "no public page"
        row["govuk_title_now"] = page.get("title", "").strip()
        row["govuk_organisations_now"] = "; ".join(org_names(page))
        row["govuk_page_updated"] = page.get("public_timestamp", "")[:10]
        report, quality = latest_assessment([row["service"], row["govuk_title_now"]], reports)
        if n in ASSESSMENT_REJECTED:
            report, quality = None, ""
        elif n in ASSESSMENT_CONFIRMED and report:
            quality = "match (checked by hand)"
        row["latest_service_assessment"] = report["title"].strip() if report else ""
        row["latest_service_assessment_url"] = GOVUK + report["link"] if report else ""
        row["latest_service_assessment_date"] = report.get("public_timestamp", "")[:10] if report else ""
        row["assessment_match"] = quality
        stages = sorted({sid for t in page.get("mainstream_browse_pages", []) for sid in topic_stage.get(t, [])})
        if not stages and manual_stages:
            stages = manual_stages.split(";")
            method += "; stages set by hand (GOV.UK gives the page no browse topic)"
        row["service_url"] = (GOVUK + link) if link.startswith("/") else link
        row["match_method"] = method
        row["stages"] = ";".join(stages)
        row["step_by_step_journeys"] = ";".join(service_journeys.get(link, []))
        if link:
            top75_by_link[link].append(row["number"])
    header = ["number", "service", "department_as_listed", "department_now", "service_url", "match_method",
              "govuk_page_status", "govuk_title_now", "govuk_organisations_now", "govuk_page_updated",
              "latest_service_assessment", "latest_service_assessment_url", "latest_service_assessment_date",
              "assessment_match", "stages", "step_by_step_journeys", "source_of_list", "data_assets_known", "notes"]
    write("top-75-services.csv", header, [[r.get(h, "") for h in header] for r in top75])

    # 4. All services, with their stages
    rows, stage_services, stage_orgs = [], defaultdict(list), defaultdict(set)
    for s in sorted(services, key=lambda r: r["title"]):
        stages = sorted({sid for t in s.get("mainstream_browse_pages", []) for sid in topic_stage.get(t, [])})
        for sid in stages:
            stage_services[sid].append(s["link"])
            stage_orgs[sid].update(org_names(s))
        audience = sorted({stage_by_id[sid][1] for sid in stages})
        local = s.get("content_store_document_type") == "local_transaction"
        orgs = "; ".join(org_names(s)) or ("local councils" if local else "")
        rows.append([s["title"], GOVUK + s["link"], s.get("content_store_document_type", ""), orgs, "; ".join(audience), ";".join(stages), ";".join(s.get("mainstream_browse_pages", [])),
                     ";".join(top75_by_link.get(s["link"], [])), ";".join(service_journeys.get(s["link"], []))])
    write("govuk-services.csv", ["service", "url", "type", "organisations", "audience", "stages", "govuk_browse_topics",
                                 "top_75_numbers", "step_by_step_journeys"], rows)

    # 5. Journeys
    for j in journeys:
        stage_orgs[JOURNEY_STAGE.get(j["link"], "")].update(j["orgs"])
    write("whole-of-government-journeys.csv",
          ["journey", "url", "audience", "stage", "organisations", "number_of_organisations", "crosses_organisations", "steps",
           "services_linked", "top_75_numbers", "source"],
          [[j["title"], GOVUK + j["link"], stage_by_id.get(JOURNEY_STAGE.get(j["link"], ""), ("", "unclassified"))[1],
            JOURNEY_STAGE.get(j["link"], ""), "; ".join(j["orgs"]), len(j["orgs"]), "yes" if len(j["orgs"]) > 1 else "no", j["steps"],
            ";".join(j["services"]), ";".join(sorted({n for link in j["services"] for n in top75_by_link.get(link, [])}, key=int)),
            "GOV.UK step-by-step journey"] for j in journeys])

    # 6. Life events and organisation lifecycle stages
    out = []
    for sid, audience, name, topics, note in STAGES:
        links = stage_services.get(sid, [])
        jlist = [j for j in journeys if JOURNEY_STAGE.get(j["link"]) == sid]
        orgs = sorted(o for o in stage_orgs.get(sid, set()) if o)
        t75 = sorted({n for link in links for n in top75_by_link.get(link, [])} |
                     {r["number"] for r in top75 if sid in r["stages"].split(";")}, key=int)
        out.append([sid, audience, name, len(links), len(orgs), "yes" if len(orgs) > 1 else "no", "; ".join(orgs),
                    "; ".join(j["title"] for j in jlist), ";".join(t75), ";".join(topics), note])
    write("life-events-and-lifecycles.csv",
          ["stage_id", "audience", "stage", "number_of_services", "number_of_organisations", "crosses_organisations",
           "organisations", "step_by_step_journeys", "top_75_numbers", "govuk_browse_topics", "note"], out)


if __name__ == "__main__":
    main()
