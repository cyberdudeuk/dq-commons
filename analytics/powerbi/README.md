# NDL data quality in Power BI

A Power BI semantic model, report and dashboard that show the DQ Commons assessment of the National Data Library. The model reads this repository's `assessments/` files directly, so it updates whenever the assessment is rerun and committed.

It is separate from the DAM Policy analytics model. The two share no tables.

## What is in Power BI

| Item | Name |
|---|---|
| Semantic model | NDL data quality (DQ Commons) |
| Report | NDL data quality report (page: Overview) |
| Dashboard | NDL data quality (Overview pinned live) |
| Connection | GitHub public files (anonymous, read) |
| Refresh | Daily at 07:00, London time |

All are in the owner's My workspace. Anyone else needs a Pro licence or a capacity-backed workspace to view them.

## Look and feel

The report uses the GOV.UK web palette (`govuk-web-palette.theme.json`, from brand.design-system.service.gov.uk, read 30 November 2026), Arial in place of GDS Transport (which is licensed for GOV.UK only), the template background `#F4F8FB`, and a primary blue `#1D70B8` header band with white bold text (contrast about 5.2:1). Data colours 1 to 5 pass lightness, chroma, colour-blind separation and 3:1 contrast checks as a set.

Each headline tile has an outline icon in `icons/`, drawn for this report on a 24-pixel grid and set as an inline SVG URL (`icons/data-uris.json`) in the card's Callout > Image. Icons support the labels; they never carry meaning alone. The card and header have alt text.

The theme was entered through Customize theme, because the service would not accept a theme file upload from this session. To reuse it elsewhere, use Import theme with the JSON file.

Power BI's standard card visual has no entrance animation, so the report has none.

The DAM Policy Analytics report (dam-returns-pipeline) uses the same palette by lens: each card strip has a title and a 6-pixel accent bar on every tile, returns process `#1D70B8`, content and capability `#B7592A`, coverage, reconciliation, operations and governance `#7F65B7`, under a `#1D70B8` header band.


## Tables

| Table | Source file | Grain |
|---|---|---|
| NdlPages | `assessments/ndl/results/metadata-assessment.json` | one row per curated NDL page |
| NdlPageChecks | same | page × check (pass, partial or fail) |
| NdlChecks | same | one row per check, with the data quality issues framework target and priority |
| NdlCdaCoverage | same | page × critical data asset metadata property |
| ChartAssets | `assessments/portfolio/portfolio.json` | one row per NDL chart data file |
| ChartIssues | same | one row per open issue |
| ChartRules | `assessments/ndl/results/{id}.results.json` | file × rule |
| ChartHistory | `assessments/portfolio/history/{id}.history.csv` | file × rule × measurement date |

## Files

- `gen_queries.py` writes the Power Query (M) for each table to `queries/` and a single-line copy to `flat/`. The single-line copy is what gets pasted into Power Query Online, because its editor accepts typed text only.
- `gen_tmdl.py` writes `model.tmdl` (17 measures, each with a description that shows as its tooltip) and `relationships.tmdl` (the six intended relationships). It uses `tmdl_common.py`.
- `check_model.py` runs the checks below; `tests/test_powerbi_model.py` runs them in CI with a negative test for each.
- `evidence/` holds the measure values read back from the live model in the DAX query view.

## Rebuilding

1. In the Power BI service: New item, Semantic model, Get data, Blank query. Paste each file in `flat/` as its own query and name it after the file.
2. Save with "Create a semantic model only".
3. Auto-detect creates most relationships. Compare them with `relationships.tmdl` using `EVALUATE INFO.VIEW.RELATIONSHIPS()` in the DAX query view, and only add or replace what is missing or wrong. Adding a second relationship on the same columns makes an ambiguous path.
4. Paste `model.tmdl` into the TMDL view and apply.
5. Read every measure back in the DAX query view, save the values to `evidence/`, and run `python analytics/powerbi/check_model.py`.

## Checks

| Check | What it guards against |
|---|---|
| D-ndl-1 | A figure in Power BI that differs from the figure recomputed from the source files. Skipped, with a message, when the assessment has moved on since the evidence was captured. |
| D-ndl-2 | ChartIssues joined to ChartAssets one-to-one. Auto-detect chose this because each open issue happened to be on a different file; the first file with two issues would have stopped refresh. |
| D-ndl-3 | JSON-style `[...]` lists in Power Query, which M rejects. |
| D-ndl-4 | Hand edits to the generated TMDL files. |

## Limits

- Figures are as at the assessment date shown on the report, not the refresh date.
- Scores describe published metadata and files, not the people or teams who publish them.
- The dashboard tile is a live pin of a 1920 × 1080 page, so on narrow screens it scrolls sideways.

## Running cost

About 15 minutes a month: check the refresh history, and recapture `evidence/` when the assessment date changes (the test says when).
