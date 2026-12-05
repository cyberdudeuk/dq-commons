# Critical data asset catalogue

A catalogue of the UK public sector's **candidate critical data assets**: every organisation in scope, the
data assets most likely to be critical, and, for every council in the UK, which critical data it holds and
whether it can be found. It is built from public sources only, and rebuilt every week.

> **Candidates, not designations.** Only the organisation that owns a data asset can designate it as a
> critical data asset, under [Identify and record critical data assets](https://www.gov.uk/government/publications/identify-and-record-critical-data-assets/identifying-and-recording-critical-data-assets)
> (Government Digital Service, April 2026). Everything here is inferred from public evidence, says what the
> evidence is, and is marked `candidate (inferred): not designated`.

## What it covers

| | Where it comes from | What you get |
|---|---|---|
| **Organisations** | Every organisation on GOV.UK, every publisher on data.gov.uk, and every council in the UK (Office for National Statistics codes) | 1,333 organisations in scope, each with what the guidance asks of it: mandatory for 341 live departments and arm's-length bodies, optional for public corporations, its own approach for devolved bodies, not required (but encouraged) for councils |
| **Journeys and services** | The agent's scope lists (`managed-agents/scope/`): the top 75 services, every GOV.UK service, 42 step-by-step journeys, 29 life events and organisation stages | 300 candidate assets: the service and case records behind each top 75 service and each national GOV.UK service, linked to their journeys and life events |
| **The whole of data.gov.uk** | All 61,164 datasets and 1,044 publishers (CKAN API) | Every dataset classified by the purposes it may support, then grouped into series and scored. 2,279 series are candidates, 156 of them strong |
| **Councils** | 32 critical data asset types that councils hold, from statutory data returns to open registers (`reference/local-authority-asset-types.yaml`), for all 398 councils and strategic authorities | 8,516 expected records, each found on data.gov.uk or marked as a gap |

Figures are from the build of 5 December 2026. `data/summary.json` always has the latest.

## What it shows (December 2026)

- **Half the bodies that must record critical data assets publish nothing on data.gov.uk.** Of 341 live
  departments and arm's-length bodies, 159 have any dataset there.
- **Councils' critical data is mostly invisible.** Councils do not have to follow the guidance, but many of
  their data assets meet its definition: data a council gives a government department so the department can
  do its job (children in need, looked-after children, homelessness, social care, council tax). For the
  median council, 6% of the asset types it holds can be found on data.gov.uk; 144 councils show none.
  Only 3 of 32 Scottish councils and none of the 11 Northern Ireland councils publish there.
- **The gaps fall hardest on people at risk.** 5,503 of the council gaps are in data about children in care,
  care leavers, disabled people, people who are homeless, survivors of domestic abuse and others who are
  most harmed when data is missing or wrong. Most of this data must never be open: the gap is a missing
  catalogue (metadata) record, not missing open data.
- **data.gov.uk's own metadata needs work** (measured with the Government Data Quality Framework):
  - 63% of datasets (38,789) record no licence.
  - "Last modified" dates are refreshed in bulk (8,866 records on 8 July 2026 alone), so they do not show
    whether data is current. Only 14,365 datasets were created, or cover a period, in the last 2 years.
  - 865 datasets are still listed under councils abolished in the 2019 to 2023 reorganisations.
  - The update frequency field is empty for every dataset through the API.
- **Measured against the UK metadata standards, every candidate falls short only on what its owner must
  say** (`check_standards.py`). No record reaches DCAT-AP-UK level 1 or meets the Metadata Exchange Model,
  because a contact point, a security classification and an update frequency can only come from the owner;
  1,666 also need a licence and access rights. Public evidence fills everything else except the owner of 33.
  The Metadata Exchange Model itself cannot record the owner of 322 candidates: its list of organisations
  leaves out councils (71) and bodies not on GOV.UK (86), and dates from May 2023, so it misses 165 newer
  GOV.UK organisations. Without a fix there, councils' critical data cannot be exchanged in the model at all.
- **Leaving care has no GOV.UK journey** (life event C04), so the looked-after children and care leavers
  return (council asset type LA05) is the main place their needs show in data. It is found on data.gov.uk
  for 6 of the 153 councils that hold it.

## Files

All in `data/` (built) and `reference/` (kept by hand). Every column is described in
`data/csv-metadata.json` (CSV on the Web).

| File | What it is |
|---|---|
| `data/organisations.csv` | Every organisation in scope: type, what the guidance asks of it, why it is in scope, its services, journeys and datasets, how good its data.gov.uk metadata is, and identifiers (GOV.UK, ONS code, opengovernment-uk register key, Org-ID, Wikidata) |
| `data/candidate-critical-data-assets.csv` | Candidate assets from top 75 services (`T75-`), GOV.UK services (`SVC-`), council asset types (`LA-`) and data.gov.uk (`DGU-`), with purposes, evidence, people at risk, and which required metadata is known or must come from the owner |
| `data/datagovuk-datasets.csv` | Every dataset on data.gov.uk: licence, dates, formats, purposes, whether it is a candidate. No descriptions and no contact details |
| `data/local-authorities.csv` | Every council: how many critical data asset types it holds, and how many data.gov.uk shows |
| `data/local-authority-asset-gaps.csv` | Every council and every asset type it holds: who it is shared with, whether it holds personal data, who is at risk, and found or gap |
| `data/cda-return-starter.csv` | A head start on the annual critical data asset return for the 246 strong candidates, in the layout of `dqkit/cdareturn.py`. Only what public evidence says is filled in |
| `data/candidates.dcat-ap-uk.json` | Every candidate as a [DCAT-AP-UK](https://github.com/cyberdudeuk/dcat-ap-uk) record (one per line). Never marked as a critical data asset: only owners designate |
| `data/candidates.mem.json` | Every candidate as a [Metadata Exchange Model](https://github.com/co-cddo/ukgov-metadata-exchange-model) Dataset record, as far as public evidence goes |
| `data/standards-conformance.csv` | Each candidate checked against both: what is missing, what only the owner can supply, what public evidence could fill, and the gaps the standards themselves cause |
| `data/standards-summary.json` | Counts of the same |
| `data/catalogue.jsonld` | Organisations and candidate assets as linked data (DCAT 3 and W3C ORG) |
| `data/purposes.skos.jsonld` | The guidance's seven purposes as a SKOS concept scheme |
| `data/summary.json` | Counts, sources, metadata quality findings and a fingerprint |
| `reference/local-authority-asset-types.yaml` | The 32 council asset types, with tiers, nations, purposes, who receives them, people at risk and a GOV.UK source for each |
| `reference/local-authorities.csv` | Every council and strategic authority, from ONS codes (`make_local_authorities.py`) |
| `reference/standards-applied.csv` | 33 digital, data, technology and cyber standards and how each is applied here |
| `reference/related-repositories.csv` | 66 repositories in co-cddo, gds-dtx, alphagov and cyberdudeuk connected to this work, with the evidence and a suggested next step |

## How candidates are chosen

**The purposes.** The guidance says every critical data asset fulfils one or more of seven purposes:
P1 public service delivery, P2 legislative, legal or contractual requirement, P3 defence, national
security and resilience, P4 policy development and evaluation, P5 official statistics, P6 public interest,
P7 fraud and error. Datasets are matched to purposes by words in their title and tags (`PURPOSE_WORDS` in
`build_catalogue.py`). For official statistics the guidance says to designate the source data, not the
statistics, and the candidate says so.

**data.gov.uk series.** Monthly or yearly releases of the same data are one asset, so datasets are grouped
by publisher and title with the dates taken out. Each series with a purpose scores points:

| Signal | Points |
|---|---|
| Supports one purpose (2 for two, 3 for three or more) | 1 to 3 |
| Reference data others build on (boundaries, addresses, codes, registers) | 2 |
| Its owner runs a top 75 service (the guidance says to prioritise these) | 2 |
| Its owner is part of a GOV.UK journey instead | 1 |
| National coverage | 1 |
| New or current: created, or covering, the last 2 years | 1 |
| Regular releases (6 or more) | 1 |
| Its owner must follow the guidance | 1 |

7 points or more is a **strong candidate**, 5 or 6 a **candidate**. The signals behind every score are in
the `signals` column.

**Services.** Every top 75 service is a strong candidate, because the guidance says to prioritise them.
Every other national GOV.UK service is a candidate. The guidance defines critical data assets as data shared
between organisations, so `shared_evidence` says when a service sits on a journey that crosses
organisations, and otherwise asks for the data sharing register to be checked.

**Councils.** Each asset type says which councils hold it (by tier and nation). A council is matched to its
data.gov.uk datasets, including those of councils it replaced, and each type is looked for by its keywords.

**Required metadata.** Every candidate is run through the Weaver's `uk-cda` profile (`dqkit/weaver.py`), the
11 properties [Recording metadata to describe critical data assets](https://www.gov.uk/government/publications/record-metadata-to-describe-critical-data-assets/recording-metadata-to-describe-critical-data-assets)
requires. `uk_cda_metadata_known` says how many public evidence already gives; `owner_to_supply` lists the
rest.

## Refresh it

```bash
python catalogue/harvest.py           # downloads the sources to catalogue/.cache/ (about 3 minutes, no key)
python catalogue/build_catalogue.py   # rebuilds catalogue/data/ (a few seconds)
python catalogue/check_standards.py   # checks it against DCAT-AP-UK and the Metadata Exchange Model (needs Node.js)
```

The standards check uses each standard's own rules, copied into `vendor/` so it needs no network:
DCAT-AP-UK's validator and profile (MIT, `vendor/dcat-ap-uk/`) and the Metadata Exchange Model's Dataset
slots, value lists and organisations (Open Government Licence, `vendor/ukgov-metadata-exchange-model/`).
To pick up a newer model, run `python catalogue/check_standards.py --refresh-mem PATH` with a checkout of
co-cddo/ukgov-metadata-exchange-model. To pick up a newer profile, copy `site_src/validator.js` and the
built `site/downloads/profile.json` from dcat-ap-uk.

The workflow `.github/workflows/cda-catalogue.yml` does this every Sunday night and saves the result only
when something changed. The Monday mirror then copies it to Microsoft Fabric OneLake
(`integrations/fabric/`), next to the opengovernment-uk register and the asset catalogue: join on
`register_id` or `gss_code`.

When councils change, run `reference/make_local_authorities.py` (it reads local copies of
github-repos-asset-catalogue and opengovernment-uk). When a council is abolished, add its data.gov.uk
publisher to `SUCCESSORS` in `build_catalogue.py`.

## Related work

- In this repository: `analytics/powerbi/datagovuk/` checks the same data.gov.uk records every day against
  12 data asset management checks, and this catalogue adds organisations, purposes and candidates; the
  agent (`managed-agents/`) reads the catalogue to choose what to assess; `dqkit/cdareturn.py` and the
  Weaver (`dqkit/weaver.py`) are reused for the return layout and the metadata check.
- In other repositories: `reference/related-repositories.csv` lists 66, with evidence. The closest are the
  [UK Cross-Government Metadata Exchange Model](https://github.com/co-cddo/ukgov-metadata-exchange-model),
  the [API catalogue](https://github.com/co-cddo/api-catalogue) (data services are data assets too),
  [alphagov/datagovuk](https://github.com/alphagov/datagovuk) (the National Data Library), the
  [opengovernment-uk](https://github.com/cyberdudeuk/opengovernment-uk) register,
  [ndl-pubsec-mcp](https://github.com/cyberdudeuk/ndl-pubsec-mcp), [dcat-ap-uk](https://github.com/cyberdudeuk/dcat-ap-uk),
  [dam-returns-pipeline](https://github.com/cyberdudeuk/dam-returns-pipeline) and
  [young-person-360](https://github.com/cyberdudeuk/young-person-360).

## What to check by hand

- **The rules are judgements.** The purpose words, the points and the 32 council asset types are the Data
  Quality Commons' view, not a government classification. Change them and run the build again.
- **Keyword matches can be wrong** both ways: a council may publish an asset under another name, or on its
  own website or [planning.data.gov.uk](https://www.planning.data.gov.uk/) rather than data.gov.uk. Gaps
  mean "not found on data.gov.uk", not "does not exist".
- **Owners from GOV.UK tags** include some former departments. In 2026 GOV.UK records the Department for
  Science, Innovation and Technology as split between the Cabinet Office, the Department for Business,
  Innovation, Science and Trade and the Department for Digital, Culture, Media and Sport (where the
  Government Digital Service now sits); owners follow GOV.UK.
- **Devolved administrations** have their own approaches to data sharing governance. Most council returns
  listed are for England; Wales, Scotland and Northern Ireland have their own equivalents, not yet listed.

## Privacy and security

- data.gov.uk records hold contact details. `harvest.py` never asks for them: datasets are fetched with
  CKAN's field list, and publisher records are cut down as they arrive. Dataset descriptions are used to
  classify and are not written out.
- No personal data, names, email addresses or security classifications are recorded. The build needs no
  key or secret.

## Licence

The catalogue is published under [CC BY 4.0](../docs/CONTENT-LICENCE.md), and the code under the
[MIT licence](../LICENSE). It is built from GOV.UK and data.gov.uk data (Open Government Licence v3.0), and
council codes from the Office for National Statistics (Open Government Licence v3.0; contains OS data
© Crown copyright and database right 2026).

`vendor/dcat-ap-uk/` is copied unchanged from [dcat-ap-uk](https://github.com/cyberdudeuk/dcat-ap-uk) (MIT,
licence alongside). `vendor/ukgov-metadata-exchange-model/mem-dataset.json` holds lists from the
[UK Cross-Government Metadata Exchange Model](https://github.com/co-cddo/ukgov-metadata-exchange-model) and
contains public sector information licensed under the Open Government Licence v3.0.
