---
# Scheduled deployment, synced with `ant apply`: every Monday, a few hours after the
# "Data quality pipeline" GitHub workflow (06:17 UTC), Anthropic starts a session by itself.
name: Weekly DQ Commons report
agent: ../agents/dq-report-lead.md
environment_id: ../environments/dq-commons-sandbox.yaml
schedule:
  type: cron
  expression: "23 11 * * 1"      # Monday 11:23, UK time (an odd minute avoids the busy top of the hour)
  timezone: Europe/London
budget:
  type: limit
  max_list_cost: {amount: "3000", currency: USD}   # hard cap per run: $30.00 at list prices. Starter value: tune it.
resources:
  - type: memory_store
    memory_store_id: ../memory_stores/dq-agent-ledger.yaml   # if the dry run shows this path sent as-is, put the memstore_ ID from claude-lock.json here
    access: read_write
    instructions: Your ledger. Read it before choosing datasets; update it at the end of the run.
initial_events:
  - type: user.define_outcome
    description: >-
      Weekly run. Measure the National Data Library portfolio (Part A). Then assess up to 40 data.gov.uk
      datasets not yet in the ledger, in the priority order in your instructions, plus any dataset whose
      open issue in the ledger is more than 4 weeks old (Part B). Write the weekly report and outputs,
      and update the ledger.
    max_iterations: 3
    rubric:
      type: text
      content: |
        # Weekly report rubric (starter: tune the criteria)
        1. /mnt/session/outputs/ holds report.md, report.docx, coverage.csv, a results/ folder and a rules-drafted/ folder.
        2. The report opens with a summary of no more than one page, in plain English, with no undefined jargon.
        3. Every NDL portfolio asset has a trust level that matches the dqkit results file exactly.
        4. Every Critical or High issue is listed with its rule id, pass rate and how long it has been open.
        5. The data.gov.uk section lists every dataset assessed this run, grouped by priority theme, each marked "provisional".
        6. A "Who could be missed" section gives, for every dataset assessed, at least one inclusion finding or "none found" with what was checked.
        7. The report compares this run with the previous run in the ledger (new, fixed and worsening issues).
        8. The report gives 3 to 5 prioritised actions, each with a suggested owner role and a GOV.UK issues-framework priority.
        9. No number appears in the report that is not in a dqkit results file; blocked hosts and unreadable files are listed, not guessed.
        10. The report contains no personal data and states that this is a personal open project, not an official government product.
        11. The ledger in the memory store has been updated (coverage.csv, open-issues.md, and one new line in run-log.md).
---
