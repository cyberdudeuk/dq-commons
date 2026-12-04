# Scope lists for the agent

The agent reads these files to decide which data assets are in scope. They are plain CSV files: open
them in a spreadsheet.

Most of them are **built from GOV.UK's public APIs** by `build_scope.py`, so they can be refreshed at any
time instead of typed by hand:

```bash
python managed-agents/scope/build_scope.py     # run from the repository root; no key needed
```

| File | What it holds | Where it comes from |
|---|---|---|
| `top-75-services.csv` | The government's top 75 services, word for word, with the matching GOV.UK page, the life event or organisation stage, and the step-by-step journeys each one is part of. `match_method` says how each page was found: `automatic`, `weak … check`, `manual` (checked by hand) or why there is none (for example staff-facing services). It also holds **what GOV.UK says about each service now**: whether the page is live, its current title and organisations, when it was last updated, and its latest **service assessment report** (`service_standard_report`), with `assessment_match` saying how sure the match is. | The list: the [Roadmap for Digital and Data annex](https://www.gov.uk/government/publications/roadmap-for-digital-and-data-2022-to-2025/transforming-for-a-digital-future-2022-to-2025-roadmap-for-digital-and-data#annex-top-75-services) (updated September 2023). The pages: GOV.UK search, plus the hand-checked links in `TOP75_OVERRIDES`. |
| `life-events-and-lifecycles.csv` | 20 cradle-to-grave **life events for people and households** (C01 to C20, from having a baby to death and bereavement) and 9 **lifecycle stages for organisations** (O01 to O09, from starting up to closing). Each row lists its services, the organisations behind them, its step-by-step journeys and its top 75 services. | GOV.UK browse topics, grouped into stages in `STAGES`. |
| `whole-of-government-journeys.csv` | Every GOV.UK step-by-step journey (42), with its stage, the organisations and services linked from its steps, and whether it crosses organisations. | GOV.UK content API (`step_by_step_nav`). |
| `govuk-services.csv` | Every GOV.UK service start page (national and council), with its organisations and stage. | GOV.UK search API (`transaction` and `local_transaction`). |

## Is there a newer top 75 list?

No. GOV.UK was searched in December 2026:

- [A blueprint for modern digital government](https://www.gov.uk/government/publications/a-blueprint-for-modern-digital-government)
  (January 2025) says the government will "close the Top 75 programme in favour of a focus on
  catalysing deeper service transformation", led by a new Service Transformation Team.
- The [State of digital government review](https://www.gov.uk/government/publications/state-of-digital-government-review)
  (January 2025) found that satisfaction with 70% of the Top 75 services was below private sector
  benchmarks, and that 24 of them failed to meet basic accessibility standards in the first quarter of
  2024. That is why the agent looks at accessibility and inclusion for every asset.
- [Identify and record critical data assets](https://www.gov.uk/government/publications/identify-and-record-critical-data-assets/identifying-and-recording-critical-data-assets)
  (April 2026) still tells departments to prioritise their Top 75 services.

So the September 2023 list is still the reference. The agent checks for a successor list every run.

## What to check by hand

- **The stages are a judgement**, made by the Data Quality Commons, not a government classification.
  Change `STAGES` (browse topics to stages) or `JOURNEY_STAGE` (journeys to stages) in `build_scope.py`
  and run it again.
- **Top 75 rows marked `weak … check`**: confirm or replace the link in `TOP75_OVERRIDES`.
- **Service assessment matches**: the script matches report titles to service names. Reject a wrong
  match with `ASSESSMENT_REJECTED`, or confirm a weak one with `ASSESSMENT_CONFIRMED`. A blank means no
  report was found: many services were assessed before reports were published on GOV.UK, or are
  assessed by their department.
- **Last updated** is when GOV.UK last made a major change to the page, not when the service changed.
- **Organisation names** come from GOV.UK's tags, which include some former departments (for example
  the Department for Business, Energy & Industrial Strategy). They are kept as GOV.UK records them.
- `data_assets_known` and `notes` in `top-75-services.csv` are yours: the script keeps what you write.

## Gaps this shows (an inclusion lens)

- **Leaving care (C04)** has no GOV.UK browse topic or step-by-step journey, although care leavers rely
  on many services at once. Data assets behind services for care leavers need finding another way, for
  example from local authority and Department for Education sources.
- **Organisations in financial difficulty (O08)** and **selling or closing (O09)** have few start pages;
  most of that journey is guidance, not services.
- Several top 75 services are **staff-facing** (2, 3, 35, 72, 73) or live off GOV.UK (7, 13): their data
  assets have to be found from the owning department, not from GOV.UK.
- GOV.UK covers mostly England and UK-wide services. Services run by the devolved governments in
  Scotland, Wales and Northern Ireland are not all here.

## How the agent uses them

The agent links a service, journey or life event to a data asset only with evidence, and marks a link
it inferred as "inferred" so a person can confirm it.

**Why the top 75 matter for data:** the government's guidance
[Identify and record critical data assets](https://www.gov.uk/government/publications/identify-and-record-critical-data-assets/identifying-and-recording-critical-data-assets)
(April 2026) tells departments to prioritise data assets that support the government's missions and
their Top 75 services.

GOV.UK's internal knowledge graph (GovGraph) is not public, so these lists use the public search and
content APIs, which hold the same pages, organisations, browse topics and step-by-step links.
