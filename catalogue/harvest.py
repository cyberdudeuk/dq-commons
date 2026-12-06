#!/usr/bin/env python3
"""Download the public sources the critical data asset catalogue is built from.

Run from the repository root:  python catalogue/harvest.py

It saves three files in catalogue/.cache/ (not kept in git), which build_catalogue.py reads:

  govuk-organisations.json   every organisation on GOV.UK (GOV.UK Organisations API)
  datagovuk-publishers.json  every publisher on data.gov.uk (CKAN API)
  datagovuk-datasets.json    every dataset on data.gov.uk, a few fields each (CKAN API)

Privacy: data.gov.uk records hold contact details. This script never asks for them. Datasets are fetched with
CKAN's `fl` field list, so contact fields are never downloaded, and publisher records are cut down to the fields
in PUBLISHER_FIELDS as soon as they arrive. No personal data is saved.

No key is needed. All three sources are published under the Open Government Licence v3.0.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

CACHE = Path(__file__).resolve().parent / ".cache"
GOVUK_ORGS = "https://www.gov.uk/api/organisations"
CKAN = "https://ckan.publishing.service.gov.uk/api/action"
USER_AGENT = "dq-commons-catalogue/1.0 (+https://github.com/cyberdudeuk/dq-commons)"

# The only dataset fields asked for. None of them holds contact details.
DATASET_FIELDS = [
    "name", "title", "organization", "notes", "tags", "license_id", "metadata_created", "metadata_modified",
    "num_resources", "res_format", "frequency-of-update", "theme-primary", "UKLP", "temporal_coverage-from",
    "temporal_coverage-to", "licence", "update_frequency", "bbox-west-long",
]
# The only publisher fields kept. Contact and FOI names, emails and phone numbers are dropped on arrival.
PUBLISHER_FIELDS = ["name", "title", "category", "package_count", "created", "state", "approval_status"]
NOTES_MAX = 400  # characters of each dataset's description kept, enough to classify it

# CKAN's search index only returns its core fields by their own names. Extra fields must be asked for with an
# "extras_" prefix (they come back without it), and num_resources is not returned at all, so resources are counted
# from res_url, whose links are then dropped. Asking for an extra by its bare name returns nothing, silently: until
# 6 December 2026 every dataset had 0 resources, no spatial metadata and no coverage dates (defect D-CAT-01).
CORE_FIELDS = {"name", "title", "organization", "notes", "tags", "license_id", "metadata_created", "metadata_modified",
               "res_format"}
EXTRA_FIELDS = [f for f in DATASET_FIELDS if f not in CORE_FIELDS and f != "num_resources"]


def request_fields() -> list[str]:
    """The fl list sent to package_search: core fields as they are, extras prefixed, res_url to count resources."""
    return [f for f in DATASET_FIELDS if f in CORE_FIELDS] + [f"extras_{f}" for f in EXTRA_FIELDS] + ["res_url"]


def tidy_dataset(r: dict) -> dict:
    """One search result cut down to DATASET_FIELDS: extras read back, resources counted, links dropped."""
    for f in EXTRA_FIELDS:
        if r.get(f) in (None, "") and r.get(f"extras_{f}") not in (None, ""):
            r[f] = r[f"extras_{f}"]
    r["num_resources"] = len(r.get("res_url") or [])
    notes = (r.get("notes") or "").strip()
    r["notes"] = notes[:NOTES_MAX]
    fmts = r.get("res_format") or []
    r["res_format"] = sorted({f.split(",")[0].strip().upper() for f in fmts if f})
    return {k: r.get(k) for k in DATASET_FIELDS}


def get_json(url: str, tries: int = 4) -> dict:
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.load(resp)
        except Exception as exc:  # network blips: wait and try again
            if attempt == tries - 1:
                raise
            print(f"  retrying after {exc}", file=sys.stderr)
            time.sleep(2 ** attempt * 2)
    raise RuntimeError("unreachable")


def govuk_organisations() -> list[dict]:
    first = get_json(f"{GOVUK_ORGS}?page=1")
    out = list(first["results"])
    for page in range(2, first["pages"] + 1):
        out += get_json(f"{GOVUK_ORGS}?page={page}")["results"]
        time.sleep(0.2)
    keep = []
    for o in out:
        d = o.get("details") or {}
        keep.append({
            "slug": d.get("slug"), "title": o.get("title"), "format": o.get("format"),
            "abbreviation": d.get("abbreviation"), "govuk_status": d.get("govuk_status"),
            "govuk_closed_status": d.get("govuk_closed_status"), "closed_at": d.get("closed_at"),
            "content_id": d.get("content_id"), "analytics_identifier": o.get("analytics_identifier"),
            "web_url": o.get("web_url"), "updated_at": o.get("updated_at"),
            "parents": [p["id"].rsplit("/", 1)[-1] for p in o.get("parent_organisations") or []],
            "superseded_by": [p["id"].rsplit("/", 1)[-1] for p in o.get("superseding_organisations") or []],
        })
    return keep


def datagovuk_publishers() -> list[dict]:
    out, offset = [], 0
    while True:
        rows = get_json(f"{CKAN}/organization_list?all_fields=true&include_extras=true&limit=500&offset={offset}")["result"]
        if not rows:
            break
        for r in rows:
            rec = {k: r.get(k) for k in PUBLISHER_FIELDS}
            rec["abbreviation"] = next((e["value"] for e in r.get("extras") or [] if e.get("key") == "abbreviation"), "")
            out.append(rec)  # everything else, including contact and FOI details, is dropped here
        offset += len(rows)
        time.sleep(0.2)
    return out


def datagovuk_datasets() -> list[dict]:
    fl = urllib.parse.quote(",".join(request_fields()))
    first = get_json(f"{CKAN}/package_search?rows=0")
    total, out, start, rows = first["result"]["count"], [], 0, 1000
    while start < total:
        res = get_json(f"{CKAN}/package_search?rows={rows}&start={start}&sort=name%20asc&fl={fl}")["result"]
        for r in res["results"]:
            out.append(tidy_dataset(r))
        print(f"  datasets {min(start + rows, total)}/{total}", file=sys.stderr)
        start += rows
        time.sleep(0.3)
    # Paging over a changing index can repeat a record: keep one of each.
    seen, unique = set(), []
    for r in out:
        if r["name"] not in seen:
            seen.add(r["name"])
            unique.append(r)
    return unique


def main() -> None:
    CACHE.mkdir(exist_ok=True)
    stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for name, fn in [("govuk-organisations", govuk_organisations), ("datagovuk-publishers", datagovuk_publishers),
                     ("datagovuk-datasets", datagovuk_datasets)]:
        print(f"Fetching {name} ...", file=sys.stderr)
        rows = fn()
        (CACHE / f"{name}.json").write_text(json.dumps({"fetched": stamp, "rows": rows}, ensure_ascii=False))
        print(f"  saved {len(rows)} records", file=sys.stderr)


if __name__ == "__main__":
    main()
