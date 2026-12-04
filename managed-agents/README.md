# Data Quality Commons agent (Claude Managed Agents)

An agent that measures data quality with `dqkit` and writes a plain-English report, with an inclusion
lens: who could be missed by the data. Anthropic hosts it (Claude Managed Agents, in beta), so there is
no server to run. You pay for tokens and for session running time, and session history is kept until
you delete it.

It covers:

- **Part A:** the National Data Library portfolio (`portfolio.ndl.yaml`), the same 8 datasets the
  weekly GitHub pipeline measures.
- **Part B:** a rolling, prioritised sample of data.gov.uk. In order: master and reference data and
  official registers; children's, young people's and adult social care; household income; NDL
  kickstarter projects; the government's priority missions. A ledger remembers what has already been
  assessed, so each run continues where the last one stopped.

Results from data.gov.uk are **provisional**: the rules are drafted automatically and need a data
steward's review.

## What is in this folder

| File | What it is |
|---|---|
| `agents/dq-report-lead.md` | The lead agent (Claude Opus 5.5): plans the run, writes the report. Its instructions are the Markdown text. |
| `agents/dq-dataset-assessor.md` | A cheaper worker (Claude Sonnet 5.5) that assesses one dataset at a time |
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

Reports are saved in `agent-outputs/<session id>/` (not committed). Every session also has a live view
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
- **Priorities:** edit the priority list in `agents/dq-report-lead.md`.

This is a personal, open project. It is not an official government product.
