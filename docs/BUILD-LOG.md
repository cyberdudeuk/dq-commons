# Build journal

## 2026-12-31 — Facts that disagreed with their source (no release)
- **Found:** a page-by-page comparison of the live portal with a data quality standards paper.
- **Cause:** counts and dates were typed into pages and not updated when the toolkit, the vocabulary or the department changed.
- **Fixed:** the tooling page's counts come from the code; the policy date in the conformance record; the Government Digital Service's department in six entries; the baseline page's references to answers that readers never saw.
- **Checked at source:** GOV.UK dates the data asset management policy 27 May 2026. The metadata and ownership guidance are dated 16 April 2026, and the guidance on identifying assets was updated that day, so those dates stay.
- **Prevention:** `tests/test_page_facts.py`, four tests.
- **Not changed:** the outside links in #71, because each replacement must be read at its publisher first.

## 2026-12-28 — Weekly maintenance check (no release)
- **Checked:** GitHub Actions since the last check (79 runs): no failures. The data quality pipeline of 21 December and the critical data asset catalogue of 28 December both succeeded. Open issues: contribution #80 is now labelled overdue (decision target was 18 December); link check #71 had the gds-dtx moves fixed by #90 on 24 December, and the other publishers' 404s remain; join request #42 is waiting on the member; the backlog items that need people stay open. Pull requests: #89 (Dependabot) was merged on 23 December; #91 (label gds-dtx links as official sources, with a test) has every check green and is waiting for the owner. Locally: 408 tests passed (3 skipped), 37 of 37 parity cases, content health (0 errors, 0 warnings, 5 notes, unchanged) and the portal build (48 pages).
- **Changed (documentation only):** this entry, the operations status line, the content health report and the offline bundle.

## 2026-12-21 — Weekly maintenance check (no release)
- **Checked:** GitHub Actions since the last check (91 runs). Every workflow is green on `main`, including the data quality pipeline of 15 December and the critical data asset catalogue runs of 14 and 21 December (both started hours after their Sunday slot, as GitHub often does). The only failures were on the `fix/mem-moved-to-gds-dtx` branch, fixed before #87 merged. Open issues: contribution #80 is past its 18 December decision target with no decision yet; link check #71 is unchanged since its 10 December progress note; join request #42 is waiting on the member; the backlog items that need people stay open. Dependabot: #86 was merged on 14 December; #89 (CodeQL action 4.39.6 to 4.39.7, upload-pages-artifact 5.0.0 to 5.0.1, both patches, version-only) has every check green and is ready to merge. Locally: 407 tests passed (3 skipped), 37 of 37 parity cases, content health (0 errors, 0 warnings, 5 notes) and the portal build (48 pages).
- **Changed (documentation only):** this entry, the operations status line, the content health report and the offline bundle.
- **Notes for the lead:** a fifth editorial note this week: the UN System Staff College data quality in Python course (ended 20 November) now shows as past.

## 2026-12-14 — Weekly maintenance check (no release)
- **Checked:** GitHub Actions since the last check (70 runs). Every workflow is green on `main`, including the weekly data quality pipeline of 7 December. The only failures were on the `privacy/handle-not-name` branch, fixed before #85 merged. The critical data asset catalogue had not yet run for 13 December at the time of the check (GitHub starts scheduled runs late; the last one started five hours after its slot). Open issues: contribution #80 is waiting for a moderator's decision; link check #71 has 19 links left to replace or archive (progress note of 10 December); repository settings issue #61 closed itself on 7 December when the settings matched the baseline; join request #42 had a follow-up on 8 December and is waiting on the member; the backlog items that need people stay open. Dependabot: #86 (CodeQL action 4.39.5 to 4.39.6, a patch, version-only) has every check green and is ready to merge. Locally: 407 tests passed (3 skipped), 37 of 37 parity cases, content health (0 errors, 0 warnings, 4 notes) and the portal build (48 pages).
- **Changed (documentation only):** this entry, the operations status line, the content health report and the offline bundle.
- **Notes for the lead:** a fourth editorial note this week: the UN World Data Forum (ended 12 November) now shows as past.

