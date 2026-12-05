"""Check the candidate critical data assets against two open metadata standards, and write them out in both.

1. DCAT-AP-UK (https://github.com/cyberdudeuk/dcat-ap-uk), the UK application profile of DCAT. Checked with the
   profile's own validator, copied unchanged into catalogue/vendor/dcat-ap-uk (needs Node.js, no network).
2. The UK cross-government Metadata Exchange Model (MEM, https://github.com/co-cddo/ukgov-metadata-exchange-model).
   Checked here against the required slots and value lists of its Dataset class, copied into
   catalogue/vendor/ukgov-metadata-exchange-model/mem-dataset.json.

Honesty rules (the same as the rest of the catalogue):
- Candidates are not designated, so criticalDataAsset is never set. The "if designated" check shows what the
  owner would also have to give if they designated one.
- Nothing only the owner knows is invented: contact point, security classification, update frequency, version,
  and access rights where the data is not openly listed. These are reported as "owner to supply".
- A missing-value statement is used only for recommended properties, never in place of a mandatory one (rule Q-02).
- No contact details or personal data are read or written.

Outputs, in catalogue/data:
  candidates.dcat-ap-uk.json   every candidate as a DCAT-AP-UK record
  candidates.mem.json          every candidate as a MEM Dataset record (as far as public evidence allows)
  standards-conformance.csv    per candidate: what each standard still needs, and from whom

Usage:
  python3 catalogue/check_standards.py
  python3 catalogue/check_standards.py --refresh-mem PATH   # re-copy the MEM lists from a checkout of the MEM repo
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_catalogue import BASE_IRI, COLUMNS, OUT, org_iri  # noqa: E402

VENDOR = HERE / "vendor"
DCAT_CHECK = VENDOR / "dcat-ap-uk" / "check.js"
MEM_FILE = VENDOR / "ukgov-metadata-exchange-model" / "mem-dataset.json"

OGL = "http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
# Licences as data.gov.uk records them, in each standard's terms
LICENCES = {"uk-ogl": ("ukcl:licences/ogl-3", OGL), "cc-by": ("ukcl:licences/cc-by-4", CC_BY),
            "cc-by-4.0": ("ukcl:licences/cc-by-4", CC_BY)}
# What the catalogue says about personal data, in DCAT-AP-UK terms. "likely" is not confirmed, so it stays unknown.
PERSONAL = {"yes": "personal", "partly": "personal", "no": "none", "aggregate": "anonymised",
            "likely": "unknown", "unknown": "unknown", "": "unknown"}
# Properties only the owner can give
OWNER_ONLY_DCAT = {"contactPoint", "securityClassification", "accrualPeriodicity", "accessRights", "licence",
                   "created", "conformsTo", "temporal"}
OWNER_ONLY_MEM = {"contactPoint", "securityClassification", "updateFrequency", "version", "licence"}



def refresh_mem(repo: Path) -> None:
    """Copy what the check needs from a checkout of the MEM repository: Dataset's slots, value lists and organisations."""
    import yaml

    model = yaml.safe_load((repo / "src/model/uk_cross_government_metadata_exchange_model.yaml").read_text(encoding="utf-8"))
    orgs = yaml.safe_load((repo / "src/model/uk-gov-orgs.yaml").read_text(encoding="utf-8"))

    def slots(cls: str) -> list[str]:
        c = model["classes"][cls]
        return (slots(c["is_a"]) if c.get("is_a") else []) + list(c.get("slots") or [])

    ds = slots("Dataset")
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    doc = {
        "source": "https://github.com/co-cddo/ukgov-metadata-exchange-model", "commit": commit,
        "licence": OGL, "attribution": "Contains public sector information licensed under the Open Government Licence v3.0.",
        "dataset_slots": ds,
        "required": [s for s in ds if model["slots"].get(s, {}).get("required")],
        "ranges": {s: model["slots"][s].get("range") for s in ds if model["slots"].get(s, {}).get("range")},
        "enums": {k: sorted(v.get("permissible_values") or {}) for k, v in model["enums"].items()},
        "organisations_as_of": str(orgs.get("version", "")),
        "organisations": sorted(orgs["enums"]["OrganisationValues"]["permissible_values"]),
    }
    MEM_FILE.parent.mkdir(parents=True, exist_ok=True)
    MEM_FILE.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {MEM_FILE.relative_to(HERE.parent)}: {len(doc['organisations'])} organisations, commit {commit[:7]}")


