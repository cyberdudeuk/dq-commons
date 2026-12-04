# Scope lists for the agent

The agent reads these files to decide which data assets are in scope. They are plain CSV files: edit
them in a spreadsheet and commit them.

| File | What to put in it |
|---|---|
| `top-75-services.csv` | The government's top 75 services, copied word for word from the [Roadmap for Digital and Data annex](https://www.gov.uk/government/publications/roadmap-for-digital-and-data-2022-to-2025/transforming-for-a-digital-future-2022-to-2025-roadmap-for-digital-and-data#annex-top-75-services) (updated September 2023). `department_as_listed` is the name in the annex; `department_now` shows a later rename. `service_url` and `data_assets_known` are filled in as evidence is found. Each run, the agent checks GOV.UK for a newer list and reports any differences. |
| `whole-of-government-journeys.csv` | Journeys that cross departments. The rows are a **starter list to confirm**: change the `status` to `confirmed`, or delete rows that don't apply. |

The agent links a service or journey to a data asset only with evidence. It marks a link it inferred
as "inferred", so a person can confirm it.

**Why the top 75 matter for data:** the government's guidance
[Identify and record critical data assets](https://www.gov.uk/government/publications/identify-and-record-critical-data-assets/identifying-and-recording-critical-data-assets)
(April 2026) tells departments to prioritise data assets that support the government's missions and
their Top 75 services.
