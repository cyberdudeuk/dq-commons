# Data Quality Commons agent (Claude Managed Agents)

**The aim:** every in-scope public data asset has a Data Quality Action Plan (DQAP), or an equivalent
data quality assurance process, as the Data Asset Management (DAM) Policy requires.

This agent works towards that aim. It finds the assets that matter, looks for evidence of a DQAP or an
equivalent, measures them with `dqkit`, gives owners a **draft DQAP** where none is found, and tracks
coverage week by week. Anthropic hosts it (Claude Managed Agents, in beta), so there is no server to
run. You pay for tokens and for session running time, and session history is kept until you delete it.

**In scope**, in this order:

1. Assets behind the government's **top 75 services** (`scope/top-75-services.csv`)
2. Assets that support **whole-of-government journeys and life events**: GOV.UK's step-by-step journeys,
   20 cradle-to-grave life events for people and households, and 9 lifecycle stages for organisations
   (`scope/whole-of-government-journeys.csv`, `scope/life-events-and-lifecycles.csv`)
3. **Priority themes:** reference data and registers; children's, young people's and adult social care;
   household income; NDL kickstarter projects; the priority missions
4. The **National Data Library portfolio** (`portfolio.ndl.yaml`)

Within that order, the agent first looks at assets used by services that people in vulnerable
circumstances depend on.

**Each asset gets one DQAP status:**

- **DQAP published:** with the address where it's published
- **Equivalent evidenced:** for example official statistics accreditation, or an NHS data quality
  statement, with the address
- **No public evidence found:** with where the agent looked
- **Not assessable:** with the reason

The agent never says an asset has "no DQAP" or is "non-compliant". Only the asset's owner can confirm
that. Results from rules drafted automatically are marked **provisional**.

## What is in this folder

| File | What it is |
|---|---|
| `agents/dq-report-lead.md` | The lead agent (Claude Opus 5.5): decides scope, writes the report and DQAP register. Its instructions are the Markdown text. |
| `scope/` | The top 75 services, GOV.UK services, journeys and life events the agent reads, and `build_scope.py`, which rebuilds them from GOV.UK's public APIs (see `scope/README.md`) |
| `agents/dq-dataset-assessor.md` | A cheaper worker (Claude Sonnet 5.5) that handles one asset at a time: evidence, measurement, draft DQAP |
| `environments/dq-commons-sandbox.yaml` | The sandbox, with internet access limited to PyPI, GitHub and public-sector hosts |
| `memory_stores/dq-agent-ledger.yaml` | The ledger that persists between runs |
| `deployments/weekly-dq-report.md` | The weekly schedule (Monday 11:23 UK time), budget cap and checklist for "done" |
| `dq_agent.py` | Start an on-demand report, start the weekly report now, or check runs and download reports |

## Set up once

You need a Claude Console account (separate from claude.ai) and the `ant` command-line tool, version
1.40.0 or later. Check your version with `ant --version`.

1. Sign in: `ant auth login` (opens your browser). Or set `ANTHROPIC_API_KEY` instead.
2. From this folder, preview what will be created. This changes nothing:
   `ant apply --dry-run -v agents/dq-report-lead.md agents/dq-dataset-assessor.md environments/dq-commons-sandbox.yaml memory_stores/dq-agent-ledger.yaml deployments/weekly-dq-report.md`
3. If the preview looks right, create everything by running the same command without `--dry-run -v`.
   It asks you to confirm first.
4. Commit the `claude-lock.json` it writes. It holds the IDs, not secrets, and stops the next
   `ant apply` from making duplicates.

To change the agent later, edit its file and run step 3 again. The agent gets a new version.

## Use it

```sh
pip install -r requirements.txt
python dq_agent.py run-now                                  # test the weekly report now
python dq_agent.py check                                    # status, unblock, download reports
python dq_agent.py ask --focus "children's social care"     # on-demand, on a theme
python dq_agent.py ask --dataset <data.gov.uk dataset name> # on-demand, one dataset
```

Reports are saved in `agent-outputs/<session id>/` (not committed): `report.md` and `report.docx`, `dqap-register.csv`, and draft DQAP workbooks in `dqap-drafts/`. Every session also has a live view
in the Console. The script prints the link.

**About the weekly run:** nobody is watching it. If the agent's safety check can't decide about an
action, the action pauses. `python dq_agent.py check` denies paused actions (the safe default) so the
run carries on. Add `--interactive` to decide yourself.

## Switches you may want

- **Spending cap:** `budget` in `deployments/weekly-dq-report.md` ($30 a run to start with). For
  on-demand runs use `--budget`. Hitting the cap pauses the run; it doesn't lose work.
- **Many agents at once (dynamic workflows):** on, so dozens of datasets can be assessed in parallel.
  Every agent uses tokens. To turn it off, set `workflows: {type: disabled}` in
  `agents/dq-report-lead.md`.
- **A data host is blocked:** add its exact name to `allowed_hosts` in the environment file and run
  `ant apply` again.
- **Scope:** the lists are rebuilt from GOV.UK with `python managed-agents/scope/build_scope.py`, and the agent refreshes them at the start of every run and reports what changed. Review the stage mapping and the top 75 rows marked `weak … check` (see `scope/README.md`), and add `data_assets_known` as you learn them. The agent reads the latest copy on GitHub each run, so a merged change takes effect next run without `ant apply`.
- **Priorities:** edit the priority list in `agents/dq-report-lead.md`, then run `ant apply`.

This is a personal, open project. It is not an official government product.