def owners(c: dict) -> list[str]:
    return [x for x in c["owner_org_id"].split(";") if x]


def description(c: dict) -> str:
    bits = [f"Candidate critical data asset, inferred by dq-commons from public evidence ({c['source']}). "
            "Not designated: only the owner can designate a critical data asset."]
    if c["signals"]:
        bits.append(f"Evidence: {c['signals']}.")
    if c["linked_services"]:
        bits.append(f"Supports: {c['linked_services']}.")
    if c["people_at_risk"]:
        bits.append(f"People who could be missed or harmed if it is wrong: {c['people_at_risk']}.")
    return " ".join(bits)


def openly_listed(c: dict) -> bool:
    return c["source"] == "data.gov.uk" and c["licence"] in LICENCES


def dcat_record(c: dict) -> dict:
    rec = {"class": "Dataset", "id": f"{BASE_IRI}asset/{c['asset_id']}", "title": c["title"],
           "description": description(c), "identifier": c["asset_id"],
           "personalData": f"ukcl:personal-data/{PERSONAL.get(c['personal_data'], 'unknown')}",
           "metadataAudience": "ukcl:metadata-audience/public"}
    own = owners(c)
    if own:
        rec["publisher"] = org_iri(own[0])
        rec["creator"] = [org_iri(x) for x in own]
    if c["last_updated"][:10].count("-") == 2:
        rec["modified"] = c["last_updated"][:10]
    if c["evidence_url"]:
        rec["landingPage"] = c["evidence_url"]
    if c["licence"] in LICENCES:
        rec["licence"] = LICENCES[c["licence"]][0]
    if openly_listed(c):
        rec["accessRights"] = "ukcl:access-rights/open"
    rec["missingValue"] = [{"missingProperty": p, "missingReason": "ukcl:missing-reason/unknown"}
                           for p in ("created", "conformsTo", "temporal") if p not in rec]
    return rec


def mem_record(c: dict, mem: dict) -> dict:
    listed = set(mem["organisations"])
    rec = {"identifier": f"{BASE_IRI}asset/{c['asset_id']}", "type": "dcat:Dataset", "title": c["title"],
           "description": description(c)}
    slugs = [x.split(":", 1)[1] for x in owners(c) if x.startswith("govuk:") and x.split(":", 1)[1] in listed]
    if slugs:
        rec["publisher"] = slugs[0]
        rec["creator"] = slugs
    if c["licence"] in LICENCES:
        rec["licence"] = LICENCES[c["licence"]][1]
    if openly_listed(c):
        rec["accessRights"] = "OPEN"
    if c["last_updated"][:10].count("-") == 2:
        rec["modified"] = c["last_updated"][:10]
    return rec


def mem_problems(rec: dict, mem: dict) -> list[str]:
    """Required slots that are missing, and values outside the model's lists."""
    out = [s for s in mem["required"] if not rec.get(s)]
    for slot, rng in mem["ranges"].items():
        vals = rec.get(slot)
        if vals and rng in mem["enums"]:
            vals = vals if isinstance(vals, list) else [vals]
            out += [f"{slot} (not in {rng})" for v in vals if v not in mem["enums"][rng]]
    if rec.get("publisher") and rec["publisher"] not in mem["organisations"]:
        out.append("publisher (not in OrganisationValues)")
    return out


def lines(records: list[dict]) -> str:
    """A JSON array with one record per line, so changes show clearly in a diff."""
    return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in records) + "\n]\n"


