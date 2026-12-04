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
      Weekly run. Re-measure the National Data Library portfolio. Then take up to 40 in-scope assets not
      yet in the DQAP register, in the order in your instructions (top 75 services and journeys first),
      plus any asset whose open issue in the ledger is more than 4 weeks old. Find each one's DQAP or
      equivalent with evidence, measure it, draft a DQAP where none is found, write the report and
      outputs, and update the ledger.
    max_iterations: 3
    rubric:
      type: text
      content: |
        # Weekly DQAP coverage rubric (starter: tune the criteria)
        1. /mnt/session/outputs/ holds report.md, report.docx, dqap-register.csv, a dqap-drafts/ folder and a results/ folder.
        2. The report opens with DQAP coverage: counts for each status (DQAP published, Equivalent evidenced, No public evidence found, Not assessable), split by top 75 services, journeys and priority themes, with the change since the last run, and a table of coverage by life event and organisation stage.
        3. Every asset in dqap-register.csv has at least one in-scope reason, a DQAP status, and an evidence address or a list of where the agent looked.
        4. Every link between an asset and a service or journey has an evidence address or is marked "inferred".
        5. No asset is described as having "no DQAP" or as "non-compliant"; absence is reported only as "No public evidence found".
        6. Every asset with "No public evidence found" and a readable data file has a draft DQAP workbook in dqap-drafts/, labelled as a draft for the owner.
        7. Every NDL portfolio asset has a trust level that matches its dqkit results file exactly, and data.gov.uk results are marked provisional.
        8. A "Who could be missed" section gives, for every asset assessed, at least one inclusion finding or "none found" with what was checked.
        9. The report gives 3 to 5 prioritised actions, each with a suggested owner role and a GOV.UK issues-framework priority, putting gaps behind top 75 services and journeys first.
        10. No number, service, journey or link appears that is not in a dqkit results file or a cited source; blocked hosts and unreadable files are listed, not guessed.
        11. The report contains no personal data, says it reports public evidence and cannot confirm DAM Policy compliance, and states that this is a personal open project, not an official government product.
        12. The ledger in the memory store has been updated (dqap-register.csv, open-issues.md, and one new line in run-log.md).
---
