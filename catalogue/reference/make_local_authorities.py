#!/usr/bin/env python3
"""Make catalogue/reference/local-authorities.csv: every council and strategic authority in the UK.

Run when councils change (for example after a reorganisation), with local copies of the two repositories it reads:

  python catalogue/reference/make_local_authorities.py \
      --catalogue ../github-repos-asset-catalogue --register ../opengovernment-uk

Sources
- Office for National Statistics (ONS) boundary code lists, as saved by github-repos-asset-catalogue
  (build/geo/sources): Local Authority Districts May 2026, Counties and Unitary Authorities December 2025 and
  Combined Authorities December 2025. Only codes and names are used, not the shapes.
  Source: Office for National Statistics licensed under the Open Government Licence v3.0.
  Contains OS data (c) Crown copyright and database right 2026.
- The register of public bodies in opengovernment-uk (docs/data/register.csv and data/local-government.json),
  for the register key, Wikidata item and website of councils in England, and the strategic authorities.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent / "local-authorities.csv"

# What each kind of council does, by the first three characters of its ONS (GSS) code.
TYPES = {
    "E06": ("Unitary authority", "single", "England"),
    "E07": ("Non-metropolitan district", "lower", "England"),
    "E08": ("Metropolitan district", "single", "England"),
    "E09": ("London borough", "single", "England"),
    "E10": ("County council", "upper", "England"),
    "W06": ("Welsh principal council", "single", "Wales"),
    "S12": ("Scottish council", "single", "Scotland"),
    "N09": ("Northern Ireland district council", "ni-district", "Northern Ireland"),
    "E47": ("Combined authority", "strategic", "England"),
    "E61": ("Strategic authority", "strategic", "England"),
}


# Area names that differ from the council's name in the register.
ALIASES = {"E61000001": "local-authority:GLA", "E06000010": "local-authority:KHL", "E07000240": "local-authority:SAL", "E08000021": "local-authority:NET"}


def norm(s: str) -> str:
    s = s.lower().replace("&", "and").replace("st.", "st")
    s = re.sub(r"\b(the|council|of|city|county|borough|district|metropolitan|royal|london|corporation|mayoral|"
               r"combined|authority|county authority)\b", " ", s)
    return re.sub(r"[^a-z]", "", s)


def features(path: Path) -> list[dict]:
    d = json.loads(path.read_text(encoding="utf-8"))
    return [f.get("properties") or f.get("attributes") for f in d["features"]]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalogue", required=True, type=Path)
    ap.add_argument("--register", required=True, type=Path)
    a = ap.parse_args()
    src = a.catalogue / "build/geo/sources"
    manifest = json.loads((src / "manifest.json").read_text())

    rows = {}
    for p in features(src / "lad.geojson"):
        rows[p["LAD26CD"]] = (p["LAD26NM"], (p.get("LAD26NMW") or "").strip(), manifest["lad"]["service"])
    for p in features(src / "ctyua.geojson"):
        if p["CTYUA25CD"].startswith("E10"):
            rows[p["CTYUA25CD"]] = (p["CTYUA25NM"], "", manifest["ctyua"]["service"])
    for p in features(src / "cauth_names.json"):
        rows[p["CAUTH25CD"]] = (p["CAUTH25NM"], "", manifest["cauth_names"]["service"])

    with open(a.register / "docs/data/register.csv", encoding="utf-8") as f:
        reg = [r for r in csv.DictReader(f) if r["family"] == "Local authority" and r["status"] == "open"]
    by_norm: dict[str, list[dict]] = {}
    for r in reg:
        by_norm.setdefault(norm(r["name"]), []).append(r)

    # The Greater London Authority is not in the ONS boundary lists used here. E61000001 is its code in the ONS
    # Register of Geographic Codes (entity E61, Greater London Authority).
    rows["E61000001"] = ("Greater London", "", "ONS Register of Geographic Codes (entity E61)")

    out = []
    for code, (name, welsh, source) in sorted(rows.items()):
        kind, tier, nation = TYPES[code[:3]]
        match = None
        if code in ALIASES:
            match = next((r for r in reg if r["id"] == ALIASES[code]), None)
        elif nation == "England":
            cands = by_norm.get(norm(name), [])
            # Prefer a council of the same kind (a county and a district can share a name).
            want = {"County council": "County council", "Combined authority": "Combined authority"}.get(kind)
            cands = [c for c in cands if (c["kind"] == want) == bool(want)] or cands
            match = cands[0] if len(cands) == 1 else None
        out.append({
            "gss_code": code, "area_name": name, "area_name_welsh": welsh,
            "council_name": match["name"] if match else "", "council_type": kind, "tier": tier, "nation": nation,
            "register_id": match["id"] if match else "", "wikidata": match["wikidata"] if match else "",
            "website": match["website"] if match else "", "ons_source": source,
        })
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    matched = sum(1 for r in out if r["register_id"])
    print(f"{len(out)} authorities written to {OUT.name}; {matched} matched to the register")


if __name__ == "__main__":
    main()
