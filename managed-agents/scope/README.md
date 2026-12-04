# Scope lists for the agent

The agent reads these files to decide which data assets are in scope. They are plain CSV files: edit
them in a spreadsheet and commit them.

| File | What to put in it |
|---|---|
| `top-75-services.csv` | The government's top 75 services. **Empty for now.** Until it is filled in, the agent looks for the official published list on GOV.UK, uses it only if it can cite it, and says in each report that this file needs filling in. |
| `whole-of-government-journeys.csv` | Journeys that cross departments. The rows are a **starter list to confirm**: change the `status` to `confirmed`, or delete rows that don't apply. |

The agent links a service or journey to a data asset only with evidence. It marks a link it inferred
as "inferred", so a person can confirm it.