def run_dcat(path: Path) -> list[dict]:
    node = shutil.which("node")
    if not node:
        raise SystemExit("Node.js is needed to run the DCAT-AP-UK validator (catalogue/vendor/dcat-ap-uk/check.js).")
    res = subprocess.run([node, str(DCAT_CHECK), str(path)], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def main() -> dict:
    mem = json.loads(MEM_FILE.read_text(encoding="utf-8"))
    with (OUT / "candidate-critical-data-assets.csv").open(encoding="utf-8", newline="") as f:
        cands = list(csv.DictReader(f))

    dcat = [dcat_record(c) for c in cands]
    dcat_path = OUT / "candidates.dcat-ap-uk.json"
    dcat_path.write_text(lines(dcat), encoding="utf-8")
    checked = {r["id"]: r for r in run_dcat(dcat_path)}

    mems = [mem_record(c, mem) for c in cands]
    (OUT / "candidates.mem.json").write_text(lines(mems), encoding="utf-8")

    rows, levels, mem_ok, unlisted = [], {}, 0, 0
    for c, d, m in zip(cands, dcat, mems, strict=True):
        r = checked[d["id"]]
        mp = mem_problems(m, mem)
        listed = "yes" if m.get("publisher") else "no"
        gaps_dcat = set(r["missing"]) | set(r["if_designated_also"])
        gaps_mem = {p.split(" ")[0] for p in mp}
        standard = []
        own = owners(c)
        if own and not m.get("publisher"):
            # the owner is known, but the model has no value for it
            gaps_mem -= {"publisher", "creator"}
            kind = own[0].split(":", 1)[0]
            standard.append({"gss": "MEM publisher: councils are not in its list of organisations",
                             "govuk": f"MEM publisher: GOV.UK organisation not in its list (dated {mem['organisations_as_of']})"}
                            .get(kind, "MEM publisher: organisations not on GOV.UK are not in its list"))
        owner = sorted((gaps_dcat & OWNER_ONLY_DCAT) | (gaps_mem & OWNER_ONLY_MEM))
        public = sorted((gaps_dcat - OWNER_ONLY_DCAT) | (gaps_mem - OWNER_ONLY_MEM))
        rows.append({"asset_id": c["asset_id"], "dcat_ap_uk_level": r["level"], "dcat_ap_uk_quality": r["score"], "dcat_ap_uk_missing": ";".join(r["missing"]),
                     "dcat_ap_uk_if_designated_also": ";".join(r["if_designated_also"]), "mem_missing": ";".join(mp),
                     "mem_publisher_listed": listed, "owner_to_supply": ";".join(owner),
                     "gap_from_public_evidence": ";".join(public), "gap_in_standard": ";".join(standard)})
        levels[r["level"]] = levels.get(r["level"], 0) + 1
        mem_ok += not mp
        unlisted += listed == "no"
    with (OUT / "standards-conformance.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[c for c, _, _ in COLUMNS["standards-conformance.csv"][1]], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    def count(col: str) -> dict:
        n: dict[str, int] = {}
        for row in rows:
            for p in filter(None, row[col].split(";")):
                n[p] = n.get(p, 0) + 1
        return dict(sorted(n.items(), key=lambda kv: -kv[1]))

    summary = {"candidates": len(rows), "dcat_ap_uk_levels": levels, "dcat_ap_uk_missing": count("dcat_ap_uk_missing"),
               "dcat_ap_uk_if_designated_also": count("dcat_ap_uk_if_designated_also"),
               "mem_conforming": mem_ok, "mem_publisher_not_listed": unlisted, "owner_to_supply": count("owner_to_supply"),
               "gap_from_public_evidence": count("gap_from_public_evidence"), "gap_in_standard": count("gap_in_standard"),
               "dcat_ap_uk": json.loads((VENDOR / "dcat-ap-uk" / "profile.json").read_text(encoding="utf-8"))["meta"]["version"],
               "mem_commit": mem["commit"][:7]}
    (OUT / "standards-summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh-mem", type=Path, help="checkout of co-cddo/ukgov-metadata-exchange-model to copy the lists from")
    a = ap.parse_args()
    if a.refresh_mem:
        refresh_mem(a.refresh_mem)
    print(json.dumps(main(), indent=1))