## 2026-12-07 — Weekly maintenance check (no release)
- **Checked:** GitHub Actions for the last 7 days (481 runs). Every workflow is green on `main`. The failures were all on pull request branches (`catalogue-history`, two `claude/` branches), fixed before they merged. Two portal publishes of this morning's commit (#84) were cancelled, see below. Open issues: one new contribution (#80, acknowledged this morning, waiting for a moderator's decision); the monthly link check (#71); repository settings (#61, needs the owner); join request #42 (overdue label, waiting on the member); the backlog items that need people stay open. Dependabot: no open pull requests (#84 merged this morning with checks green). Locally, after the fixes below: 407 tests passed (3 skipped), 37 of 37 parity cases, content health (0 errors, 0 warnings, 3 notes) and the portal build.
- **Fixed:** the portal publish workflow put every run in one queue, including runs started by issue labels that publish nothing. When #80 was labelled, those runs cancelled the publish of #84. Only runs that publish now share the queue. The link checker also skips the vocabulary namespace (`.../ndl-dq-assurance/vocab#`), which is an identifier, not a page; a test with a deliberate break covers it.
- **Link check #71:** 10 of the 15 links reported as 404 or 405 were checked again; nine were still served by their publishers, though mostly from cached copies, so the next monthly run should confirm it (the checker is often refused by government and analyst sites). One is gone with no replacement found: the December 2020 UK Overseas Territories information paper in `knowledge/global.yaml`. Links were not changed: none had a replacement read at source.

## 2026-12-06 (later) — Catalogue harvest checked against the Power BI model (no release)
- **Measured:** the harvest CSV against the data.gov.uk Power BI model's own check rates (evidence of 30 November). Nine checks agree within 0.4 points (DAM-1, DAM-4, NDL-1, NDL-2, CDA-2, FAIR-1, FAIR-2, DGU-1, DGU-2); a test now holds them within 1.5 points. Three cannot match yet: CDA-3 (55% against 81%) and DQ-1 (41% against 48%), because data.gov.uk's search index does not return every licence and spatial extra, and DGU-3, which needs contact fields the harvest never downloads. Closing them needs whole records with contact fields dropped on arrival: a decision for the lead.
- **Changed:** the harvest reads the `licence`, `update_frequency` and `bbox-west-long` extras. Free-text licences are decoded and recognised as open where they name an open licence: open licences 22,071 to 28,558. "No licence recorded" falls from 38,789 to 27,391; that is a change of definition (harvested records keep their licence in an extra), not a change in the catalogue, and history.csv shows it from 6 December.
- **Defect D-CAT-03, fixed before merging:** free-text licences can name a contact. The first rebuild copied an email address into the CSV; the existing no-personal-data test failed, as it should. Email addresses and phone numbers are now removed from licence text on arrival, with a test that fails when the removal is taken out.
- **Recommendation recorded:** keep the live Power BI model on the API (daily, all 12 checks) until the whole-record decision is taken; use the harvest for history, the OneLake mirror and the lakehouse.

## 2026-12-06 — Catalogue harvest read no extra fields (no release)
- **Defect D-CAT-01, fixed:** `catalogue/harvest.py` asked data.gov.uk's search index for extra fields (frequency, UKLP, coverage dates) by their bare names and for `num_resources`. The index returns extras only when asked for as `extras_<name>`, and never returns `num_resources`, so all of them came back empty without an error. In the 5 December catalogue every one of 61,164 datasets had 0 resources, no spatial metadata and no coverage dates, and "current" rested on the creation date alone. The harvest now asks for `extras_` fields and counts resources from `res_url` (the links are dropped). Found when two new columns came back 0% filled.
- **Defect D-CAT-02, fixed during the change:** coverage dates arrive as text that may be a JSON list; `'[]'` (10,660 records) was first counted as recorded (52.95%). Decoded now: 37.28% recorded, against 37.42% measured independently by the Power BI model on 30 November.
- **Added:** `covers_from`, `coverage_recorded`, `update_frequency` and `description_100_plus` columns, so the catalogue CSV can drive the data.gov.uk Power BI checks NDL-2, CDA-2 and DGU-2 as well as the nine it already could. DGU-3 (contact route) is left out on purpose: the harvest never downloads contact fields.
- **Checks:** request fields, contact-field exclusion, resource counting, coverage decoding, and a whole-file plausibility check (each of resources, spatial metadata, frequency and coverage at least 10% filled; coverage between 25% and 50%). The plausibility check fails on the 5 December file and on a file with '[]' counted.

## 2026-11-30 — Weekly maintenance check (no release)
- **Checked:** GitHub Actions for the last 7 days (300 runs). Every workflow is green on the latest commit of `main`. Failures: on 23 November the tests, content health, portal publish and the weekly data quality pipeline failed on `main` because the 23 November maintenance commit changed documentation without rebuilding the offline bundle; fixed that evening by #63 and #64. The other failures were on the `analytics/powerbi-ndl-model` branch, fixed before #67 merged; the cancelled runs were portal publishes superseded by newer ones. Open issues: no new contact, content health or broken link issues; join request #42 was answered on 17 November and is waiting on the member; repository settings issue #61 needs the owner; the 11 backlog items that need people stay open. Dependabot: no open pull requests (#69, three GitHub Actions updates, merged this morning with checks green). Locally: 356 tests passed (3 skipped), 37 of 37 parity cases, content health (0 errors, 0 warnings, 2 notes) and the portal build (48 pages).
- **Changed (documentation only):** the operations runbook records the 23 November pipeline failure and its cause, and gains a short "before you commit a documentation change" step so the bundle is rebuilt with any edit to the documents it contains. Content health report and bundle regenerated.
- **Notes for the lead:** today's pipeline run had not started at the time of the check; GitHub usually starts it mid-afternoon. The same two editorial notes as last week remain (the January 2024 Ministry of Justice blog feature; the past 22 October RSS event).

## 2026-11-30 — Power BI model of the whole data.gov.uk catalogue (no release)
- **Built:** semantic model "data.gov.uk catalogue - DAM Policy and data quality", reading every record from the data.gov.uk API (60,923 datasets, 1,177 publishers) and refreshing daily at 06:30 London time.
- **Defect D-dgu-1, fixed:** `temporal_coverage-from/-to` are lists or numbers in about half the records. Converting them to text raised errors that Power BI loaded as blanks without failing: 30,308 records had no value for CDA-2, which read 3.05% met. The check now handles lists and numbers (37.42% met) and the query fails the refresh if any check errors. Found by counting blanks per check after the first load.
- **Verified:** population read in full (60,923 of 60,923, no duplicate or blank ids); every check measure equals the share recomputed from its column; before the fix, an independent JavaScript implementation against the live API matched the 12 flags for the first 17 records.

## 2026-11-30 — Power BI model for NDL data quality (no release)
- **Built:** semantic model "NDL data quality (DQ Commons)" in the owner's Power BI workspace, reading `assessments/` over an anonymous GitHub connection; report "NDL data quality report" (Overview page) pinned live to dashboard "NDL data quality"; daily refresh at 07:00 London time. Separate from the DAM Policy analytics model.
- **Verified:** all 17 measures and 5 table row counts read back in the DAX query view equal the values recomputed from the source files (`analytics/powerbi/evidence/2026-11-30-measures.json`); the page was inspected after each change (two card labels were truncated and now wrap; a notice that hard-coded page counts was rewritten so it cannot go stale).
- **Defect D-ndl-2, fixed:** auto-detect joined ChartIssues to ChartAssets one-to-one in both directions, because each of the 6 open issues sat on a different file; the first file with a second issue would have stopped refresh. Replaced with many-to-one, single direction. Checked in the live model and in `relationships.tmdl`; the negative tests feed the auto-detected form and a reversed or two-way script, and both fail.
- **Running cost:** about 15 minutes a month (refresh history; recapture evidence when the assessment date changes, which the test reports as a skip).

## 2026-11-23 — Weekly maintenance check (no release)
- **Checked:** GitHub Actions for the last 7 days (203 runs; every workflow green on `main`, including the weekly data quality pipeline on 16 November and the daily portal publish; the only failures were on feature branches for pull requests #57 and #58 and the 17 November compliance and moderation branches, all fixed before merging); open issues (no new contact, content health, broken link or repository settings issues; join request #42 answered on 17 November; the 11 backlog items that need people stay open); Dependabot (no open pull requests; #59, two GitHub Actions updates, merged this morning with checks green); locally, 331 tests passed (3 skipped), 37 of 37 parity cases, content health (0 errors, 0 warnings, 2 notes) and the portal build (48 pages).
- **Changed (documentation only):** the operations runbook's status now records the 16 November pipeline run.
- **Notes for the lead:** content health suggests archiving the January 2024 Ministry of Justice blog feature in `knowledge/media.yaml` (an editorial choice, left as is); the 22 October RSS event shows as past and can be removed after a year. Today's pipeline run had not started at the time of the check (GitHub usually starts it mid-afternoon).

## 2026-11-17 — Backlog reconciled with GitHub issues (no release)
- **Found:** 18 open backlog issues; `knowledge/build.yaml` marks 8 of them done (BL-26 to BL-30, BL-32 to BL-34, delivered 5 November in 2.12.0). Each was checked in the code before closing. BL-28, BL-32 and BL-33 had no test guarding them. Root cause: `scripts/backlog_to_issues.py --sync` moved done items into the Done milestone but never closed them, by design, relying on "Closes #n" in commits that did not say it.
- **Defect D-BL-01, fixed:** the sync closes done items' open issues with the delivery note and never reopens; `tests/test_backlog_done.py` holds evidence for all 23 done items and the closing rule. Negative runs: breaking the closing rule fails one check; removing one item's evidence fails the other. The first run also caught a bug in the new rule (an empty pull request object read as "not a pull request"), fixed before commit.
- **Still open (11 items), all waiting on people or an outside event:** BL-01, BL-25 (participants, facilitators, the panel sign-up form in the owner's tenant), BL-02 (sponsor and independent auditor), BL-06, BL-23 (qualified translators), BL-09 (a live tenant trial), BL-12 (Data Standards Authority peer review), BL-15 (checks with Statistics Jersey and Statistics Isle of Man), BL-17 (a full rotation of co-design sessions), BL-22 (Easy Read testing with people with learning disabilities), BL-31 (the strategic roadmap for public sector data: no published version found on 17 November 2026; the quarterly watch continues).

## 2026-11-17 — Moderation service levels reach every form (no release)
- **Found:** join request #42 (12 November) had no maintainer reply and no `needs-reply` flag on its fourth working day. Root cause: `triage.yml` scanned only `contact` and `contribution`; join and seven other forms carry `triage`, and the join form's `community` label did not exist, so GitHub dropped it silently. The join form also promised 10 working days against the 5 in `docs/MODERATION.md`.
- **Defect D-MOD-01, fixed:** Triage scans `contact`, `contribution`, `triage` and `community` (once per issue); the join form promises 5 working days; every form label is in `settings-baseline.json`. `tests/test_moderation_sla.py` checks each; all three checks were run against the unfixed files first and failed.

## 2026-11-16 — Weekly maintenance check (no release)
- **Checked:** GitHub Actions for the last 7 days (every workflow green on the latest commit of `main`; the failures on 15 November, including the v2.15.0 release run, were fixed by later commits); open issues (one new join request, #42; repository settings issue #40 still open; no contact, content health or broken link issues); Dependabot (no open pull requests; today's checks found nothing to update); locally, 318 tests passed (2 skipped), 37 of 37 parity cases, content health (0 errors, 0 warnings, 1 note) and the portal build (48 pages).
- **Changed (documentation only):** the operations runbook and the FTIR spec now say the weekly data quality pipeline's first run on 9 November succeeded, instead of saying it was due. The 9 November entry in this journal moved to its place by date. Content health report and build bundle regenerated.
- **Note:** sources read in full went from 156 of 156 to 156 of 157 because the proposed reference and master data group (added in 2.16.0) is on members-only Knowledge Hub and is honestly marked "partly" checked.

## 2026-11-15 — v2.16.1: CC BY 4.0 content, ownership, privacy controller, SDGs, stale facts

- Asked by the owner (15 November 2026, 20:16), to close Digital Public Goods gaps G3 to G6 and owner rules in one pull request.
- **Licence (decision D-LIC-01):** the owner states the repository holds no Open Government Licence content. Documentation and content are now CC BY 4.0, code stays MIT. Every description of the Commons' own content was changed at its source and the generated outputs rebuilt. Found: `assessments/ndl/harvest.jsonl` (NDL page metadata from data.gov.uk) and `assessments/ndl/chart-data/` (the NDL's chart downloads) hold third-party data, as does `knowledge/code-evidence.yaml` (from the repos catalogue); they are not relicensed, and `docs/CONTENT-LICENCE.md` says so. The Commons' own results and reports are CC BY 4.0.
- **Ownership (G3):** README Ownership section; `LICENSE` holder line now matches `CITATION.cff`.
- **Privacy notice (G4), defect D-PRIV-01:** the controller placeholder replaced with the maintainer, contact by form only, and the screening's DPIA conclusion as it stands. No DPIA was invented.
- **SDGs (G5):** 17.18 and 16.6 in the theory of change, with limits. Target and indicator wording checked against published SDG indicator pages.
- **Stale README (G6), defect D-DOC-01:** status, version, test count, vocabulary and framework counts corrected; OpenSSF Best Practices badge added.
- **Defect D-REL-03:** citation files said 2.15.0; now 2.16.1, with a check against the newest release.
- **Defect D-REL-05:** release.yml uploaded files to a release already published on the website, which immutable releases forbid; it now attaches only to a draft, publishes it, and stops with a reason otherwise.
- **Defect D-REL-04:** D-REL-02 had not been named here or in the change log; now named under 2.16.0.
- **Defect D-NAME-01:** the former directorate name and a team name removed from sources and the bundle.
- **Defect D-FONT-01:** the charter's claim that fonts were the only external request was false; the portal loads no web fonts.
- Checks: every defect has a check and a negative test in `tests/test_owner_rules.py` or `tests/test_release_files.py`; each negative test was run against the broken shape and fails it.

## 2026-11-15 — v2.16.0: questions answered, reference and master data group, Semarchy, Person standard

- From a sweep of mail, Teams, Knowledge Hub and Slack for questions on reference and master data: four questions are answered on the community page, and a special interest group was proposed in the Data Management Community.
- Semarchy opens a Master and reference data group under Connectors, with its public sector use from published notices. A new test makes sure every vendor group has a heading, so a vendor in a new group can't silently disappear.
- The Person data standard (alpha) joins the standards catalogue; Zingg and dedupe join the open tools list.
- Defect D-REL-02: the 2.16.0 merge kept both sides of every conflict (a duplicate `pyproject.toml` version that failed CI on main, a duplicate `__version__`, and two "latest release" paragraphs in the README, build log and bundle). Fixed in PR #50; checked by `tests/test_release_files.py`, whose negative tests feed it each broken shape.

## 2026-11-15 — v2.15.2: code scanning fixes, linter in CI

- Found by completing the OpenSSF Best Practices questionnaire: no linter ran in CI, and 15 medium or high CodeQL alerts were open.
- Fixed: alerts 103, 112, 113, 114, 125, 135, 136, 144, 63 and 64, and the file-handle warnings 79 to 85. Three scripts used Python 3.12-only f-strings while the toolkit supports 3.10 (found by the linter).
- Judged false positives, to be dismissed with reasons: 62 (XML parsing of a local workbook), 77 (a content link lint, not sanitisation), 115 and 116 (classifying JSON-LD contexts, not checking URLs), 142 (embed code written to a text box, not HTML).
- Defect found in review: CodeQL on the pull request reported that the first HTML-stripping fix (`</script\s*>`) still missed `</script\t\n bar>`. Widened to `</script\b[^>]*>` with a negative test. It also re-flagged the SHA-1 in `build_models.py uid()`: a false positive, because the hash makes stable public identifiers, not a security control, and changing it would renumber every published model id; to be dismissed with that reason.
- Defect found in verification after merge (PR #47): alert 125 stayed open on main. CodeQL traced typed text through the range patterns into the explanation HTML; the numbers were unescaped. Fixed with esc() and a test that fails on the old code.
- Added dynamic analysis (Hypothesis fuzzing of numbers.parse, parse_uk_date and _is_public_sector, run with python -X dev -W error). Negative tests: a lenient number parser (match instead of fullmatch) and a suffix-only host check each make it fail. Test coverage measured with coverage.py: 85% of the dqkit library (statements and branches), 66% including build scripts.
- Defect D-REL-01: release.yml failed when the release was drafted on the website first. Now attaches to an existing release.
- Checks: ruff (0 warnings; a planted unused import and a planted 3.12-only f-string each fail it), 274 unit tests including 10 new regression tests (9 fail against the unfixed code; the tenth tests the pattern itself), vocabulary and model exports unchanged, NDL assessment and portal build pass.

## 2026-11-13 — v2.15.1: catalogue links, Croissant and LinkML, hash changes

- Found by a review of how the three portals join up: two links into the repos asset catalogue named a view it does not have, its standards count was out of date, and the catalogue tracks Croissant and LinkML which the standards catalogue lacked.
- Every one of the 34 shared keys in `api/xref.json` was opened in a browser on the live site: all select the right area or role on load. Changing the address on an open page did not update it; now it does.
- Checks: unit tests, two-engine parity (37 of 37), content health, link check, and axe-core on 48 pages in two modes, all pass.

## 2026-11-09 — Weekly maintenance check (no release)
- **Checked:** GitHub Actions for the last 7 days (every workflow green on the latest commit; the earlier failures, last on 5 November, were fixed by later commits); open issues (no contact, content health, broken link or repository settings issues); Dependabot pull request #39; locally, 253 tests, 37 of 37 parity cases, content health (0 errors, 0 warnings, 1 note) and the portal build (48 pages).
- **Changed (documentation only):** the operations runbook and the FTIR spec no longer say the workflows are untested on GitHub; they now say which workflows run there and that the weekly data quality pipeline's first scheduled run is due on 9 November 2026. Build bundle regenerated.
- **Needs people:** a decision on pull request #39, which includes a major version of `actions/github-script` (8 to 9).

## 2026-11-07 — v2.15.0: priorities picture, Morgan layers, journey bar in all three portals, sync
- **Built:** Priorities at a glance on the roadmap; Morgan Map layers on the at-a-glance map; label spacing in the diagram kit; the shared journey-bar script, adopted by the two sister portals (both pushed).
- **Follow-ups closed:** sister portals' journey bar (BL-34); Confluence and Jira synced through the Atlassian connector (Architecture space, epic XDMH-210) for v2.13 to v2.15; review requests drafted for the Data Standards Authority (Weaver mapping, BL-12) and the Jersey and Isle of Man statistics offices (packs, BL-15), left unaddressed in the owner's email drafts.
- **Checked:** full tests, parity, provenance audit; roadmap and map pictures at 1366 and 390 pixels; the journey bar in both sister portals in a browser; the catalogue's distribution checks.
- **Needs people:** Microsoft Forms links, release tags, participants and reviewers' replies.

## 2026-11-07 — v2.14.0: data quality at a glance, real examples, provenance register
- **Built:** diagram kit (constellation, flow, columns); Data quality at a glance page (workflow constellation, flow, record relationships, rule lineage, placement rules); provenance register, audit script and build-page section; home page links.
- **Replaced:** invented Metadata Weaver records with real Defra, Environment Agency, DfT and DfE records (sources found and checked by search); F-03's untraceable evidence restated as an assumption.
- **Checked:** full tests; parity; provenance audit (18 files registered, none unregistered); new page at 1366 and 390 pixels in light and dark; all 48 pages at 150% text with high contrast (one overflow on the connectors page found and fixed); internal links and anchors (one broken link in the register found and fixed).
- **Not yet done:** applying the diagram kit to the other pages, and a full visual refresh of all 48 pages; these are on the backlog for testing with users first.

## 2026-11-07 — v2.13.0: connectors, weaves and AI
- **Built:** 11 platform weaves in Python and the browser; the Connectors, weaves and AI page (generator, directory of 27 vendors and platforms, crosswalk, AI and MCP table, analyst reports); `dqkit export --to <platform>`; `weave_rules` MCP tool; monthly repository check.
- **Researched:** 2026 Gartner Magic Quadrant vendor list (13) from Gartner's abstract; positions announced by Informatica, Ataccama, Qlik, IBM (Leaders), DQLabs (Visionary), CluedIn (Niche Player); Forrester Wave Q1 2026 Leaders (Ataccama, Informatica, Qlik) and Experian (Strong Performer); MCP and agent offerings from vendor documentation; 30 GitHub repositories confirmed live.
- **Checked:** full tests (including 11 new), two-engine parity 37 of 37 with the weaves added, content health, the new page at 1366 and 390 pixels in light and dark (a phone overflow and a badge style clash found and fixed).

## 2026-11-06 — v2.12.1: global menu bar fixed
- **Fixed:** the full menu shows from 1200 pixels again with compact buttons; uniform 40-pixel controls in a 60-pixel bar at every width; accessible names kept for icon-only buttons; open menus above floating buttons.
- **Checked:** bar measured at 390, 768, 1024, 1280, 1366, 1440, 1536 and 1920 pixels (no overflow, constant height); every menu group opens inside the screen and closes with Escape; collapsed menu on phone and tablet; accessible names; accessibility checks.

## 2026-11-05 — v2.12.0: get involved, governance bodies, display options, and the backlog executed
- **Built:** Get involved (routes, working groups, champions and ambassadors, communications kit, badges and an ambassador kit); Governance boards and forums (20 bodies, routes, how a standard is agreed); display options; source labels; cross-portal journey bar; evidence from public code; DAM requirement links per playbook stage; feedback routes to sister portals; usability benchmark; learning progress; draft Jersey and Isle of Man packs; Weaver mapping to the Metadata Exchange Model for review.
- **Backlog:** BL-26, 27, 28, 29, 30, 32, 33, 34 done. BL-12, 15, 31 advanced and waiting on others (DSA review, statistics offices, publication of the strategic roadmap for public sector data). BL-01, 02, 06, 09, 17, 22, 23, 25 need people (participants, an auditor, translators, a live tenant, testers).
- **Checked:** full tests; every internal link and anchor on all 46 pages (hash routes confirmed by hand); four-size inspection; accessibility names; every page at 150% text, wide spacing and high contrast at 390 and 1280 pixels (8 overflows found and fixed); screenshots of new pages in light and dark.
- **Fixed:** an unreplaced `{{REPO}}` placeholder on the capability model page; reflow at large text.

## 2026-11-05 — v2.11.0: user research with your team, and an open roadmap
- **Built:** Take part in user research (introduction for teams, research panel, questions, methods, rounds, quotas, findings, consent) and Open roadmap and priorities (pipeline, objectives, Now/Next/Later with capacity, scores with your-own-weights, tracing, strategy anchors, governance); the research bundle generated with the portal (invitation, email file, consent, sign-up questions, session guides, zip); ten backlog items; two contact topics.
- **Sister repositories (same session):** DAM capability playbooks 1.8.3 signposts the Commons' new pages and fixes a CI break test; the GitHub repos asset catalogue links back from its wheel and standards views and footer (RM-27, first part).
- **Checked:** new tests (research links, privacy of sign-up, every open item scored, MoSCoW matches score band, bundle has no addresses); full suite; accessibility names and roles; four-size inspection; screenshots of both pages at 1366 and 390 pixels.
- **Research:** the Roadmap for modern digital government (19 January 2026) and its commitment to a strategic roadmap for public sector data in April 2026, the data.gov.uk now/next/later roadmap and the DAM policy informed the anchors.

## 2026-11-05 — v2.10.0: standards catalogue, DQV from the Weaver, three portals as one journey
- **Built:** a catalogue of 57 open standards on the interoperability page (filters, status, Rosetta concepts, Weaver support, links into the repos asset catalogue and the DAM playbooks); DQV output from the Metadata Weaver in Python, JavaScript and the command line; the Rosetta grows to 11 standards; a new page, Three portals, one journey, with a comparison, an interactive lineage map, trace one thing, journeys and a join-up plan; `api/xref.json`; sister-portal links on 13 pages and in the wheel and role panels.
- **Sister repositories:** the DAM capability playbooks and the GitHub repos asset catalogue gain matching links back (see their changelogs).
- **Checked:** full test suite; two-engine parity (37 cases); four-size visual inspection (no new findings; the lineage map scrolls sideways on phones by design); accessibility names and roles; screenshots at 1366 and 390 pixels in light and dark.
- **Inputs:** two internal workbooks guided the coverage; only public facts are used (D-STD-01).

## 2026-11-05 — v2.9.0: data management wheel, data quality in change, Microsoft Form feedback

**Built**
- **Data management wheel** (`wheel.html`, `knowledge/dama-wheel.yaml`): interactive SVG wheel (keyboard: Tab, Enter, arrow keys; list view, used by default under 600px); seven audience views; panel with DAM policy action, maturity themes and DMA topics, lifecycle stages, records overlap and Commons pages; maturity overlay from the visitor's own answers; maturity matrix; DMA topic table; audience cards; data and records lifecycle; 11 frameworks (data, records, both); ten join-up actions with a downloadable CSV plan; communities; sources (D-WHEEL-01).
- **Change and delivery roles** (D-ROLE-02): assessment of 14 roles, 10 added to the role picker under "Change and delivery roles"; lifecycle cards with gate questions; RACI with phase filter and role highlight; service blueprint (5 lanes by 6 phases); four proto-personas with journeys. Supplier and information governance roles gained change duties.
- **Feedback** (D-FB-01): `knowledge/feedback.yaml`; feedback strip on every page; Give feedback section on Help us build this with the form status, questions, settings and set-up steps; Word question set in downloads; privacy notice updated.
- **Research:** checked the DMA for Government structure (10 topics, 6 themes, five levels), the DAMA-DMBOK2 revised edition (2024), NISTA replacing the IPA (April 2025), the KIM profession, The National Archives' IMA and the section 46 Code, and Microsoft Forms pre-filled links.
- **Community:** added the Government Knowledge and Information Management Profession and The National Archives' information management.
- **Docs:** decisions, changelog, README, user guide (page and Markdown), FTIR spec, operating model, equality and data protection screening, user research bundle (personas and hypotheses 5 to 7), architecture section 12.
- **Fixed after the CI accessibility check:** striped table rows used a light fallback colour on the two pages that carry their own colour tokens, so dark mode had light-on-light rows (baseline, NDL assurance). Stripes now use a theme-aware overlay defined in the shell. Also fixed in this release: two YAML values lost to unquoted commas and colons (caught by the knowledge tests), and tables no longer hyphenate words.

## 2026-11-05 — v2.8.0: easier tables and signposting, site map, Ask the Commons, sharing and reuse

**Built**
- **Visual layer in the shell (D-VIS-01):** 8-hue palette for light and dark; group colours on menu panels, page labels and page navigation; section hues on heading icons, cards, disclosures, callouts and the On this page list; KPI accents.
- **Tables:** column fitting script (tight, medium, wide, extra-wide), scaled to fit on wide screens; tinted wrapping headers; zebra and hover rows; wide tables extend beside the reading column at 1260px and up; scroll shadows and a sideways hint; sticky headings for tables over 25 rows.
- **Navigation aids:** reading progress bar, Top button, previous and next links with group dots (D-NAV-03), site map page, `sitemap.xml`.
- **Tooltips:** shared accessible tooltip; acronyms on first use (`knowledge/acronyms.yaml`, 43 entries); icon-only buttons; level badges and New/Updated flags; `title` attributes converted.
- **Ask the Commons (D-AI-02):** retrieval over 1,300 passages in the browser, synonym list, answers quote the source with links; "not found" goes to the contact form.
- **Use the Commons your way (D-REUSE-01):** `knowledge/reuse.yaml` (8 routes, 4 AI options, guardrails, customisation); route finder; comparison table; embed code builder with contrast check; API list read live from `api/index.json`; MCP set-up and tools read from `dqkit.mcp_server.TOOLS` at build time.
- **Share this page (D-SHARE-01)** on every page; embed mode; `?search=` deep links; footer links.
- **Docs:** user guide page (Finding your way, six tutorials, tour list), `docs/USER-GUIDE.md`, CHANGELOG, README, releases, architecture section 10.

**Checked**
- Palette contrast: every hue on its tint 4.9:1 or more (light) and 5.8:1 or more (dark); on page backgrounds 5.3:1 or more.
- 191 tests pass (11 new in `tests/test_reuse_nav.py`); two-engine parity 37 of 37; content health 0 errors, 0 warnings.
- Visual inspection of all 40 pages at 1366, 1100, 768 (dark) and 375px; per-page probe in light and dark: no script errors, no sideways page scroll. Fixed during inspection: site map tiles squeezed by a shared link rule; share button insertion on pages whose title is nested; links in card headings now at least 24px tall; easy read summaries missing on two pages. After the first CI accessibility run: tooltip conversion no longer adds names to table cells and other non-interactive elements (axe aria-prohibited-attr), the New/Updated count uses hidden text instead of a label on a span, and the Ask conversation can be scrolled by keyboard.
- Tours: every tour runs to the end and adds the shared steps where the page has them; tooltip shows on hover and focus, closes with Escape.
- Remaining inspection notes (not faults): output areas that stay empty until you run a tool; a few links in lists and survey checkboxes under 24px that meet WCAG 2.5.8 by spacing; the models swimlane diagram and home carousel scroll inside their own frames.

## 2026-11-05 — v2.7.0: catalogues and quality tools, integration and buying

**Asked for:** content and guidance on integrating data catalogue software with data quality software (same or different vendors), resources for finding out more, help for RFI, RFP and wider procurement, and avoiding vendor lock-in through bundles and commercial barriers.

**Researched (5 November 2026):** vendor documentation and announcements for Alation, Atlan, Collibra, Informatica, Ataccama, IBM, Precisely, Qlik Talend, Microsoft Purview, Google Knowledge Catalog, AWS Glue Data Quality and SageMaker Catalog, Databricks Unity Catalog, Snowflake Horizon, DataHub, OpenMetadata, data.world, Great Expectations, Soda and observability tools; ODCS v3.1, OpenLineage, Iceberg REST, Polaris and Unity Catalog open source; Procurement Act 2023, G-Cloud 15 and the Government Commercial Agency, Technology Code of Practice, Open Standards principles, DDaT Playbook, CMA cloud investigation and March 2026 actions, EU Data Act switching rules, the Commons Science, Innovation and Technology Committee report of 3 June 2026, EDM Council CDMC. One false claim (an acquisition that did not happen) was found in an AI-generated vendor profile and excluded.

**Built:** `knowledge/catalogue-integration.yaml`; `catalogues.html` with pattern explorer, depth ladder, filterable product table with side-by-side comparison, lock-in checker (statements, score, risks, clauses, questions), question builder (CSV and Markdown downloads), proof-of-concept and exit checklists, buying route and resources; clause builder deep links; links from Tooling, Buying and suppliers, home capability map and capabilities C3 and C12; search entries.

**Checked:** knowledge tests (6), full suite, browser tests of every control and the hand-off to the clause builder, phone width (long links now wrap), page probe on every page.

## 2026-11-04 — v2.6.0: menu fixed, visual inspection, models made interactive and joined up across the Commons

**Asked for:** fix the first menu running off screen; run a general visual inspection; update the Commons with the new capability, data model and workflow content, as intuitive, dynamic and interactive as possible, with visual navigation.

**Fixed**
- The "1 Start" panel was anchored to the right of its tab and ran off the left edge. Panels now open under their tab and shift to stay on screen (a name clash with the tour's own `place` function first stopped this working; renamed `placePanel`).
- The top bar was wider than the window between 1001 and 1140px, and the brand name shrank to nothing on desktop (a lone "D" on phones). The bar row is now 1360px wide, the full menu shows from 1300px, the brand doesn't shrink, and phones show the logo only (still named for screen readers).
- Visual inspection of all 36 pages at 4 sizes (1366, 1100, 768 dark, 375): sideways scrolling at 320px from an unwrappable chip; controls under 24px. Fixed with shared rules in `base.css`.

**Built**
- Models page: clickable capability map with principle filter and detail panel; workflow player (Play, Previous, Next, role highlight, fit to width, list view, keyboard); record explorer with link lines and fields; deep links for capabilities, workflows, steps and records.
- Home "Find your way by capability"; roles "Your steps in the data quality workflows"; playbook stages link to workflow steps; search and the knowledge graph include capabilities, records and steps.
- Model 1.1.0: navigation fields, validated; Visio shape data and BPMN documentation carry the Commons page and playbook stage.

**Checked:** full test suite, model tests (20), page probe on every page, visual inspection rerun, browser tests of every new link. Axe runs in CI (npm was unreachable locally).

## 2026-11-04 — v2.5.0: capability and data models, Visio process map, BPMN workflows; open actions closed

**Asked for:** act on all recommendations and close open actions; create the data models behind the end-to-end data quality capability, importable into enterprise architecture tools; describe the capability overlaid with the Government Data Quality Framework and other guidance as a downloadable Visio process map; and the underlying workflows.

**Built**
- `models/dq-capability.yaml`: 12 capabilities (36 sub-capabilities), 22 record types with 177 fields and 17 reference lists, 5 workflows (54 steps), all traced to the DAM policy, critical data asset and metadata guidance, ownership model, DQAP steps 1 to 7, issues framework, GDQF principles, Code of Practice, QAAD and ICO.
- `scripts/build_models.py`: ArchiMate exchange XML and Archi CSV, UML XMI, PostgreSQL DDL, JSON Schema, OWL Turtle, data dictionary, capability-guidance matrix, Mermaid ERD (and SVG), an 8-page Visio map (capability map with GDQF overlay and lifecycle band, 5 swimlane workflows, information model, guidance key; shape data on every shape; glued connectors), 5 BPMN 2.0 files with lanes, data objects and diagram layout, plus a PDF of the map.
- Portal page *Capability and data models* (Manage and improve): downloads by tool, capability map with principle filter, map previews, text version of every workflow, searchable information model, import steps, guidance key; one zip of everything.
- `tests/test_models.py` (19 tests) and `build_models.py --check` in CI.
- Recommendations closed: every GitHub Action pinned to a commit SHA (Scorecard); Metadata Weaver checks access rights, security classification and publisher values; new UK GEMINI profile for geospatial assets; `scripts/apply_settings.sh` for the settings only the owner can change (ruleset, secret scanning options, private vulnerability reporting, immutable releases, release tags).

**Found and fixed while building:** unquoted commas in the YAML silently split step names; the generator now refuses unexpected fields. Mermaid HTML labels didn't show outside browsers; the SVG now uses plain text.

**Checked:** model tests, the full test suite, two-engine parity, content health, the portal build and a browser check of the new page; the Visio file rendered page by page in LibreOffice.

## 2026-11-04 — v2.4.0: conformance with government guidance; GitHub supply-chain features

**Asked for:** which other GitHub features and workflows should be enabled; whether the portal's templates conform fully to the Government Data Quality Framework, the DQAP implementation guide, the DAM policy and other relevant guidance.

**Found and fixed**
- DQAP workbook missed parts of steps 1, 2, 4, 5 and 6 (DQAP link, users and needs, review dates, goals, resolution options, costs, communication plan, target and actual resolution dates). All added, with a 7-step checklist tab.
- Playbook rule template used 1 to 5 scales (the issues framework uses 1 to 4); register, issue log, plan and annual review templates lacked purposes, IAO, source data set, successor and review fields. Fixed.
- CDA return lacked purposes, ownership and review fields; UK CDA profile had expires and supersededBy as recommended rather than mandatory. Fixed in both engines (parity 37 of 37).
- GOV.UK issues framework table 4 contradicts its own band rule for a 97.5% target: recorded (IF-5) for the GDS data quality team.
- Added dependency review, PR labels, first-time welcome, release SBOM and signed provenance, CITATION.cff, SUPPORT.md, Q&A link; settings baseline extended.
- `docs/CONFORMANCE.md` written; two GOV.UK sources and five requirements added to the registers.

## 2026-11-04 — v2.3.0: no claude.ai needed; the Commons runs on GitHub alone

**Asked for:** remove the portal's dependency on claude.ai, because most target users have no licence for it; the Commons must be self-sufficient on GitHub's features combined with the portal's own.

**Built**
- Removed every claude.ai call (shared store, sign-in, downloads, model) from 16 pages, the shell and the build; removed the claude.ai build mode; a test now fails if any page calls claude.ai.
- GitHub issue forms for each survey and for maturity sharing, generated from the knowledge base (`scripts/gen_issue_forms.py`, checked by a test); survey forms carry no free text.
- Build-time reading of published contributions, survey answers and maturity shares (`community()`), with totals and the benchmark computed at build time and counts under 5 hidden; the publish workflow runs daily and when the `published` or `withdrawn` label changes.
- Community, Library, Media and Events show published contributions; their forms finish on GitHub. Build page: votes are 👍 reactions; wishes and contact are GitHub forms; the in-portal inbox and moderation queue are gone.
- Rules assistant: plain English to rules with fixed patterns (identifiers, future dates, uniqueness, ranges, allowed values, inclusion, freshness, outliers, required fields), framework and scoring look-ups, and an optional prompt to copy for an approved AI tool.
- Privacy notice, known problems, user guide, architecture, screening and the transparency record (now version 2.0: no model) updated.

**Checked:** tests, parity, browser checks of the assistant, survey hand-off (opens the right pre-filled form), benchmark, and every changed page with no script errors.

## 2026-11-03 — v2.2.0: portal connected to GitHub, outstanding portal items closed

**Asked for:** deal with any remaining outstanding, open or pending items described in the portal and its roadmap, and connect them and every other portal feature to the matching GitHub features and workflows.

**Built**
- Map of every portal feature to its GitHub counterpart (`github.html#map-h`); `window.DQP_GITHUB` helper; pre-filled GitHub fallbacks on Community, Library, Media, Events, wishlist and commissions; contribution form extended (events, blogs, videos, podcasts, details).
- Roadmap computed from the backlog and mirrored as milestones with a needs-people label (`backlog_to_issues.py --sync`); backlog rows show issue, state and votes; GitHub wishlist with thumbs-up votes away from claude.ai.
- Discussion forms (ideas, Q&A, show and tell); co-design and case studies point to them.
- Routines: fact sampling (quarterly workflow), source diffing (monthly link check with cached fingerprints), inclusion review on every release, release assets include the offline portal; routine list updated (17 running, 1 on demand).
- Stale text fixed: operating model (GitHub live; Jira and Confluence are dry runs until secrets are added), pipeline status, Weaver next steps, videos note. Commission contact field removed.

## 2026-11-03 — v2.1.0: search, page drawer, plain English summaries, backlog cleared where it can be

**Asked for:** deal with every issue in the backlog; contact by form only, everywhere, never an email address; no decks or films in any repository unless asked; act on every recommendation that needs no intervention, and take over ongoing maintenance; a retractable page drawer with collapsible sections and flags for new or changed content; search across the portal; more contextual icons, visual elements and motion; link to and learn from the GitHub Repos Asset Catalogue.

**Built**
- Shell: "On this page" drawer (sections from each page's headings, scroll position highlighted, expand or collapse all), collapsible sections, New and Updated flags measured against v2.0.0, a contextual icon on every section heading, search dialog (`/` or Ctrl+K, arrow keys, highlighted matches) over 1,000+ entries, gentle reveal motion for content coming into view (off with reduced motion).
- "In short" plain English summary on every page (`knowledge/easy-read.yaml`); offline zip of the whole portal; page footers show the last change with a link to its history.
- Toolkit: `outlier` check (IQR or z-score) in Python and JavaScript; `dqkit/numbers.py` so numbers read the same whatever the pandas version (pandas cap lifted); `dqkit/linkage.py` for record linkage quality and fairness; GSS geography value sets.
- Weaver: CSVW and Frictionless inputs; GeoDCAT-AP and StatDCAT-AP outputs; profile checks for DCAT-AP, GeoDCAT-AP, StatDCAT-AP and the UK CDA properties.
- Contact: `0-contact.yml` issue form, pre-filled from the portal; email fields and references removed everywhere; tests enforce it. Decks and films blocked by `.gitignore` and a test.
- Operations: ATRS record for the AI assistant; moderation guide and daily Triage workflow; Internet Archive snapshots in the link check; freshness checks for events; Repository health workflow and settings baseline; credential, private-link and marking scan with a self-test; Fabric notebook and HTTP service for Power Automate.
- Prepared and kept open (need people): research kit, accessibility audit brief, translation pack and exporter, co-design time zone planner, Crown Dependency packs, UK metadata model alignment, live tenant trial.
- Linked the GitHub Repos Asset Catalogue from the README, the GitHub page and the tooling page.

**Checked:** full test suite; two-engine parity (37 of 37 cases, including new outlier, number, CSVW, Frictionless and profile cases); self-check; browser probes of the drawer, search, collapsing, the planner and the Weaver profiles with no script errors.

## 2026-11-03 — v2.0.0: journey-ordered portal, GitHub introduction, professions, privacy clean-up

**Asked for:** final verification and polish; a GitHub introduction for newcomers, linked to the Commons' background and aims; a more intuitive page order for beginners to experts; connections to personas, the GDaD framework and every profession's framework, the UK nations and international frameworks; a README for three audiences; remove the CDO Council brief and anything else that should be private; check any partly verified sources in full.

**Built**
- `github.html` (Get started) and About page background, rationale, goals and outcomes.
- `professions.html` from `knowledge/professions.yaml`: 12 capabilities, 26 frameworks read at source (GDaD, Analysis Function, GSG, GES, GORS, GSR, Policy, Finance, Commercial, Project Delivery, Counter Fraud, GKIM, Civil Service Skills Taxonomy, the Introduction to Data Quality course, LGA, NHS England, Scotland, Wales, NISRA, JNCC, SFIA 9, ISO 8000-150, APS, Canada, Stats NZ, US Federal Data Strategy), personas and a levels crosswalk.
- Journey menu with level badges and automatic breadcrumbs; home page journey strip; shorter header brand.
- README for beginner, intermediate and advanced readers.

**Fixed:** the check page's rules reader failed when a CDN was blocked (js-yaml now bundled); Google Fonts removed; target sizes for sliders, date fields and heading links; GDaD links and skill names (the framework moved address; no standalone data quality skill exists); framework counts.

**Removed (D-POL-02):** CDO Council brief; unconfirmed dates and the countdown; Council and GDS advice; the internal CDA count; unpublished framework entries; the guidance crosswalk, survey review, tooling comparison and draft messages; `dqkit survey`. Kept in a private bundle.

**Verified:** no source is marked partly verified or not yet reviewed; BL-04 closed.

**Checked:** all tests pass; content health clean; a local probe (target size, contrast, ARIA, keyboard scrolling) is clean on all 35 pages; screenshots reviewed at desktop and phone sizes.


## 2026-11-02 — repository goes live on GitHub: CI fixed, accessibility fixed, maintenance automation

**Context:** the v1.6.0 history was pushed to `cyberdudeuk/dq-commons`, made public, and GitHub Pages turned on. The first automatic runs showed 4 of 6 workflows failing.

**Fixed**
- **Tests (also blocked the portal publish and content health):** CI installed pandas 3.1.0, which parses numbers differently from the version the browser engine copies; capped below 3.1 (D-CI-01). `odfpy` added to the declared dependencies.
- **Accessibility (24 serious axe findings):**
  - scrollable tables could not be reached by keyboard on phones: the portal build now makes every table wrapper focusable, with a role and a name (WCAG 2.1.1)
  - 13-pixel tick boxes and 17–23-pixel stacked links: now at least 24 × 24 pixels, in the shared page shell so it applies to every page (WCAG 2.5.8)
  - learn page: modules outside your pathway were faded to 55% opacity, which failed contrast on 35 elements; now a dashed card on a tinted background with a visible "Outside your pathway" label, so the difference is not shown by styling alone (WCAG 1.4.3, 1.4.1)
  - labels on plain `div` and `span` elements (rating bar, ticks and crosses, vote tallies, trail, example requests) now carry a role (WCAG 4.1.2)
- **Licence detection:** GitHub showed "NOASSERTION"; root `LICENSE` is now the exact MIT text and the OGL statement lives in `docs/CONTENT-LICENCE.md` (D-CI-03).
- **Actions:** moved off deprecated Node 20 actions (D-CI-02). The weekly pipeline's Pages publish now queues behind the main publish instead of colliding.

**Added:** Dependabot (weekly, grouped), CODEOWNERS, CodeQL security scanning, OpenSSF Scorecard (D-CI-04).

**Checked:** 145 tests pass locally. All workflow files parse. A local Playwright probe for target size, contrast and ARIA rules finds no problems on the pages axe flagged; the full axe run is confirmed by CI on push.

**Could not do from this session (proxy policy):** push version tags; change repository settings (description, website, topics, branch and tag rules). Steps are in the session summary and `docs/OPERATIONS.md`.

## 2026-10-30 — v1.6.0: for your role, CDO Council brief, gap register and Q-FAIR

**Built:** For your role page (13 roles, key dates, CDO Council brief, gap register of 20); Q-FAIR ratings in the toolkit and CDA return (11 new columns); shared effort model (`knowledge/effort.yaml`, `dqkit effort`, MCP `estimate_effort`); Q-FAIR fields and self-rating on the baseline page.

**Research used:** the DAM policy (checked 30 October: requires a DQAP or equivalent, no minimum metrics, no FAIR or Q-FAIR); the Q-FAIR blog and 2022 benchmark (six partner bodies, three-level qualitative scale, sector-wide ratings); Victoria's 2025 audit of critical data assets.

**Findings shown honestly:** the illustrative NDL portfolio rates Good on quality (8 of 8) but Attention required on accessible, interoperable and reusable, because those fields aren't recorded.

**Checked:** all tests pass; Python and portal effort model agree (7,465 person-days on the default 56-day case); new pages have no errors, no sideways scroll and no accessibility findings on desktop light and phone dark.

## 2026-10-30 — v1.5.0: playbook in the toolkit, automatic publishing and releases

**Built:** `dqkit playbook init | status | guide` and the MCP tool `playbook`; a progress report download and toolkit commands on the playbook page; GitHub Pages and release workflows; `scripts/release_notes.py`; `tests/test_playbook.py` (6 tests).

**Fixed:** three playbook steps showed as "[object Object]" because "word: text" in YAML became a mapping (found by the new CLI); version numbers in `pyproject.toml`, `dqkit/__init__.py` and the MCP server had drifted (1.1.0, 0.1.0, 1.2.0) and now match the release record.

**Checked:** 137 tests pass; parity 37 of 37; content health clear; browser checks on all 32 pages.

**GitHub:** the repository exists with a starter LICENSE commit; local history was joined to it with a normal merge (no force push). Pushing was refused because the repository isn't yet in this session's authorised sources.

## 2026-10-30 — v1.4.0: data quality management playbook, horizon scan, every source verified

**Built:** Data quality management playbook for critical data assets (page, YAML source, generated document, 6 CSV templates, knowledge graph lineage flow). `scripts/build_playbook_doc.py` with a CI check. A third verification state ("Not publicly available") with a filter on the frameworks page and dates on every card.

**Research:** 86 previously unverified sources read at source and corrected where needed (9 links replaced, 5 dimension maps re-keyed, 2 frameworks marked not publicly available, 1 substitute source explained). October 2026 horizon scan: 10 new library items and 2 home page slides, each read at source. ODCS v3.1.0 confirmed as the version the toolkit already writes and validates.

**Fixed:** the content health counter missed single-quoted YAML values, so it under-reported verification (it now reports 154 of 154 sources read in full); duplicate library title; empty-link warnings.

**Checked:** all tests pass; parity 37 of 37; content health 0 errors, 0 warnings; browser checks on all 32 pages in desktop light and phone dark, with the playbook's checklist, stage navigation and jurisdiction finder exercised; graph is one connected component (468 nodes, 1,092 relationships).

**Not yet possible here:** the external link checker and the axe-core CI run need network access this sandbox doesn't have (both run in GitHub Actions on push). GitHub push still waiting for access.

## 2026-10-15 — v1.3.0: knowledge map, events, skills and training, releases, logo, build bundle

**Built:** Knowledge map (glossary, thesaurus, data dictionary, taxonomies, ontology, interactive graph with trail, path finder, lineage and traceability); knowledge graph module, CLI and MCP tool, with SKOS/OWL exports; Events page; Skills and training page; Commons logo, favicon and "What is a Commons?" panel; What's new drawer and menu flags driven by `knowledge/releases.yaml`; the standalone solution build and development bundle.

**Research:** 5 upcoming events and 13 training entries checked against providers' pages where marked; organisers' contact emails seen during research were not copied.

**Checked:** all tests pass; parity 37 of 37; content health clear; browser checks on all 31 pages in desktop light and phone dark; graph has no dangling links and is one connected component.


## 2026-10-15 — v1.2.1: international packs, provenance, freshness issues, accessibility CI

**Built:** UN NQAF and IMF DQAF packs (14 packs now); a "content last reviewed" line on every page; the weekly content health run now opens and closes a GitHub issue; an axe-core accessibility workflow; the v1.2 architecture section with a diagram. Retired one stale news slide.

**Checked:** 118 tests pass; parity 37 of 37; content health 0 errors, 0 warnings.

**Not yet possible here:** the axe-core workflow couldn't be run in this sandbox (the npm registry is unreachable); it runs on the first push. GitHub push still waiting for access.


## 2026-10-15 — v1.2.0: weaver, world, help us build this, self-checks

**Built**
- Metadata Weaver in Python and the browser, with a portal page, CLI, MCP tool and parity cases. Contract validation and change control with breaking-change detection.
- UK and the world page: Crown Dependencies, Overseas Territories, Commonwealth and 18 international partners.
- Help us build this page: roadmap, backlog, wishlist and votes, co-design, charter, rules, safeguards, contributors, GitHub resources, trust routines and a contact form with no published email.
- Backlog-to-issues script and workflow; charter and contributors docs generated from the same YAML; code of conduct.
- Content health self-check and workflow; GOV.UK blog features; icon set; new footer with licences, notices and colophon.

**Checked:** 116 tests pass; parity 37 of 37. Content health: no errors after fixes.

**Privacy scan:** repository, history and built portal scanned for emails, phone numbers, identifiers, tokens, keys and security markings. Found: a personal email as the git author on every commit (rewritten to a no-reply address before the first push) and an Atlassian site address (replaced with a placeholder). Test data uses example.org addresses and published specimen identifiers only.


## 2026-10-15 — v1.1.0: contracts, suppliers, legacy, front page, library and media

**Asked for:** close the gaps; data contracts and exports; older pages to v1.0; benchmarking; merge related work; commercial barriers, contract clauses and supplier obligations so the burden isn't on the public sector; legacy and technical debt with MoSCoW; integration, interoperability, standards, guardrails and measures; then a front page with a hero carousel and spotlight, a curated content library with community publishing, a knowledge base and a media centre (blog, vlog, podcasts).

**Built**
- **Data contracts:** `dqkit contract` and the checker export and import ODCS, Table Schema, CSVW; GX and R validate exports in the browser; data profile; Excel, ODS, JSON and JSON Lines in the browser.
- **Govern pages:** Buying and suppliers (12 barriers, 8 principles, 20 clauses with a builder, tender scoring, RACI, lifecycle); Legacy and modernisation (data debt patterns, self-assessment, migration gates, MoSCoW, reconciliation tool); Interoperability and standards (6 layers, metadata Rosetta of 61 concepts, guardrails, requirements checklist, measures, related capabilities).
- **Front page:** news and insights carousel, spotlight (capability, case study, theme, workflow, topic, domain), latest items.
- **Library and knowledge base:** curated resources (64), 10 knowledge base articles with a reader, members' publishing through moderation.
- **Media centre:** blog (3 Commons posts), vlog and podcasts, with captions or transcript required.
- **Older pages:** context banners, group labels and tours on all six.
- **Accessibility statement and privacy notice** page.
- **Benchmarking:** opt-in anonymous maturity sharing; editors publish averages with groups under 5 hidden.
- **Content governance:** owner role and review date on every knowledge file; monthly link checker.
- **Merged work:** Standards Rosetta, DDaT role mapping, xAPI learning record export, MCP domain manifest for the NDL Civic Tech platform.

**Fixed along the way:** a comma silently split a value in the new interoperability file (caught by the guard test); banner colours invisible in one theme on older pages; library and media headings skipped a level; carousel Pause didn't pause after keyboard focus; slide dots below the 24px target size; survey saves could overwrite a shared maturity result.

**Checked:** all unit tests pass; parity 35 of 35 (now including contracts, exports and reconciliation); all 25 pages pass browser, layout and accessibility checks at desktop (light) and phone (dark).

**Not done here:** the GitHub push (the session's GitHub token is invalid), and live link checking (no internet from the sandbox).

## 2026-10-15 — v1.0.0: the Public Sector Data Quality Commons

**Asked for:** make it a general data quality hub for the whole public sector, not NDL or DAM specific; add international standards and crosswalks, tours, tutorials, a user guide, a wishlist, GitHub/Jira/Confluence links and an operating model, communities, surveys and commissions, member contributions, AI guidance with worked examples and case studies, and an AI assistant; fully accessible and inclusive.

**Built**
- **Rename and scope:** Public Sector Data Quality Commons v1.0.0. Mission, aims, 6 objectives, priorities and roadmap on a new About page.
- **Portal, 19 pages** in 5 groups, with a guided tour on 13 pages. New: About, User guide, Maturity self-assessment, AI assistant, Frameworks and standards, Learn, AI for data quality, Scenarios (14), Community, Surveys and commissions, Operating model.
- **Toolkit:** identifier checks (10 schemes), value sets, 9 data sources, 12 packs, 30-framework registry, crosswalk conversion, MCP server for AI agents.
- **Checker:** identifier and value set options in the rule builder; rule library templates; takes drafts from the assistant.
- **Shared store** (artifact database) for contributions, wishlist votes, survey answers and commissions, with access rules; wishlist seeded with backlog stories XDMH-211 to 222.
- **Integrations:** issue forms, PR template, CONTRIBUTING, SECURITY; backlog sync to Jira; docs to Confluence; `docs/OPERATING-MODEL.md`, `docs/USER-GUIDE.md`.

**Fixed along the way**
- 4 GitHub issue forms had invalid YAML (GitHub would have rejected them).
- 4 knowledge entries lost text after a comma (for example principle P1's title). A test now guards this.
- Panels marked hidden (editor-only moderation, survey admin, maturity results) were visible because page styles overrode `hidden`. Fixed globally and now tested.
- The crosswalk table caused sideways scroll on phones.
- Some new text said the browser checker reads Excel and ODS; it reads CSV (the Python toolkit reads the rest). Corrected.

**Checked:** all Python tests pass; parity 33 of 33; all 19 pages render with no script errors, no sideways scroll and no findings from the accessibility checks at desktop (light) and phone (dark); access rules tested at viewer and contributor level.

## 2026-10-15 — v0.4.0: one data quality portal, run by a pipeline

**Asked for:**
- Merge all the data quality artefacts into one portal (the project lead chose a separate portal).
- Run the kit as a workflow (the project lead chose GitHub Actions).
- Find and fix the remaining gaps.

**What was built**
- **Pipeline:**
  - The portfolio runner and starter-rules suggester (started in the previous session) were finished and tested.
  - New: the CDA return export.
  - The weekly workflow now has a portal to publish.
- **NDL Data Quality Portal:** 8 pages with one top bar, skip link and footer, built from `portal/src/` by `scripts/build_dq_portal.py`.
  - **New pages:**
    - home: role routes, live deadline, status
    - pipeline status: trust mix, assets with trend, issues, changes, escalations, catalogue, downloads
    - check your data: in-browser checker, rule builder, copy to DQV or DQAP
    - share and learn: case studies
  - **Merged in:** NDL assurance (now rebuilt from pipeline outputs, identical to before), January baseline, guidance and tooling.
- **Other changes:**
  - The old standalone pages and the main portal copies now point to the new portal.
  - The main portal has a tile for it.

**Checked and fixed**
- **Parity check:** 30 of 30 cases pass. It found and fixed:
  - a crash on empty columns under pandas 3
  - inconsistent error wording
- **Rendering:** every page renders at desktop (light) and phone (dark) widths with no overflow and no script errors. The checker runs the example end to end.
- **Stale content fixed:**
  - test counts
  - a fixed "today" date and working-day count on the baseline page
  - the home page layout (a CSS specificity bug)
- **Tests:** 59 pass.

**Pending**
- GitHub push: no repository is attached, so the workflow and Pages are untested on GitHub.

## 2026-10-14 — v0.3.0 tooling and adoption material built in

**What came in:** further tooling and adoption material, shared privately (details held in the private repository).

**What was built**
- Control points per rule. Issue ageing, overdue escalation and recurrence, with a new Operations tab.
- Containment, corrective and preventive action types.
- A case study drafter (`--case-study`).
- Tests: 30 → 34, all passing.

**What was found:** 9 findings, shared privately with the material's owners.

**NDL results:** unchanged (no rules or data changed). Each chart now also has a draft case study.

**Pending:** GitHub push (no repository attached).

## 2026-10-14 — v0.1.0 first release

**What was built**
- **`dqkit`:**
  - The GOV.UK issues framework, implemented exactly.
  - 15 check types, including 2 inclusion checks.
  - A metadata assessment with 20 checks against published requirements.
  - DQV JSON-LD, DQAP CSV, Great Expectations and R validate outputs.
  - A command line.
- **Vocabulary:** 8 dimensions and 43 issue types, in CSV, SKOS Turtle and JSON-LD.
- **Metadata model extension (proposal):** LinkML, JSON Schema, SHACL and an example.
- **NDL assessment:**
  - 84 curated pages harvested from data.gov.uk and assessed.
  - 8 chart data files checked with 49 rules.
  - Report and dashboard data.
- **Documentation:** PRD, theory of change, architecture, FTIR spec, user research bundle, screening and decisions.
- **CI:** a GitHub Actions workflow.

**Checked**
- 21 unit tests pass, including the issues framework's worked example and its Table 4 bands.
- The JSON Schema is valid, and the example validates against it.
- The CLI commands run end to end.

**Not done / limits**
- SHACL is not machine-validated, because no RDF tooling was available in the build environment.
- LinkML generators were not run, so the JSON Schema and SHACL are hand-written.
- GitHub push is pending: this session has no repository attached for write access.
- Not tested with users.

## 2026-10-14 (later) — artefacts published and portal updated
- Published the NDL Collections Assurance artifact. Added a status table to the DQ Tooling Atlas, and a "with dqkit" option to the CDA effort model.
- Portal v2.1.0: `scripts/portal_add_pages.py` adds two pages and updates the menu on all 20 pages.
- Copied the research note into `docs/DQ_TOOLING_RESEARCH.md`.

## 2026-10-14 (evening) — v0.2.0 existing guidance built in
**Trigger:** existing guidance, some of it shared privately (details held in the private repository).

**Built**
- **An issues framework page** with a live calculator.
- **`framework.py`:**
  - target policies low, mid and high, with low as the default (D-021)
  - error rates in words ("1 in 40 records")
  - tests for the band calculation
- **`trust.py`:** IOPC-style trust level (D-022). **`pathway.py`:** decision-tree route (D-023).
- **`workbook.py`:** a filled-in 10-tab DQAP workbook, plus run history (D-024). The Causes tab has an addressability column.
- **Vocabulary:** 3 ESS "plus" dimensions (relevance, coherence and comparability, accessibility and clarity). **Model:** `trust_level`.
- **NDL rule files:** marked as external data with no influence. Assessment re-run; DQAP workbooks written for all 8 charts.
- **Portal v2.2.0:** new issues framework page; NDL assurance page shows trust levels.

**Checked:** 30 tests pass. The model schema and example are valid. New pages have no errors and no sideways scroll at 1280 px or 400 px.

**Privacy:** the source documents name individuals. No names are copied into any output (D-013).
