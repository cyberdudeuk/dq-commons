"""Checks for the "data.gov.uk catalogue - DAM Policy and data quality" Power BI model.

  D-dgu-1  No check value may be blank. temporal_coverage-from/-to are lists or numbers in about half the
           records; the first query converted them to text, raised an error, and Power BI loaded 30,308
           errors as blanks without failing. The query now fails the refresh if any check errors, and the
           evidence must show zero blanks.
  D-dgu-2  The whole population is read: datasets assessed equals the catalogue count, with no duplicate ids.
  D-dgu-3  Contact details are never loaded: no contact field may appear as an output column of the query.
  D-dgu-4  Each check's measure equals the share recomputed from the raw column in the same DAX query.
"""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).parent
CHECKS = json.loads((HERE / "checks.json").read_text())
CONTACT_FIELDS = ["contact-email", "contact-name", "contact-phone", "foi-email", "foi-name", "foi-phone",
                  "dcat_publisher_email", "maintainer_email", "author_email", "maintainer", "author"]


def check_no_blanks(evidence):
    """D-dgu-1."""
    return [f"{k}: {v} blank" for k, v in evidence["blank_check_values"].items() if v != 0]


def check_population(evidence):
    """D-dgu-2."""
    p = evidence["population"]
    out = []
    if p["assessed"] != p["catalogue"]:
        out.append(f"assessed {p['assessed']} != catalogue {p['catalogue']}")
    if p["distinct_ids"] != p["assessed"]:
        out.append(f"distinct ids {p['distinct_ids']} != assessed {p['assessed']}")
    if p["blank_ids"]:
        out.append(f"{p['blank_ids']} blank ids")
    return out


def output_columns(m_text):
    """Field names of the record each dataset becomes (the [ ... ] after 'in' in Row)."""
    body = m_text.split("in [", 1)[1].split("],", 1)[0]
    return [re.sub(r'^#"|"$', "", n.strip()) for n in re.findall(r'(?:^|,)\s*(#"[^"]+"|\w+)\s*=', body)]


def check_no_contact_columns(m_text):
    """D-dgu-3."""
    return [c for c in output_columns(m_text) if c.lower() in CONTACT_FIELDS or "email" in c.lower() or "phone" in c.lower()]


def check_measures_match_raw(evidence):
    """D-dgu-4."""
    return [f"{k}: measure {v['measure']} raw {v['raw']}" for k, v in evidence["checks"].items() if v["measure"] != v["raw"]]


def main():
    ev = json.loads(sorted((HERE / "evidence").glob("*-measures.json"))[-1].read_text())
    m = (HERE / "queries" / "DguDatasets.pq").read_text()
    results = {"D-dgu-1": check_no_blanks(ev), "D-dgu-2": check_population(ev),
               "D-dgu-3": check_no_contact_columns(m), "D-dgu-4": check_measures_match_raw(ev)}
    bad = False
    for k, v in results.items():
        print(k, "FAIL " + "; ".join(v) if v else "pass")
        bad = bad or bool(v)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
