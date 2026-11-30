# data.gov.uk catalogue: DAM Policy and data quality

A Power BI semantic model that reads every dataset record on data.gov.uk, directly from the public catalogue API, and assesses each one against the DAM Policy and data quality checks that DQ Commons already uses for National Data Library pages. It refreshes daily at 06:30 London time.

## What it reads

- `https://data.gov.uk/api/action/package_search`, 1,000 records a page, sorted by name so paging is stable. No key is needed and data.gov.uk states there are no rate limits. A refresh makes about 120 calls, because the error guard reads the population a second time.
- On 30 November 2026 the catalogue held 60,923 datasets from 1,177 publishers; 47,340 were harvested from other catalogues.
- Contact details (contact, FOI and publisher email, name and phone fields) are never loaded. Check DGU-3 records only whether a contact route is filled in.

## Checks

`checks.json` lists all 18 checks with the basis for each. 12 can be assessed from catalogue metadata. 6 cannot (owner role, DQAP, classification, schema, caveats, methodology); they stay in the model as "not assessable" so the gap is visible rather than dropped.

Two checks are proxies, and their report labels say so: DAM-4 and NDL-1 ("Metadata updated in the last 12 / 6 months") use the date the record last changed, which shows the metadata was touched, not that it was reviewed.

## Live items

| Item | Name |
|---|---|
| Semantic model | data.gov.uk catalogue - DAM Policy and data quality |
| Report | data.gov.uk catalogue report (one 1280 × 720 page) |
| Dashboard | data.gov.uk catalogue (the page pinned live) |

The page matches the NDL report: a `#1D70B8` header band with white bold Arial text, four headline tiles (datasets assessed, publishers, share of catalogue read, mean dataset score) shown as exact numbers rather than "61K", a bar chart of each assessable check's pass rate, coloured by data quality dimension (metadata `#1D70B8`, timeliness `#B7592A`, completeness `#7F65B7`, palette slots 1 to 3 in order; green is avoided because it reads as "good") with a titled legend, a total label on every bar and the plain-language check label on the axis. Each headline tile has a 6-pixel accent bar in palette slots 1 to 4, and a notice that states the limits below. The tiles and chart have alt text. Checks that cannot be assessed return blank and so do not appear on the chart; the subtitle says so. The report has no theme file, because the Power BI side panel cannot upload one, so colours and fonts are set on each visual.

## What this can and cannot tell you about DAM Policy

It measures what is published openly about data on data.gov.uk. It does not show whether an organisation has adopted the DAM Policy, which assets are critical, or whether work happens in business as usual or in change programmes: the catalogue holds none of that. Those come from the DAM Policy returns, which the DAM Policy analytics model covers. Joining the two by organisation is a next step.

## Files

- `gen_queries.py` writes `queries/` and `flat/` (paste the flat version into Power Query Online).
- `gen_tmdl.py` writes `model.tmdl` (21 measures with descriptions).
- `check_dgu_model.py` runs D-dgu-1 to D-dgu-4; `tests/test_powerbi_datagovuk.py` runs them in CI with negative tests.
- `evidence/` holds the values read back from the live model.

## Checks on this model

| Check | What it guards against |
|---|---|
| D-dgu-1 | Errors loaded as blanks. `temporal_coverage-from/-to` are lists or numbers in about half the records; the first version converted them to text, and 30,308 records silently got a blank for CDA-2 (3.05% met instead of 37.42%). The query now fails the refresh if any check errors. |
| D-dgu-2 | A partial read: datasets assessed must equal the catalogue count, with no duplicate ids. |
| D-dgu-3 | Contact details becoming a column. |
| D-dgu-4 | A measure that disagrees with its own column. |

## Running cost

About 30 minutes a month: check refresh history (a failed refresh emails the owner), recapture `evidence/` after changes, and review the format lists in FAIR-1 and FAIR-2 when publishers start using new format labels.
