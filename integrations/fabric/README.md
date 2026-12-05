# Microsoft Fabric

Two ways to use the Commons with Microsoft Fabric:

| File | What it does |
|---|---|
| `onelake_mirror.py` | **Mirrors a repository's open data into a Fabric lakehouse**, so it shows in the OneLake catalog. Runs by itself from GitHub. Shared by three repositories (below). |
| `dq_commons_fabric_notebook.py` | Runs Commons data quality rules on one of **your** lakehouse tables, inside Fabric. |

## Three repositories, one lakehouse

| Repository | Folder in the lakehouse | Tables start | Runs | Today |
|---|---|---|---|---|
| dq-commons | `Files/dq-commons/` | `dq_commons_` | on data changes, Mondays 07:43 UTC | about 240 files, 360 tables |
| [opengovernment-uk](https://github.com/cyberdudeuk/opengovernment-uk) | `Files/opengovernment-uk/` | `ogu_` | on data changes, Wednesdays 07:11 UTC | about 100 files, 130 tables |
| [github-repos-asset-catalogue](https://github.com/cyberdudeuk/github-repos-asset-catalogue) | `Files/github-repos-asset-catalogue/` | `catalogue_` | on data changes, Mondays 07:53 UTC | about 90 files, 100 tables |

Each repository says what to mirror, and each file's licence, in `.onelake-mirror.yaml` at its root, and has
its own `.github/workflows/onelake-mirror.yml`. The other two borrow this script from dq-commons's `main`
branch, so a fix here reaches all three. Together they put the register of public bodies, the catalogue
of government code and the data quality evidence side by side, ready to join in one place.

## What the mirror puts in your lakehouse

- **Files:** every data file the config lists, unchanged, under `Files/<repository>/` (same folders as on
  GitHub). For dq-commons: assessments, knowledge base, rules, standards packs, value sets, the data model,
  examples, the agent's scope lists (top 75 services, GOV.UK services, journeys, life events) and the
  data.gov.uk checks.
- **Tables:** everything shaped like a table becomes a Delta table, which Fabric lists in the OneLake catalog
  by itself: CSV, JSON Lines, and lists of records inside JSON, JSON-LD and YAML files. Names are the
  repository's prefix and the file path, for example `dq_commons_managed_agents_scope_top_75_services` or
  `ogu_docs_data_register`.
- **`<prefix>_mirror_manifest`:** one row per file: its size, fingerprint, licence, the tables made from it,
  the commit and the time.

Each run replaces every table, so the lakehouse matches the repository. Tables the mirror made for files
that have since gone are removed; it only removes tables listed in its own previous manifest. Values are stored as text (as the
toolkit reads them); column names are made safe for SQL (`Baseline (%)` becomes `baseline_pct`).
The repository is public and holds no personal data.

It runs when data changes on `main`, every Monday at 07:43 UTC, and when you press **Run workflow**.

## Set it up (once, about 20 minutes)

You need a Fabric capacity (a trial is fine) and permission to register an app in Microsoft Entra ID.
If your organisation manages these, ask your Fabric or Entra administrator to do steps 3 and 4.

1. **Workspace.** In Fabric, create a workspace (for example `DQ Commons`) on a Fabric or trial capacity.
   Use a normal workspace, not *My workspace*: an app can't be given access to *My workspace*.
2. **Lakehouse.** In that workspace: **New item → Lakehouse**, named for example `dq_commons`
   (letters, numbers and underscores only).
3. **App registration** (Entra admin centre → App registrations → New registration), named for example
   `cyberdudeuk-onelake-mirror`. No secret is needed. Open **Certificates & secrets → Federated credentials
   → Add credential → GitHub Actions deploying Azure resources**, and enter organisation `cyberdudeuk`,
   repository `dq-commons`, entity type **Branch**, branch `main`. Add two more credentials the same way,
   for the repositories `opengovernment-uk` and `github-repos-asset-catalogue`.
4. **Give the app access.** In the Fabric workspace: **Manage access → Add people or groups**, search for the
   app's name, choose **Contributor**. If it can't be found, or the run is refused, a Fabric administrator
   needs to allow service principals in the Admin portal (tenant setting *Service principals can use Fabric
   APIs*, for a security group that holds the app) and keep *Users can access data stored in OneLake with
   apps external to Fabric* switched on.
5. **Tell GitHub where to write.** On GitHub, in **each of the three repositories**: **Settings → Secrets and
   variables → Actions → Variables → New repository variable**, four times (the same values in all three).
   These are identifiers, not secrets:

   | Name | Where to find it |
   |---|---|
   | `AZURE_TENANT_ID` | Entra admin centre → Overview → Tenant ID |
   | `AZURE_CLIENT_ID` | the app registration → Application (client) ID |
   | `FABRIC_WORKSPACE` | the workspace name (or the id after `/groups/` in its web address) |
   | `FABRIC_LAKEHOUSE` | the lakehouse name (or the id after `/lakehouses/` in its web address) |

6. **Run it.** In each repository: **Actions → Mirror to Fabric OneLake → Run workflow** (dq-commons first:
   the other two use its script once it is on `main`). Then open the lakehouse: the
   tables appear under **Tables**, and in the **OneLake catalog**. Add a description, a domain or an
   endorsement there so others can find it.

To try it without Fabric: `pip install -r integrations/fabric/requirements.txt`, then, from inside any of
the three repositories, `python <path to dq-commons>/integrations/fabric/onelake_mirror.py --local out/onelake`
writes the same layout to a folder.

To add another repository: give it a `.onelake-mirror.yaml` (copy one of these, with its own `name` and
`table_prefix`), copy opengovernment-uk's workflow, and add a federated credential for it.
From your own computer, after `az login`: `python integrations/fabric/onelake_mirror.py --workspace "DQ Commons" --lakehouse dq_commons`.

## Ideas for next steps

- A Direct Lake semantic model on these tables, in place of the Power BI model's GitHub connection.
- Run `dq_commons_fabric_notebook.py` on departmental tables and keep its results beside these.
- Add the agent's DQAP register when the weekly run's outputs are saved to the repository.
