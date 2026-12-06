#!/usr/bin/env python3
"""Build the critical data asset catalogue for the UK public sector.

Run from the repository root, after catalogue/harvest.py has downloaded the sources:

  python catalogue/harvest.py          # about 3 minutes; no key needed
  python catalogue/build_catalogue.py  # a few seconds

It reads
  catalogue/.cache/*.json                     GOV.UK organisations, data.gov.uk publishers and datasets
  managed-agents/scope/*.csv                  top 75 services, GOV.UK services, journeys and life events
  catalogue/reference/local-authorities.csv   every council in the UK (ONS codes)
  catalogue/reference/local-authority-asset-types.yaml   the critical data asset types councils hold

and writes catalogue/data/ (see catalogue/README.md for every column).

Every critical data asset here is a CANDIDATE, inferred from public evidence. Only the owning organisation can
designate a critical data asset, under "Identify and record critical data assets" (GDS, April 2026). Nothing here
holds personal data: data.gov.uk contact fields are never downloaded, and dataset descriptions are used only to
classify and are not written out.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

import sys

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from dqkit import cdareturn, weaver  # noqa: E402  the Commons' own CDA return layout and metadata profile check
CAT = ROOT / "catalogue"
CACHE = CAT / ".cache"
OUT = CAT / "data"
SCOPE = ROOT / "managed-agents" / "scope"
BASE_IRI = "https://cyberdudeuk.github.io/dq-commons/catalogue/"
GUIDANCE = ("https://www.gov.uk/government/publications/identify-and-record-critical-data-assets/"
            "identifying-and-recording-critical-data-assets")
STATUS = "candidate (inferred): not designated"

# The seven purposes in the guidance, word for word where short.
PURPOSES = {
    "P1": ("Public service delivery",
           "Data that supports an important public-facing service for an individual, household or business: "
           "education, training and skills; taxation; working age, disability or health welfare benefits; state "
           "pensions; justice; environment; business and industry; transport; ownership of land and property."),
    "P2": ("Legislative, legal or contractual requirement",
           "Data that fulfils the conditions of specific legislation or a contract."),
    "P3": ("Defence, national security and resilience",
           "Data that supports the delivery of a security, defence or intelligence purpose or process."),
    "P4": ("Policy development and evaluation", "Data required for forming policies, evaluating policies and research."),
    "P5": ("Official statistics",
           "Data required to produce official statistics. Designate the administrative data, surveys, censuses and "
           "other sources, not the statistics themselves."),
    "P6": ("Public interest", "Data of public interest, for example for transparency and public accountability."),
    "P7": ("Fraud and error", "Data that supports the detection of fraud and error."),
}

# Words that suggest each purpose, matched against a dataset's title and tags. A judgement: change and re-run.
PURPOSE_WORDS = {
    "P1": r"school|pupil|education|skills|apprentic|training|\btax(es|ation|payers?)?\b|hmrc|\bvat\b|benefit|welfare|universal credit|"
          r"pension|justice|court|prison|probation|crime|police|policing|environment|waste|water quality|"
          r"business|compan(y|ies)|industry|transport|\broads?\b|traffic|\brail|\bbus\b|vehicle|driv(er|ing)|"
          r"land registry|property|housing|planning|health|nhs|social care|patient|hospital|childcare",
    "P2": r"register\b|registers|licen[cs]e[sd]? (register|holders|applications)|statutory|regulat|compliance|"
          r"legislation|contracts?\b|procurement|tender|permit|consent|inspection|enforcement|transparency code",
    "P3": r"defen[cs]e|military|armed forces|security|resilien|emergenc|flood|cyber|border|immigration|terror|"
          r"civil contingenc|critical (national )?infrastructure|health protection|pandemic|outbreak|nuclear|"
          r"coastguard|weather warning|hazard",
    "P4": r"research|survey|evaluation|impact|modell?ing|projection|forecast|indicator|monitoring|evidence|"
          r"analysis|pilot|trial|census",
    "P5": r"statistic|census|national statistics|official statistics",
    "P6": r"spend|spending|expenditure|transparency|salar(y|ies)|gender pay|accounts\b|budget|performance|"
          r"accountab|meetings|gifts|hospitality|organogram|organisation chart|freedom of information|complaints",
    "P7": r"fraud|\berror|\bdebt|overpayment|sanction|money laundering|insolvenc|bankrupt|disqualif|"
          r"national fraud initiative",
}
REFERENCE_WORDS = (r"boundar|postcode|\baddress|uprn|usrn|gazetteer|code ?list|lookup|look-up|classification|"
                   r"directory|land cover|elevation|terrain|geograph|administrative area|\bwards?\b|lsoa|msoa|"
                   r"output area|register of")
NATIONAL_WORDS = r"united kingdom|\buk\b|great britain|england|wales|scotland|northern ireland|national"
OPEN_LICENCES = {"uk-ogl", "ogl-uk-3.0", "ogl-uk-2.0", "cc-by", "cc-by-sa", "cc-zero", "odc-by", "odc-pddl",
                 "odc-odbl", "other-pd", "other-at", "other-open"}

# Open licences named in free text, as harvested records state them ("Open Government Licence", "CC BY 4.0").
OPEN_LICENCE_WORDS = re.compile(r"open government licen[cs]e|\bogl\b|creative commons attribution|\bcc[- ]by\b|"
                                r"\bcc0\b|public domain|open data commons", re.I)
LICENCE_MAX = 200  # characters of a free-text licence kept


EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?:\+44\s?|\b0)\d{3,4}[ -]?\d{3}[ -]?\d{3,4}\b")


def licence_text(value) -> str:
    """The "licence" extra as plain text: a JSON list is decoded and joined, blanks and '[]' are not recorded.
    Free-text licences sometimes name a contact; email addresses and phone numbers are removed on arrival
    (D-CAT-03: caught by the catalogue's no-personal-data test)."""
    text = "; ".join(coverage_values(value))
    text = PHONE.sub("[contact removed]", EMAIL.sub("[contact removed]", text))
    return text[:LICENCE_MAX].strip()


def is_open_licence(lic: str) -> bool:
    return lic.lower() in OPEN_LICENCES or bool(OPEN_LICENCE_WORDS.search(lic or ""))


# GOV.UK organisation types and what the guidance asks of them.
MANDATORY_DEPT = {"Ministerial department", "Non-ministerial department"}
MANDATORY_ALB = {"Executive agency", "Executive non-departmental public body", "Advisory non-departmental public body",
                 "Tribunal", "Executive office", "Special health authority", "Independent monitoring body",
                 "Ad-hoc advisory group"}
DGU_CATEGORY_APPLIES = {
    "ministerial-department": "mandatory (department)", "non-ministerial-department": "mandatory (department)",
    "executive-agency": "mandatory (arm's-length body)", "executive-ndpb": "mandatory (arm's-length body)",
    "advisory-ndpb": "mandatory (arm's-length body)", "tribunal-ndpb": "mandatory (arm's-length body)",
    "alb": "mandatory (arm's-length body)", "executive-office": "mandatory (arm's-length body)",
    "gov-corporation": "optional (public corporation)", "devolved": "own approach (devolved)",
    "local-council": "not required: alignment encouraged (local authority)",
    "nhs": "check: NHS body (health data has its own governance)", "sub-organisation": "covered through its parent",
    "charity-ngo": "not in scope (not a public body)", "private": "not in scope (not a public body)",
}
TIER_WORDS = {"single": "unitary or single-tier council", "lower": "district council", "upper": "county council",
              "ni-district": "Northern Ireland district council", "strategic": "combined or strategic authority"}
# data.gov.uk publishers whose council was abolished or renamed, and the council(s) that took over (ONS codes).
# Their datasets are counted with the successor and flagged, because their owner no longer exists.
SUCCESSORS = {
    "allerdale-borough-council": "E06000063", "carlisle-city-council": "E06000063", "copeland-borough-council": "E06000063",
    "barrow-borough-council": "E06000064", "eden-district-council": "E06000064", "south-lakeland-district-council": "E06000064",
    "cumbria-county-council": "E06000063;E06000064",
    "craven-district-council": "E06000065", "hambleton-district-council": "E06000065", "harrogate-borough-council": "E06000065",
    "ryedale-district-council": "E06000065", "scarborough-borough-council": "E06000065",
    "mendip-district-council": "E06000066", "sedgemoor-district-council": "E06000066",
    "south-somerset-district-council": "E06000066", "west-somerset-district-council": "E06000066",
    "corby-borough-council": "E06000061", "kettering-borough-council": "E06000061", "wellingborough-borough-council": "E06000061",
    "daventry-district-council": "E06000062", "northampton-borough-council": "E06000062",
    "south-northamptonshire-council": "E06000062",
    "borough-of-poole": "E06000058", "bournemouth-borough-council": "E06000058", "christchurch-borough-council": "E06000058",
    "east-dorset-district-council": "E06000059", "purbeck-district-council": "E06000059", "west-dorset-district-council": "E06000059",
    "weymouth-and-portland-borough-council": "E06000059",
    "forest-heath-district-council": "E07000245", "st-edmundsbury-borough-council": "E07000245",
    "suffolk-coastal-district-council": "E07000244",
}
# Same council, different name on data.gov.uk (renamed, reordered or a partnership the council hosts).
PUBLISHER_ALIASES = {
    "shepway-district-council": "E07000112", "swansea-city-council": "W06000011",
    "rhondda-cynon-taff-county-borough-council": "W06000016", "southwark-london-borough-council": "E09000028",
    "greater-london-authority": "E61000001", "cambridgeshire-insight": "E10000003",
}
MONTHS = r"january|february|march|april|may|june|july|august|september|october|november|december|" \
         r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"


def norm(s: str) -> str:
    s = (s or "").lower().replace("&", "and")
    s = re.sub(r"\b(the|council|of|city|county|borough|district|metropolitan|royal|corporation|mbc|uk|hm)\b", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def cache(name: str) -> tuple[str, list[dict]]:
    d = json.loads((CACHE / f"{name}.json").read_text(encoding="utf-8"))
    return d["fetched"], d["rows"]


def split(v: str) -> list[str]:
    return [x.strip() for x in re.split(r";", v or "") if x.strip()]


def series_key(title: str) -> str:
    t = (title or "").lower()
    t = re.sub(rf"\b({MONTHS})\b", " ", t)
    t = re.sub(r"\b(q[1-4]|quarter \d|week \d+|financial year|fy|to|and)\b", " ", t)
    t = re.sub(r"\d+", " ", t)
    t = re.sub(r"[^a-z]+", " ", t)
    return " ".join(t.split())


def purposes_for(text: str) -> list[str]:
    return [p for p, rx in PURPOSE_WORDS.items() if re.search(rx, text)]


def coverage_values(value) -> list[str]:
    """The non-blank values of a coverage field. Through the search index these arrive as text that may itself be
    a JSON list ('[]', '["2013-12-31"]'); harvested records may also hold real lists or numbers (D-dgu-1).
    '[]' is not recorded: counting it as filled in was this harvest's defect D-CAT-02."""
    if value is None:
        return []
    if isinstance(value, str):
        v = value.strip()
        if v.startswith("["):
            try:
                value = json.loads(v)
            except ValueError:
                return [v]
        else:
            return [v] if v else []
    if isinstance(value, list):
        return [str(i).strip() for i in value if i is not None and str(i).strip()]
    return [str(value)]


def as_date(value) -> str:
    """A catalogue date as YYYY-MM-DD, or "" when it is missing or not a full date (a bare year is not a date)."""
    vals = coverage_values(value)
    if not vals:
        return ""
    v = vals[0][:10]
    try:
        datetime.fromisoformat(v)
    except ValueError:
        return ""
    return v


def months_since(iso, today: date) -> int:
    v = as_date(iso)
    if not v:
        return 999
    try:
        d = datetime.fromisoformat(v).date()
    except ValueError:
        return 999
    return (today.year - d.year) * 12 + today.month - d.month


def load_types() -> list[dict]:
    """The council asset types. YAML reads yes and no as true and false: turn them back into words."""
    raw = yaml.safe_load((CAT / "reference" / "local-authority-asset-types.yaml").read_text(encoding="utf-8"))["types"]
    word = {True: "yes", False: "no"}
    return [{k: word.get(v, v) if isinstance(v, bool) else v for k, v in t.items()} for t in raw]


METADATA_GUIDANCE = ("https://www.gov.uk/government/publications/record-metadata-to-describe-critical-data-assets/"
                     "recording-metadata-to-describe-critical-data-assets")
UK_CDA_MUST = next(p[3] for p in weaver.PROFILES if p[0] == "uk-cda")
PLAIN = {"dct:title": "title", "dct:description": "description", "dct:publisher": "owner organisation",
         "dct:issued": "date issued", "dqc:expires": "review or expiry date", "dct:isReplacedBy": "what replaces it",
         "dct:temporal": "time period covered", "dct:conformsTo": "standard it follows", "dct:accessRights": "access rights",
         "dqc:securityClassification": "security classification", "dct:license": "licence"}


def metadata_check(c: dict, issued: str = "", covers_to: str = "") -> tuple[str, str]:
    """Run the Weaver's uk-cda profile on what public evidence already says about a candidate.

    Returns ("n of 11", the properties the owner still has to supply). Nothing is guessed: a property only counts
    when the public record holds it."""
    rec = weaver.empty()
    rec.update({"title": c["title"], "identifier": c["asset_id"], "publisher": c["owner"],
                "description": c["note"] if c["source"] == "council statutory data" else "",
                "landing_page": c["evidence_url"], "theme": [PURPOSES[p][0] for p in c["purposes"].split(";") if p],
                "issued": issued, "temporal": f"../{covers_to}" if covers_to else ""})
    lic = c.get("licence") or ""
    if lic and lic != "not recorded":
        rec["licence"] = lic
    if c["source"] == "data.gov.uk":
        rec["access_rights"] = "Open"
    chk = weaver.check_profile(weaver.to_dcat(rec), UK_CDA_MUST, [])
    missing = [PLAIN.get(x["property"], x["property"]) for x in chk["properties"] if x["status"] == "missing"]
    return f"{chk['must_met']} of {chk['must_total']}", "; ".join(missing)


# ---------------------------------------------------------------------------------------------------------------
def build() -> dict:
    OUT.mkdir(exist_ok=True)
    today = datetime.now(timezone.utc).date()
    f_orgs, govuk = cache("govuk-organisations")
    f_pubs, pubs = cache("datagovuk-publishers")
    f_ds, datasets = cache("datagovuk-datasets")
    las = read_csv(CAT / "reference" / "local-authorities.csv")
    types = load_types()
    top75 = read_csv(SCOPE / "top-75-services.csv")
    services = read_csv(SCOPE / "govuk-services.csv")
    journeys = read_csv(SCOPE / "whole-of-government-journeys.csv")
    stages = {r["stage_id"]: r["stage"] for r in read_csv(SCOPE / "life-events-and-lifecycles.csv")}

    # --- Organisations --------------------------------------------------------------------------------------
    orgs: dict[str, dict] = {}
    by_title: dict[str, str] = {}
    devolved = {o["slug"] for o in govuk if o["format"] == "Devolved government"}

    def applies_govuk(o: dict) -> str:
        if o["govuk_status"] == "closed":
            return "closed"
        if o["slug"] in devolved or set(o["parents"]) & devolved:
            return "own approach (devolved)"
        if o["format"] in MANDATORY_DEPT:
            return "mandatory (department)"
        if o["format"] in MANDATORY_ALB:
            return "mandatory (arm's-length body)"
        if o["format"] == "Public corporation":
            return "optional (public corporation)"
        if o["format"] == "Sub organisation":
            return "covered through its parent"
        return "check: confirm whether it is an arm's-length body"

    for o in govuk:
        oid = f"govuk:{o['slug']}"
        orgs[oid] = {
            "org_id": oid, "name": o["title"], "abbreviation": o.get("abbreviation") or "",
            "organisation_type": o["format"], "status": o["govuk_status"] or "",
            "nation": "", "tier": "", "parents": ";".join(f"govuk:{p}" for p in o["parents"]),
            "superseded_by": ";".join(f"govuk:{p}" for p in o["superseded_by"]),
            "govuk_slug": o["slug"], "govuk_url": o["web_url"] or "", "gss_code": "",
            "register_id": f"government-organisation:{o['analytics_identifier']}" if o.get("analytics_identifier") else "",
            "org_id_scheme_id": "", "wikidata": "", "datagovuk_publisher": "", "datagovuk_category": "",
            "cda_applicability": applies_govuk(o), "_reasons": set(),
        }
        by_title.setdefault(norm(o["title"]), oid)
    for la in las:
        oid = f"gss:{la['gss_code']}"
        reg = la["register_id"]
        orgs[oid] = {
            "org_id": oid, "name": la["council_name"] or la["area_name"], "abbreviation": "",
            "organisation_type": la["council_type"], "status": "live", "nation": la["nation"], "tier": la["tier"],
            "parents": "", "superseded_by": "", "govuk_slug": "", "govuk_url": "", "gss_code": la["gss_code"],
            "register_id": reg, "wikidata": la["wikidata"],
            "org_id_scheme_id": f"GB-LAE-{reg.split(':', 1)[1]}" if reg.startswith("local-authority:") and
            la["nation"] == "England" and la["tier"] != "strategic" else "",
            "datagovuk_publisher": "", "datagovuk_category": "",
            "cda_applicability": "not required: alignment encouraged (local authority)", "_reasons": {"local authority"},
        }
    la_by_norm: dict[str, str] = {}
    for la in las:
        for n in {norm(la["council_name"]), norm(la["area_name"])} - {""}:
            la_by_norm.setdefault(n, f"gss:{la['gss_code']}")

    # data.gov.uk publishers to organisations
    pub_to_org: dict[str, str] = {}
    for p in pubs:
        oid = None
        former = p["name"] in SUCCESSORS
        if p["name"] in SUCCESSORS or p["name"] in PUBLISHER_ALIASES:
            oid = "gss:" + (SUCCESSORS.get(p["name"]) or PUBLISHER_ALIASES[p["name"]]).split(";")[0]
        elif p.get("category") == "local-council":
            oid = la_by_norm.get(norm(p["title"]))
        if not oid and f"govuk:{p['name']}" in orgs:
            oid = f"govuk:{p['name']}"
        if not oid:
            oid = by_title.get(norm(p["title"])) or (la_by_norm.get(norm(p["title"])) if p.get("category") in ("", None, "other") else None)
        if not oid:
            oid = f"datagovuk:{p['name']}"
            orgs[oid] = {
                "org_id": oid, "name": p["title"], "abbreviation": p.get("abbreviation") or "",
                "organisation_type": p.get("category") or "unknown", "status": "live" if p.get("state") == "active" else p.get("state") or "",
                "nation": "", "tier": "", "parents": "", "superseded_by": "", "govuk_slug": "", "govuk_url": "",
                "gss_code": "", "register_id": "", "org_id_scheme_id": "", "wikidata": "",
                "datagovuk_publisher": "", "datagovuk_category": "",
                "cda_applicability": DGU_CATEGORY_APPLIES.get(p.get("category") or "", "check: type not recorded on data.gov.uk"),
                "_reasons": set(),
            }
        o = orgs[oid]
        label = f"{p['name']} (former council)" if former else p["name"]
        o["datagovuk_publisher"] = ";".join(filter(None, [o["datagovuk_publisher"], label]))
        o["datagovuk_category"] = o["datagovuk_category"] or (p.get("category") or "")
        pub_to_org[p["name"]] = oid

    by_abbr = {(o.get("abbreviation") or "").lower(): f"govuk:{o['slug']}" for o in govuk
               if o.get("abbreviation") and o["govuk_status"] != "closed"}

    def org_for_names(names: list[str]) -> list[str]:
        out = []
        for n in names:
            bare = re.sub(r"\s*\(([^)]*)\)", "", n)
            abbr = (re.search(r"\(([^)]*)\)", n) or [None, ""])[1].lower()
            oid = (by_title.get(norm(n)) or by_title.get(norm(bare)) or la_by_norm.get(norm(n))
                   or by_abbr.get(abbr) or by_abbr.get(n.strip().lower()))
            if oid and oid not in out:
                out.append(oid)
        return out

    # --- Services and journeys ------------------------------------------------------------------------------
    journey_orgs: dict[str, set] = defaultdict(set)
    cross_org_journeys = set()
    for j in journeys:
        ids = org_for_names(split(j["organisations"]))
        for oid in ids:
            journey_orgs[oid].add(j["journey"])
            orgs[oid]["_reasons"].add("step-by-step journey")
        if j["crosses_organisations"] == "yes":
            cross_org_journeys.add(j["journey"])
    top75_orgs: dict[str, set] = defaultdict(set)
    for t in top75:
        for oid in org_for_names(split(t["department_now"]) + split(t["govuk_organisations_now"])):
            top75_orgs[oid].add(t["number"])
            orgs[oid]["_reasons"].add("top 75 service")
    service_orgs: dict[str, int] = Counter()
    for s in services:
        for oid in org_for_names(split(s["organisations"])):
            service_orgs[oid] += 1
            orgs[oid]["_reasons"].add("GOV.UK service")

    # --- data.gov.uk datasets -------------------------------------------------------------------------------
    pub_stats: dict[str, Counter] = defaultdict(Counter)
    series: dict[tuple, list] = defaultdict(list)
    ds_rows = []
    for d in datasets:
        oid = pub_to_org.get(d["organization"] or "", f"datagovuk:{d['organization']}" if d["organization"] else "")
        tags = d.get("tags") or []
        text = " ".join([d.get("title") or "", " ".join(tags)]).lower()
        notes = (d.get("notes") or "").lower()
        purp = purposes_for(text)
        if "P5" not in purp and re.search(r"(national|official) statistics", notes):
            purp.append("P5")
        # Harvested records keep their licence in the "licence" extra, not license_id (the Power BI model's CDA-3 rule).
        lic = (d.get("license_id") or "").strip() or licence_text(d.get("licence"))
        # data.gov.uk re-touches thousands of records on single days, so "last modified" does not show that the data
        # is current. Recency is judged by when the dataset was created or the latest period it covers.
        age = min(months_since(d.get("metadata_created"), today), months_since(d.get("temporal_coverage-to"), today))
        ref = bool(re.search(REFERENCE_WORDS, text))
        nat = bool(re.search(NATIONAL_WORDS, text))
        key = (oid, series_key(d.get("title")))
        series[key].append(d["name"])
        st = pub_stats[oid]
        st["datasets"] += 1
        st["former_owner"] += 1 if (d["organization"] or "") in SUCCESSORS else 0
        st["no_licence"] += 0 if lic else 1
        st["open_licence"] += 1 if is_open_licence(lic) else 0
        st["updated_24m"] += 1 if age <= 24 else 0
        st["no_resources"] += 1 if not d.get("num_resources") else 0
        ds_rows.append({
            "dataset": d["name"], "title": d.get("title") or "", "publisher": d["organization"] or "", "org_id": oid,
            "licence": lic or "not recorded", "open_licence": "yes" if is_open_licence(lic) else ("unknown" if not lic else "no"),
            "created": (d.get("metadata_created") or "")[:10], "modified": (d.get("metadata_modified") or "")[:10],
            "covers_from": as_date(d.get("temporal_coverage-from")),
            "covers_to": as_date(d.get("temporal_coverage-to")), "current": "yes" if age <= 24 else "no",
            "coverage_recorded": "yes" if any(coverage_values(d.get(f)) for f in
                                              ("temporal_coverage-from", "temporal_coverage-to")) else "no",
            "update_frequency": next((v.strip() for v in (d.get("frequency-of-update"), d.get("update_frequency"))
                                      if isinstance(v, str) and v.strip()), ""),
            "bounding_box": "yes" if str(d.get("bbox-west-long") or "").strip() not in ("", "[]") else "no",
            "description_100_plus": "yes" if len((d.get("notes") or "").strip()) >= 100 else "no",
            "resources": d.get("num_resources") or 0, "formats": ";".join(d.get("res_format") or []),
            "owner_status": "former council: owner abolished" if (d["organization"] or "") in SUCCESSORS else "",
            "spatial_metadata": "yes" if (d.get("UKLP") or "").lower() == "true" else "no",
            "purposes": ";".join(purp), "reference_data": "yes" if ref else "no", "national": "yes" if nat else "no",
            "series_key": key[1], "url": f"https://www.data.gov.uk/dataset/{d['name']}",
            "_age": age, "_text": text,
        })
    for oid in pub_stats:
        if oid in orgs:
            orgs[oid]["_reasons"].add("data.gov.uk publisher")

    # Score each series (a group of releases of the same data) as a candidate critical data asset.
    by_name = {r["dataset"]: r for r in ds_rows}
    candidates = []
    for (oid, _key), names in series.items():
        rows = [by_name[n] for n in names]
        latest = max(rows, key=lambda r: r["modified"])
        purp = sorted({p for r in rows for p in r["purposes"].split(";") if p})
        if not purp:
            for r in rows:
                r["candidate"] = "no"
            continue
        o = orgs.get(oid, {})
        applies = o.get("cda_applicability", "")
        found: list[tuple[str, int]] = []  # (signal, points)
        add = found.append
        add((f"supports {len(purp)} purpose{'s' if len(purp) > 1 else ''}", 1 + min(len(purp) - 1, 2)))
        if any(r["reference_data"] == "yes" for r in rows):
            add(("reference data others build on", 2))
        if top75_orgs.get(oid):
            add(("owner runs a top 75 service", 2))
        elif journey_orgs.get(oid):
            add(("owner is part of a GOV.UK journey", 1))
        if any(r["national"] == "yes" for r in rows):
            add(("national coverage", 1))
        if latest["_age"] <= 24:
            add(("new or current (created, or covering, the last 2 years)", 1))
        if len(rows) >= 6:
            add((f"regular releases ({len(rows)})", 1))
        if applies.startswith("mandatory"):
            add(("owner must follow the guidance", 1))
        signals = [label for label, _ in found]
        score = sum(pts for _, pts in found)
        level = "strong candidate" if score >= 7 else "candidate" if score >= 5 else "not flagged"
        for r in rows:
            r["candidate"] = level
        if level == "not flagged":
            continue
        title = latest["title"] if len(rows) == 1 else f"{latest['title']} (series of {len(rows)})"
        candidates.append({
            "asset_id": f"DGU-{latest['dataset']}"[:120], "title": title, "owner": o.get("name", oid), "owner_org_id": oid,
            "source": "data.gov.uk", "priority": "top 75 owner" if top75_orgs.get(oid) else
            ("journey owner" if journey_orgs.get(oid) else "published data"),
            "purposes": ";".join(purp), "level": level, "score": score, "signals": "; ".join(signals),
            "shared_evidence": "publicly available (open data on data.gov.uk)",
            "note": "Official statistics: designate the source data behind them, not the statistics." if purp == ["P5"] or
            (("P5" in purp) and "statistic" in latest["_text"]) else "",
            "evidence_url": latest["url"], "linked_services": "", "linked_journeys": "", "life_events": "",
            "personal_data": "unknown", "people_at_risk": "", "licence": latest["licence"], "releases": len(rows),
            "last_updated": latest["modified"], "status": STATUS,
            "_issued": latest["created"], "_covers_to": latest["covers_to"],
        })

    # --- Candidate assets from services and journeys --------------------------------------------------------
    t75_by_url = {t["service_url"]: t for t in top75 if t["service_url"]}
    svc_candidates = []
    def service_purposes(name: str) -> list[str]:
        n = name.lower()
        p = ["P1"]
        if re.search(r"tax|benefit|credit|pension|allowance|payment|grant|loan|support", n):
            p.append("P7")
        if re.search(r"licen[cs]e|register|registration|permit|certificate|approval|notify|report", n):
            p.append("P2")
        if re.search(r"passport|visa|border|immigration|security|vetting|firearm|biometric|eta\b|evisa", n):
            p.append("P3")
        return p
    for t in top75:
        owners = org_for_names(split(t["department_now"]))
        js = split(t["step_by_step_journeys"])
        svc_candidates.append({
            "asset_id": f"T75-{int(t['number']):02d}", "title": f"{t['service']}: service and case records",
            "owner": t["department_now"], "owner_org_id": ";".join(owners), "source": "top 75 service",
            "priority": "top 75 (prioritised by the guidance)", "purposes": ";".join(service_purposes(t["service"])),
            "level": "strong candidate", "score": "", "signals": "a top 75 service; the guidance says to prioritise these",
            "shared_evidence": "shared across organisations on a GOV.UK journey" if set(js) & cross_org_journeys else
            "check the data sharing register",
            "note": t["match_method"] if not t["service_url"] else "",
            "evidence_url": t["service_url"] or t["source_of_list"], "linked_services": t["service"],
            "linked_journeys": ";".join(js), "life_events": ";".join(f"{s} {stages.get(s, '')}".strip() for s in split(t["stages"])),
            "personal_data": "likely", "people_at_risk": "", "licence": "", "releases": "",
            "last_updated": t["govuk_page_updated"], "status": STATUS,
        })
    for s in services:
        if s["type"] != "transaction" or s["url"] in t75_by_url:
            continue
        js = split(s["step_by_step_journeys"])
        owners = org_for_names(split(s["organisations"]))
        slug = s["url"].rstrip("/").rsplit("/", 1)[-1]
        svc_candidates.append({
            "asset_id": f"SVC-{slug}"[:120], "title": f"{s['service']}: service and case records",
            "owner": s["organisations"], "owner_org_id": ";".join(owners), "source": "GOV.UK service",
            "priority": "GOV.UK journey" if js else "GOV.UK service", "purposes": ";".join(service_purposes(s["service"])),
            "level": "candidate", "score": "", "signals": "a GOV.UK service" + ("; part of a step-by-step journey" if js else ""),
            "shared_evidence": "shared across organisations on a GOV.UK journey" if set(js) & cross_org_journeys else
            "check the data sharing register",
            "note": "" if owners else "GOV.UK lists no organisation for this service: a gap in GOV.UK's tagging.",
            "evidence_url": s["url"], "linked_services": s["service"], "linked_journeys": ";".join(js),
            "life_events": ";".join(f"{x} {stages.get(x, '')}".strip() for x in split(s["stages"])),
            "personal_data": "likely", "people_at_risk": "", "licence": "", "releases": "", "last_updated": "",
            "status": STATUS,
        })

    # --- Councils: expected asset types and what data.gov.uk shows -----------------------------------------
    council_services = [s for s in services if s["type"] == "local_transaction"]
    la_datasets: dict[str, list] = defaultdict(list)
    for r in ds_rows:
        if r["org_id"].startswith("gss:"):
            la_datasets[r["org_id"]].append(r)
    gap_rows, la_summary = [], []
    type_counts: dict[str, Counter] = defaultdict(Counter)
    for la in las:
        oid = f"gss:{la['gss_code']}"
        mine = la_datasets.get(oid, [])
        expected = found = 0
        missing = []
        for t in types:
            if la["tier"] not in t["tiers"] or la["nation"] not in t["nations"]:
                continue
            expected += 1
            rx = "|".join(re.escape(k.lower()) for k in t["datagovuk_keywords"])
            hits = [r for r in mine if re.search(rx, r["_text"])]
            found += 1 if hits else 0
            if not hits:
                missing.append(t["id"])
            type_counts[t["id"]]["expected"] += 1
            type_counts[t["id"]]["found"] += 1 if hits else 0
            if t["open"] == "yes":
                gap = "found on data.gov.uk" if hits else "gap: expected as open data, not found on data.gov.uk"
            elif t["open"] in ("aggregate", "partly"):
                gap = "statistics found on data.gov.uk" if hits else "gap: no catalogue record (statistics may be published elsewhere)"
            else:
                gap = "related data found on data.gov.uk" if hits else "gap: no catalogue record (never open: record its metadata only)"
            gap_rows.append({
                "gss_code": la["gss_code"], "authority": orgs[oid]["name"], "council_type": la["council_type"],
                "nation": la["nation"], "asset_type_id": t["id"], "asset_type": t["name"],
                "purposes": ";".join(t["purposes"]), "shared_with": ";".join(f"govuk:{x}" for x in t["shared_with"]),
                "route": t["route"], "personal_data": t["personal_data"], "people_at_risk": t["people_at_risk"],
                "open_expected": t["open"], "datagovuk_matches": len(hits),
                "example": hits[0]["url"] if hits else "", "status": gap, "source": t["source"],
            })
        la_summary.append({
            "gss_code": la["gss_code"], "authority": orgs[oid]["name"], "council_type": la["council_type"],
            "tier": la["tier"], "nation": la["nation"], "register_id": la["register_id"],
            "datagovuk_publisher": orgs[oid]["datagovuk_publisher"], "datagovuk_datasets": len(mine),
            "asset_types_expected": expected, "asset_types_found": found, "asset_types_missing": len(missing),
            "coverage_pct": round(100 * found / expected) if expected else "",
            "missing": ";".join(missing),
        })
    for t in types:
        tc = type_counts[t["id"]]
        svc = [s["service"] for s in council_services
               if any(k.lower() in s["service"].lower() for k in t.get("service_keywords", []))]
        svc_candidates.append({
            "asset_id": f"LA-{t['id']}", "title": t["name"], "owner": f"each {', '.join(TIER_WORDS[x] for x in t['tiers'])} "
            f"({', '.join(t['nations'])}): {tc['expected']} councils",
            "owner_org_id": "", "source": "council statutory data", "priority": "local authority (not required; alignment encouraged)",
            "purposes": ";".join(t["purposes"]), "level": "strong candidate" if t["route"].startswith("statutory") else "candidate",
            "score": "", "signals": f"route: {t['route']}", "shared_evidence": f"provided to {', '.join(t['shared_with'])}",
            "note": t["description"], "evidence_url": t["source"], "linked_services": ";".join(svc), "linked_journeys": "",
            "life_events": "", "personal_data": t["personal_data"], "people_at_risk": t["people_at_risk"], "licence": "",
            "releases": "", "last_updated": "", "status": f"{STATUS}; found on data.gov.uk for {tc['found']} of {tc['expected']} councils",
        })

    # --- Organisation summary -------------------------------------------------------------------------------
    cand_by_org = Counter()
    for c in candidates + svc_candidates:
        for oid in c["owner_org_id"].split(";"):
            if oid:
                cand_by_org[oid] += 1
    org_rows = []
    for oid, o in orgs.items():
        st = pub_stats.get(oid, Counter())
        if o["cda_applicability"].startswith(("mandatory", "optional", "own approach")) and o["status"] != "closed":
            o["_reasons"].add("covered by the guidance")
        if not o["_reasons"]:
            continue  # closed and unconnected organisations stay out
        n = st["datasets"]
        o.update({
            "in_scope_because": ";".join(sorted(o["_reasons"])),
            "top_75_services": ";".join(sorted(top75_orgs.get(oid, set()), key=int)),
            "journeys": len(journey_orgs.get(oid, ())), "govuk_services": service_orgs.get(oid, 0),
            "datagovuk_datasets": n, "datagovuk_former_council_datasets": st["former_owner"] or "",
            "datagovuk_no_licence_pct": round(100 * st["no_licence"] / n) if n else "",
            "datagovuk_current_pct": round(100 * st["updated_24m"] / n) if n else "",
            "candidate_assets": cand_by_org.get(oid, 0),
        })
        org_rows.append(o)
    org_rows.sort(key=lambda r: (not r["cda_applicability"].startswith("mandatory"), r["name"].lower()))

    # --- Write ----------------------------------------------------------------------------------------------
    org_fields = ["org_id", "name", "abbreviation", "organisation_type", "status", "nation", "tier", "cda_applicability",
                  "in_scope_because", "top_75_services", "journeys", "govuk_services", "datagovuk_publisher",
                  "datagovuk_category", "datagovuk_datasets", "datagovuk_former_council_datasets", "datagovuk_no_licence_pct", "datagovuk_current_pct",
                  "candidate_assets", "govuk_slug", "govuk_url", "gss_code", "register_id", "org_id_scheme_id",
                  "wikidata", "parents", "superseded_by"]
    write_csv(OUT / "organisations.csv", org_rows, org_fields)
    cand_fields = ["asset_id", "title", "owner", "owner_org_id", "source", "priority", "level", "purposes", "score",
                   "signals", "shared_evidence", "personal_data", "people_at_risk", "linked_services", "linked_journeys",
                   "life_events", "evidence_url", "licence", "releases", "last_updated", "uk_cda_metadata_known",
                   "owner_to_supply", "note", "status"]
    all_cands = svc_candidates + sorted(candidates, key=lambda c: (-c["score"], c["owner"], c["title"]))
    for c in all_cands:
        c["uk_cda_metadata_known"], c["owner_to_supply"] = metadata_check(c, c.get("_issued", ""), c.get("_covers_to", ""))
    write_csv(OUT / "candidate-critical-data-assets.csv", all_cands, cand_fields)
    ds_fields = ["dataset", "title", "publisher", "org_id", "owner_status", "licence", "open_licence", "created", "modified",
                 "covers_from", "covers_to", "coverage_recorded", "current", "update_frequency", "bounding_box", "description_100_plus", "resources", "formats",
                 "spatial_metadata", "purposes", "reference_data", "national", "candidate"]
    ds_rows.sort(key=lambda r: r["dataset"])
    write_csv(OUT / "datagovuk-datasets.csv", ds_rows, ds_fields)
    # A head start on the annual critical data asset return (dqkit/cdareturn.py layout) for strong candidates.
    # Only what public evidence says is filled in; owners, stewards and quality results are left blank, never guessed.
    starter = []
    for c in all_cands:
        if c["level"] != "strong candidate":
            continue
        r = {k: "" for k in cdareturn.COLUMNS}
        r.update({"cda_identifier": c["asset_id"], "cda_title": c["title"], "owner_organisation": c["owner"],
                  "gds_purposes": "; ".join(PURPOSES[p][0] for p in c["purposes"].split(";") if p),
                  "gds_providedto": c["shared_evidence"][len("provided to "):] if c["shared_evidence"].startswith("provided to ") else "",
                  "gds_accessroute": "Open" if c["source"] == "data.gov.uk" else "",
                  "gds_licence": c["licence"] if c["licence"] not in ("", "not recorded") else "",
                  "gds_sourcedataset": "the source administrative data behind these statistics" if c["note"].startswith("Official statistics") else ""})
        starter.append(r)
    write_csv(OUT / "cda-return-starter.csv", starter, list(cdareturn.COLUMNS))
    write_csv(OUT / "local-authority-asset-gaps.csv", gap_rows, list(gap_rows[0]))
    write_csv(OUT / "local-authorities.csv", la_summary, list(la_summary[0]))

    # A fingerprint of what was found (not of when it ran), so a weekly rebuild that finds nothing new saves nothing.
    h = hashlib.sha256()
    for name in ("organisations.csv", "candidate-critical-data-assets.csv", "datagovuk-datasets.csv",
                 "local-authority-asset-gaps.csv", "local-authorities.csv", "cda-return-starter.csv"):
        h.update((OUT / name).read_bytes())
    summary = {
        "built": today.isoformat(), "fingerprint": h.hexdigest()[:16],
        "sources": {"govuk_organisations": f_orgs, "datagovuk_publishers": f_pubs, "datagovuk_datasets": f_ds},
        "organisations_in_scope": len(org_rows),
        "organisations_by_applicability": dict(Counter(o["cda_applicability"] for o in org_rows).most_common()),
        "datagovuk": {
            "datasets": len(ds_rows), "publishers": len(pubs),
            "no_licence_recorded": sum(1 for r in ds_rows if r["licence"] == "not recorded"),
            "current_created_or_covering_last_2_years": sum(1 for r in ds_rows if r["_age"] <= 24),
            "bulk_refresh_days": {k: v for k, v in Counter(r["modified"] for r in ds_rows).most_common(10) if v >= 1000},
            "with_a_purpose": sum(1 for r in ds_rows if r["purposes"]),
            "series": len(series),
            "published_under_abolished_councils": sum(1 for r in ds_rows if r["owner_status"]),
        },
        "candidate_assets": {
            "total": len(all_cands), "from_top_75": sum(1 for c in svc_candidates if c["source"] == "top 75 service"),
            "from_govuk_services": sum(1 for c in svc_candidates if c["source"] == "GOV.UK service"),
            "council_asset_types": len(types), "from_datagovuk": len(candidates),
            "strong": sum(1 for c in all_cands if c["level"] == "strong candidate"),
            "uk_cda_metadata_known": dict(sorted(Counter(c["uk_cda_metadata_known"] for c in all_cands).items())),
            "by_purpose": dict(sorted(Counter(p for c in all_cands for p in c["purposes"].split(";") if p).items())),
        },
        "local_authorities": {
            "authorities": len(la_summary), "on_datagovuk": sum(1 for r in la_summary if r["datagovuk_datasets"]),
            "expected_asset_records": len(gap_rows),
            "found_on_datagovuk": sum(1 for g in gap_rows if not g["status"].startswith("gap")),
            "by_nation": {n: {"authorities": sum(1 for r in la_summary if r["nation"] == n),
                              "with_datagovuk_data": sum(1 for r in la_summary if r["nation"] == n and r["datagovuk_datasets"])}
                          for n in ["England", "Wales", "Scotland", "Northern Ireland"]},
            "asset_types": {t["id"]: {"name": t["name"], **type_counts[t["id"]]} for t in types},
        },
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    record_history(summary)
    write_linked_data(org_rows, all_cands, summary)
    write_csvw()
    return summary


# ---------------------------------------------------------------------------------------------------------------
# What every column means. Written out as CSV on the Web (CSVW) metadata, and used by catalogue/README.md.
COLUMNS = {
    "organisations.csv": ("Organisations in scope", [
        ("org_id", "Identifier: govuk:<GOV.UK slug>, gss:<ONS code> for councils, or datagovuk:<publisher> for publishers found only on data.gov.uk", "dct:identifier"),
        ("name", "Name", "skos:prefLabel"), ("abbreviation", "Abbreviation", ""),
        ("organisation_type", "Type, as GOV.UK, ONS or data.gov.uk records it", "org:classification"),
        ("status", "Status on GOV.UK: live, exempt (not on GOV.UK), joining or closed", ""),
        ("nation", "Nation, for councils", ""), ("tier", "Council tier: single, lower, upper, ni-district or strategic", ""),
        ("cda_applicability", "What the critical data asset guidance asks of it: mandatory, optional, own approach (devolved) or not required", ""),
        ("in_scope_because", "Why it is in scope", ""), ("top_75_services", "Numbers of its top 75 services", ""),
        ("journeys", "Number of GOV.UK step-by-step journeys it is part of", ""),
        ("govuk_services", "Number of GOV.UK service start pages tagged to it", ""),
        ("datagovuk_publisher", "Its publisher name(s) on data.gov.uk; (former council) marks an abolished council's publisher", ""),
        ("datagovuk_category", "Its category on data.gov.uk", ""), ("datagovuk_datasets", "Datasets it has on data.gov.uk", ""),
        ("datagovuk_former_council_datasets", "Of those, datasets still listed under an abolished council", ""),
        ("datagovuk_no_licence_pct", "Percentage of its datasets with no licence recorded", ""),
        ("datagovuk_current_pct", "Percentage of its datasets created, or covering a period, in the last 2 years", ""),
        ("candidate_assets", "Candidate critical data assets it owns in this catalogue", ""),
        ("govuk_slug", "GOV.UK organisation slug", ""), ("govuk_url", "GOV.UK page", "foaf:homepage"),
        ("gss_code", "ONS (GSS) code, for councils", ""),
        ("register_id", "Key in the opengovernment-uk register of public bodies (joins to its tables)", ""),
        ("org_id_scheme_id", "Org-ID identifier (org-id.guide), where known", "adms:identifier"),
        ("wikidata", "Wikidata item", "schema:sameAs"), ("parents", "Parent organisations (org_id)", "org:subOrganizationOf"),
        ("superseded_by", "Organisations that replaced it (org_id)", "")]),
    "candidate-critical-data-assets.csv": ("Candidate critical data assets", [
        ("asset_id", "Identifier: T75- top 75 service, SVC- GOV.UK service, LA- council asset type, DGU- data.gov.uk dataset or series", "dct:identifier"),
        ("title", "Title", "dct:title"), ("owner", "Owner organisation (as the source names it)", "schema:creator"),
        ("owner_org_id", "Owner, as org_id in organisations.csv", "dct:publisher"),
        ("source", "Where the evidence comes from", ""), ("priority", "Why it is prioritised", ""),
        ("level", "strong candidate or candidate", ""), ("purposes", "Purposes P1 to P7 (see purposes.skos.jsonld)", "dcat:theme"),
        ("score", "Points from the signals (data.gov.uk only)", ""), ("signals", "The evidence that scored", ""),
        ("shared_evidence", "Evidence that it is shared between organisations, as the definition requires", ""),
        ("personal_data", "Whether it is likely to hold personal data", ""),
        ("people_at_risk", "People who could be missed or harmed if it is wrong (inclusion lens)", ""),
        ("linked_services", "GOV.UK services it supports", ""), ("linked_journeys", "GOV.UK step-by-step journeys", ""),
        ("life_events", "Life events and organisation stages (C01 to C20, O01 to O09)", ""),
        ("evidence_url", "A public page that is the evidence", "dcat:landingPage"), ("licence", "Licence, where recorded", "dct:license"),
        ("releases", "Releases in the data.gov.uk series", ""), ("last_updated", "Last updated, as the source says", "dct:modified"),
        ("uk_cda_metadata_known", "How many of the 11 properties the GOV.UK critical data asset metadata guidance requires are known from public evidence (Weaver uk-cda check)", ""),
        ("owner_to_supply", "Required properties only the owner can supply", ""), ("note", "Notes", ""),
        ("status", "Always a candidate: only the owner can designate a critical data asset", "adms:status")]),
    "datagovuk-datasets.csv": ("Every dataset on data.gov.uk", [
        ("dataset", "data.gov.uk name; the page is https://www.data.gov.uk/dataset/<name>", "dct:identifier"),
        ("title", "Title", "dct:title"), ("publisher", "data.gov.uk publisher", ""), ("org_id", "Owner, as org_id", "dct:publisher"),
        ("owner_status", "Says when the publisher is an abolished council", ""),
        ("licence", "Licence as recorded, or not recorded", "dct:license"),
        ("open_licence", "yes, no or unknown (no licence recorded)", ""),
        ("created", "Date first published", "dct:issued"), ("modified", "Date the record last changed (data.gov.uk refreshes these in bulk)", "dct:modified"),
        ("covers_from", "Start of the period the data covers, where recorded as a date (lists and numbers are left blank)", ""),
        ("covers_to", "End of the period the data covers, where recorded", ""),
        ("coverage_recorded", "yes if either coverage field holds anything, in any form (the CDA-2 check's rule)", ""),
        ("current", "yes if created, or covering a period, in the last 2 years", ""),
        ("update_frequency", "How often the publisher says it is updated (frequency-of-update), where recorded", "dct:accrualPeriodicity"),
        ("bounding_box", "yes if a bounding box is recorded (bbox-west-long), part of the DQ-1 check", ""),
        ("description_100_plus", "yes if the description is 100 characters or more (the DGU-2 check)", ""),
        ("resources", "Number of files or links", ""), ("formats", "Formats", "dct:format"),
        ("spatial_metadata", "yes if harvested as UK GEMINI geospatial metadata", ""),
        ("purposes", "Purposes it may support, from its title and tags", "dcat:theme"),
        ("reference_data", "yes if it looks like reference data", ""), ("national", "yes if national in coverage", ""),
        ("candidate", "strong candidate, candidate, not flagged or no (no purpose found)", "")]),
    "local-authorities.csv": ("Every council in the UK and what data.gov.uk shows of its critical data", [
        ("gss_code", "ONS (GSS) code", "dct:identifier"), ("authority", "Name", "skos:prefLabel"),
        ("council_type", "Type", ""), ("tier", "Tier", ""), ("nation", "Nation", ""), ("register_id", "opengovernment-uk register key", ""),
        ("datagovuk_publisher", "data.gov.uk publisher(s)", ""), ("datagovuk_datasets", "Datasets on data.gov.uk", ""),
        ("asset_types_expected", "Critical data asset types a council of this kind holds", ""),
        ("asset_types_found", "Of those, types with a matching dataset on data.gov.uk", ""),
        ("asset_types_missing", "Types with no match", ""), ("coverage_pct", "Found as a percentage of expected", ""),
        ("missing", "Missing type ids (see reference/local-authority-asset-types.yaml)", "")]),
    "local-authority-asset-gaps.csv": ("Each council and each critical data asset type it holds", [
        ("gss_code", "Council ONS code", ""), ("authority", "Council", ""), ("council_type", "Type", ""), ("nation", "Nation", ""),
        ("asset_type_id", "Asset type id", ""), ("asset_type", "Asset type", "dct:title"), ("purposes", "Purposes", "dcat:theme"),
        ("shared_with", "Receiving organisations (org_id)", ""), ("route", "How it is shared", ""),
        ("personal_data", "Holds personal data: yes, no, partly or aggregate", ""),
        ("people_at_risk", "People who could be missed or harmed (inclusion lens)", ""),
        ("open_expected", "yes, aggregate (statistics only), partly or no (never open)", ""),
        ("datagovuk_matches", "Matching datasets of this council on data.gov.uk", ""),
        ("example", "One matching dataset", ""), ("status", "Found, or the kind of gap", ""), ("source", "GOV.UK page about it", "dct:source")]),
    "cda-return-starter.csv": ("A head start on the annual critical data asset return, for strong candidates", None),
    "history.csv": ("The data.gov.uk / National Data Library estate over time, one row per weekly build", [
        ("built", "Date the catalogue was built", "dct:issued"),
        ("datagovuk_datasets", "Datasets on data.gov.uk", ""),
        ("datagovuk_publishers", "Publishers on data.gov.uk", ""),
        ("no_licence_recorded", "Datasets with no licence recorded", ""),
        ("current_last_2_years", "Datasets created or covering a period in the last 2 years", ""),
        ("with_a_purpose", "Datasets matched to at least one critical data asset purpose", ""),
        ("series", "Series of related datasets found", ""),
        ("published_under_abolished_councils", "Datasets still published under councils that no longer exist", ""),
        ("organisations_in_scope", "Organisations assessed for the critical data asset return", ""),
        ("candidate_assets", "Candidate critical data assets found", ""),
        ("fingerprint", "Fingerprint of what that build found (joins to summary.json)", "")]),
    "standards-conformance.csv": ("Each candidate checked against DCAT-AP-UK and the Metadata Exchange Model (catalogue/check_standards.py)", [
        ("asset_id", "Candidate, as in candidate-critical-data-assets.csv", "dct:identifier"),
        ("dcat_ap_uk_level", "DCAT-AP-UK conformance level the record reaches, from the profile's own validator", ""),
        ("dcat_ap_uk_quality", "The validator's UK quality reading, out of 7.5", ""),
        ("dcat_ap_uk_missing", "Mandatory DCAT-AP-UK properties the record still lacks", ""),
        ("dcat_ap_uk_if_designated_also", "Properties also mandatory if the owner designates it a critical data asset", ""),
        ("mem_missing", "Required Metadata Exchange Model slots the record still lacks", ""),
        ("mem_publisher_listed", "yes if the owner is in the model's list of organisations; no for councils and others it does not list", ""),
        ("owner_to_supply", "Of the gaps, those only the owner can fill", ""),
        ("gap_from_public_evidence", "Of the gaps, those public evidence could fill but does not yet", ""),
        ("gap_in_standard", "Gaps the standard itself causes, such as an owner its list of organisations leaves out", ""),
]),
}


# One row per build, so the National Data Library estate can be followed over time without keeping every weekly
# 15 MB snapshot. Rows only grow: a rebuild on the same day replaces that day's row, nothing else is ever rewritten.
# Not part of the fingerprint, so a week that finds nothing new still saves nothing (the row is then not kept).
HISTORY_FIELDS = [
    ("built", ("summary", "built")),
    ("datagovuk_datasets", ("datagovuk", "datasets")),
    ("datagovuk_publishers", ("datagovuk", "publishers")),
    ("no_licence_recorded", ("datagovuk", "no_licence_recorded")),
    ("current_last_2_years", ("datagovuk", "current_created_or_covering_last_2_years")),
    ("with_a_purpose", ("datagovuk", "with_a_purpose")),
    ("series", ("datagovuk", "series")),
    ("published_under_abolished_councils", ("datagovuk", "published_under_abolished_councils")),
    ("organisations_in_scope", ("summary", "organisations_in_scope")),
    ("candidate_assets", ("candidate_assets", "total")),
    ("fingerprint", ("summary", "fingerprint")),
]


def history_row(summary: dict) -> dict:
    """The history row for one build. Fails loudly if the summary lacks a field, rather than writing a blank."""
    row = {}
    for col, (section, key) in HISTORY_FIELDS:
        src = summary if section == "summary" else summary.get(section) or {}
        if key not in src or src[key] in (None, ""):
            raise KeyError(f"history: summary has no {section}.{key} for column {col}")
        row[col] = src[key]
    return row


def record_history(summary: dict, path: Path | None = None) -> list[dict]:
    path = path or OUT / "history.csv"
    rows = []
    if path.exists():
        with path.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    new = history_row(summary)
    rows = [r for r in rows if r["built"] != str(new["built"])] + [new]
    rows.sort(key=lambda r: str(r["built"]))
    write_csv(path, rows, [c for c, _ in HISTORY_FIELDS])
    return rows


def write_csvw() -> None:
    tables = []
    for name, (title, cols) in COLUMNS.items():
        if cols is None:
            cols = [(c, "See dqkit/cdareturn.py", "") for c in cdareturn.COLUMNS]
        tables.append({
            "url": name, "dc:title": title, "dc:license": {"@id": "https://creativecommons.org/licenses/by/4.0/"},
            "tableSchema": {"columns": [{"name": c, "titles": c, "dc:description": d, "datatype": "string",
                                         **({"propertyUrl": PREFIXES[pu.split(":")[0]] + pu.split(":")[1]} if pu else {})}
                                        for c, d, pu in cols]},
        })
    doc = {"@context": ["http://www.w3.org/ns/csvw", {"@language": "en"}], "dc:title": "Candidate critical data assets of the UK public sector",
           "dc:source": GUIDANCE, "tables": tables}
    (OUT / "csv-metadata.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


PREFIXES = {"dct": "http://purl.org/dc/terms/", "dcat": "http://www.w3.org/ns/dcat#", "org": "http://www.w3.org/ns/org#",
            "skos": "http://www.w3.org/2004/02/skos/core#", "schema": "https://schema.org/", "adms": "http://www.w3.org/ns/adms#",
            "foaf": "http://xmlns.com/foaf/0.1/"}


def org_iri(oid: str) -> str:
    """The web identifier of an organisation: its GOV.UK page, its ONS statistical geography, or one in this catalogue."""
    kind, key = oid.split(":", 1)
    if kind == "govuk":
        return f"https://www.gov.uk/government/organisations/{key}"
    if kind == "gss":
        return f"http://statistics.data.gov.uk/id/statistical-geography/{key}"
    return f"{BASE_IRI}organisation/{key}"


def write_linked_data(org_rows: list[dict], cands: list[dict], summary: dict) -> None:
    """DCAT 3 / DCAT-AP and W3C ORG JSON-LD, the SKOS purposes, and CSV on the Web metadata."""
    ctx = {
        "dcat": "http://www.w3.org/ns/dcat#", "dct": "http://purl.org/dc/terms/", "org": "http://www.w3.org/ns/org#",
        "skos": "http://www.w3.org/2004/02/skos/core#", "schema": "https://schema.org/", "adms": "http://www.w3.org/ns/adms#",
        "foaf": "http://xmlns.com/foaf/0.1/", "xsd": "http://www.w3.org/2001/XMLSchema#",
        "dqc": f"{BASE_IRI}vocab#",
    }
    purposes = {
        "@context": ctx, "@id": f"{BASE_IRI}purposes", "@type": "skos:ConceptScheme",
        "skos:prefLabel": {"@value": "Purposes that critical data assets support", "@language": "en"},
        "dct:source": {"@id": GUIDANCE}, "dct:publisher": {"@id": "https://www.gov.uk/government/organisations/government-digital-service"},
        "skos:hasTopConcept": [{
            "@id": f"{BASE_IRI}purposes/{p}", "@type": "skos:Concept", "skos:notation": p,
            "skos:prefLabel": {"@value": label, "@language": "en"}, "skos:definition": {"@value": text, "@language": "en"},
            "skos:inScheme": {"@id": f"{BASE_IRI}purposes"},
        } for p, (label, text) in PURPOSES.items()],
    }
    (OUT / "purposes.skos.jsonld").write_text(json.dumps(purposes, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    graph = [{
        "@id": f"{BASE_IRI}", "@type": "dcat:Catalog",
        "dct:title": {"@value": "Candidate critical data assets of the UK public sector", "@language": "en"},
        "dct:description": {"@value": "Candidate critical data assets inferred from GOV.UK services and journeys, the whole of "
                            "data.gov.uk and council statutory data. Candidates only: owners designate.", "@language": "en"},
        "dct:publisher": {"@id": "https://github.com/cyberdudeuk/dq-commons"}, "dct:issued": {"@value": summary["built"], "@type": "xsd:date"},
        "dct:license": {"@id": "https://creativecommons.org/licenses/by/4.0/"},
        "dct:conformsTo": [{"@id": "https://www.w3.org/TR/vocab-dcat-3/"}, {"@id": GUIDANCE}],
        "dcat:themeTaxonomy": {"@id": f"{BASE_IRI}purposes"},
        "dcat:catalog": {"@id": "https://www.data.gov.uk/", "@type": "dcat:Catalog", "dct:title": "data.gov.uk"},
    }]
    for o in org_rows:
        node = {"@id": org_iri(o["org_id"]), "@type": ["org:Organization", "foaf:Agent"], "skos:prefLabel": o["name"],
                "dct:identifier": o["org_id"], "org:classification": o["organisation_type"],
                "dqc:cdaApplicability": o["cda_applicability"]}
        if o["parents"]:
            node["org:subOrganizationOf"] = [{"@id": org_iri(p)} for p in o["parents"].split(";")]
        ids = [x for x in (o["register_id"], o["org_id_scheme_id"], o["gss_code"]) if x]
        if ids:
            node["adms:identifier"] = [{"skos:notation": x} for x in ids]
        if o["wikidata"]:
            node["schema:sameAs"] = {"@id": f"http://www.wikidata.org/entity/{o['wikidata']}"}
        graph.append(node)
    for c in cands:
        node = {"@id": f"{BASE_IRI}asset/{c['asset_id']}", "@type": "dcat:Dataset", "dct:title": c["title"],
                "dct:identifier": c["asset_id"],
                "dcat:theme": [{"@id": f"{BASE_IRI}purposes/{p}"} for p in c["purposes"].split(";") if p],
                "adms:status": c["status"], "dqc:level": c["level"], "dqc:source": c["source"],
                "dcat:landingPage": {"@id": c["evidence_url"]} if c["evidence_url"] else None,
                "dct:publisher": [{"@id": org_iri(x)} for x in c["owner_org_id"].split(";") if x] or None,
                "schema:name": c["title"], "schema:creator": c["owner"]}
        graph.append({k: v for k, v in node.items() if v not in (None, "", [])})
    doc = {"@context": ctx, "@graph": graph}
    (OUT / "catalogue.jsonld").write_text(json.dumps(doc, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    s = build()
    print(json.dumps({k: s[k] for k in ("organisations_in_scope", "datagovuk", "candidate_assets")}, indent=1))
    print(json.dumps({k: v for k, v in s["local_authorities"].items() if k != "asset_types"}, indent=1))
