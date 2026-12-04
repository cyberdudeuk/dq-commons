"""Run and check the Data Quality Commons agent (Claude Managed Agents).

Three commands, run from this folder:

    python dq_agent.py ask --focus "children's social care"      # on-demand report on a theme
    python dq_agent.py ask --dataset <data.gov.uk dataset name>   # on-demand report on one dataset
    python dq_agent.py run-now                                     # start the weekly report now (a test run)
    python dq_agent.py check                                       # see recent weekly runs and download their reports

The agent, sandbox, ledger and weekly schedule are set up once with `ant apply` (see README.md).
This script only starts and follows sessions; it never creates an agent.

IDs are read from environment variables (DQ_AGENT_ID, DQ_ENV_ID, DQ_MEMORY_STORE_ID, DQ_DEPLOYMENT_ID),
or, if those aren't set, from claude-lock.json in this folder.
Sign in first with `ant auth login` (or set ANTHROPIC_API_KEY).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import anthropic

HERE = Path(__file__).resolve().parent
OUTPUTS = HERE / "agent-outputs"
BETA = "managed-agents-2026-04-01"
WORKSPACE = os.environ.get("DQ_WORKSPACE", "default")  # the workspace slug in your Console URL

LOCK_KEYS = {
    "DQ_AGENT_ID": "agents/dq-report-lead.md",
    "DQ_ENV_ID": "environments/dq-commons-sandbox.yaml",
    "DQ_MEMORY_STORE_ID": "memory_stores/dq-agent-ledger.yaml",
    "DQ_DEPLOYMENT_ID": "deployments/weekly-dq-report.md",
}

ON_DEMAND_RUBRIC = """# On-demand DQAP rubric (starter: tune the criteria)
1. /mnt/session/outputs/ holds report.md, report.docx, dqap-register.csv, a dqap-drafts/ folder and a results/ folder.
2. The report opens with DQAP coverage for the assets assessed: counts for each status (DQAP published, Equivalent evidenced, No public evidence found, Not assessable).
3. Every asset assessed has an in-scope reason, a DQAP status, and an evidence address or a list of where the agent looked.
4. No asset is described as having "no DQAP" or as "non-compliant"; absence is reported only as "No public evidence found".
5. Every asset with "No public evidence found" and a readable data file has a draft DQAP workbook in dqap-drafts/, labelled as a draft for the owner.
6. A "Who could be missed" section gives, for every asset assessed, at least one inclusion finding or "none found" with what was checked.
7. No number, service, journey or link appears that is not in a dqkit results file or a cited source.
8. The report contains no personal data, says it reports public evidence and cannot confirm DAM Policy compliance, and states that this is a personal open project, not an official government product.
9. The ledger in the memory store has been updated with the assets assessed.
"""


def setting(name: str) -> str:
    """An ID from the environment, or from claude-lock.json written by `ant apply`."""
    if os.environ.get(name):
        return os.environ[name]
    lock = HERE / "claude-lock.json"
    if lock.exists():
        with open(lock, encoding="utf-8") as f:
            resources = json.load(f).get("resources", {})
        for key in (f"./{LOCK_KEYS[name]}", LOCK_KEYS[name]):
            if key in resources and resources[key].get("id"):
                return resources[key]["id"]
    sys.exit(f"{name} isn't set and isn't in claude-lock.json. Run `ant apply` first (see README.md).")


def console_url(session_id: str) -> str:
    return f"https://platform.claude.com/workspaces/{WORKSPACE}/sessions/{session_id}"


def download_outputs(client: anthropic.Anthropic, session_id: str) -> Path:
    """Save everything the agent wrote to /mnt/session/outputs/ into agent-outputs/<session id>/."""
    folder = OUTPUTS / session_id
    folder.mkdir(parents=True, exist_ok=True)
    count = 0
    for f in client.beta.files.list(scope_id=session_id, betas=[BETA]):
        parts = [p for p in Path(f.filename).parts if p not in ("..", "/", "\\")]  # never write outside the folder
        target = folder.joinpath(*parts) if parts else folder / f.id
        target.parent.mkdir(parents=True, exist_ok=True)
        client.beta.files.download(f.id).write_to_file(target)
        count += 1
    print(f"Saved {count} file(s) to {folder}" if count else "No output files yet (they can take a few seconds to appear).")
    return folder


def ask_person(event) -> bool:
    """On-demand runs have a person at the keyboard: ask them about each paused call."""
    print(f"\nThe agent wants to run '{event.name}' and the safety check couldn't decide:")
    print(json.dumps(event.input, indent=2)[:2000])
    return input("Allow it? Type y to allow, anything else to deny: ").strip().lower() == "y"


def follow(client: anthropic.Anthropic, session_id: str, kickoff: dict) -> None:
    """Open the event stream first, then send the kickoff, then follow until the work stops."""
    with client.beta.sessions.events.stream(session_id=session_id) as stream:
        client.beta.sessions.events.send(session_id=session_id, events=[kickoff])
        for event in stream:
            if event.type == "agent.message":
                for block in event.content:
                    if block.type == "text":
                        print(block.text, end="", flush=True)
            elif event.type in ("agent.tool_use", "agent.mcp_tool_use") and getattr(event, "evaluated_permission", None) == "ask":
                result = "allow" if ask_person(event) else "deny"
                client.beta.sessions.events.send(session_id=session_id,
                                                 events=[{"type": "user.tool_confirmation", "tool_use_id": event.id, "result": result}])
            elif event.type == "span.outcome_evaluation_end":
                print(f"\n[grader] round {event.iteration + 1}: {event.result}")
            elif event.type == "session.status_idle":
                reason = event.stop_reason.type
                if reason == "requires_action":
                    continue  # waiting on a decision above; keep following
                if reason == "budget_reached":
                    print("\nThe session reached its budget and paused. Raise the budget in the Console to let it finish.")
                return
            elif event.type == "session.status_terminated":
                return


def cmd_ask(client: anthropic.Anthropic, args: argparse.Namespace) -> None:
    if args.dataset:
        task = (f"On-demand request. Assess this one data asset in depth: {args.dataset}. Find its DQAP or equivalent with evidence, "
                "measure it, and draft a DQAP if none is found. Skip the NDL portfolio.")
    else:
        task = (f"On-demand request. Focus: {args.focus}. Take up to {args.max_datasets} in-scope data assets on this focus, "
                "most important first (assets behind top 75 services and journeys before others), skipping any assessed in the "
                "last 4 weeks according to the ledger. Find each one's DQAP or equivalent with evidence, measure it, and draft a "
                "DQAP where none is found. Skip the NDL portfolio.")
    session = client.beta.sessions.create(
        agent=setting("DQ_AGENT_ID"),
        environment_id=setting("DQ_ENV_ID"),
        title=f"DQ report: {args.dataset or args.focus}"[:200],
        budget={"type": "limit", "max_list_cost": {"amount": str(int(args.budget * 100)), "currency": "USD"}},
        resources=[{"type": "memory_store", "memory_store_id": setting("DQ_MEMORY_STORE_ID"), "access": "read_write",
                    "instructions": "Your ledger. Read it before choosing datasets; update it at the end of the run."}],
    )
    print(f"Session started. Watch it live: {console_url(session.id)}\n")
    kickoff = {"type": "user.define_outcome", "description": task,
               "rubric": {"type": "text", "content": ON_DEMAND_RUBRIC}, "max_iterations": 3}
    follow(client, session.id, kickoff)
    download_outputs(client, session.id)


def cmd_run_now(client: anthropic.Anthropic, _args: argparse.Namespace) -> None:
    run = client.beta.deployments.run(setting("DQ_DEPLOYMENT_ID"))
    if getattr(run, "session_id", None):
        print(f"Weekly report started now. Watch it live: {console_url(run.session_id)}")
        print("When it has finished, run: python dq_agent.py check")
    else:
        print(f"The run didn't start: {getattr(run, 'error', run)}")


def paused_calls(client: anthropic.Anthropic, session_id: str) -> tuple[list, str | None]:
    """Tool calls waiting for a decision, and the stop reason of the latest idle event."""
    asked, answered, stop = {}, set(), None
    for ev in client.beta.sessions.events.list(session_id=session_id, limit=100):
        if ev.type in ("agent.tool_use", "agent.mcp_tool_use") and getattr(ev, "evaluated_permission", None) == "ask":
            asked[ev.id] = ev
        elif ev.type == "user.tool_confirmation":
            answered.add(ev.tool_use_id)
        elif ev.type == "session.status_idle":
            stop = ev.stop_reason.type
    return [ev for i, ev in asked.items() if i not in answered], stop


def cmd_check(client: anthropic.Anthropic, args: argparse.Namespace) -> None:
    """Weekly runs happen with nobody watching, so a paused call is denied here (the safe default) unless --interactive."""
    runs = client.beta.deployment_runs.list(deployment_id=setting("DQ_DEPLOYMENT_ID"), limit=args.last)
    for run in list(runs)[: args.last]:
        print(f"\nRun {run.id} ({run.created_at})")
        if not run.session_id:
            print(f"  Didn't start: {run.error.type}: {run.error.message}")
            continue
        session = client.beta.sessions.retrieve(run.session_id)
        print(f"  Session {session.id}: {session.status}. Live view: {console_url(session.id)}")
        waiting, stop = paused_calls(client, session.id)
        for ev in waiting:
            allow = ask_person(ev) if args.interactive else False
            client.beta.sessions.events.send(session_id=session.id,
                                             events=[{"type": "user.tool_confirmation", "tool_use_id": ev.id, "result": "allow" if allow else "deny"}])
            print(f"  {'Allowed' if allow else 'Denied'} a paused call to '{ev.name}', so the run can carry on.")
        if stop == "budget_reached":
            print("  Paused at its budget. Raise the budget for this session in the Console, or the deployment's budget for next time.")
        elif session.status == "terminated" or (session.status == "idle" and stop not in (None, "requires_action")):
            download_outputs(client, session.id)
        else:
            print("  Still working. Check again later.")


def main() -> None:
    p = argparse.ArgumentParser(description="Run and check the Data Quality Commons agent.")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask", help="on-demand report on a theme or one dataset")
    what = a.add_mutually_exclusive_group(required=True)
    what.add_argument("--focus", help='a theme, for example "household income"')
    what.add_argument("--dataset", help="a data.gov.uk dataset name or link")
    a.add_argument("--max-datasets", type=int, default=10)
    a.add_argument("--budget", type=float, default=15.0, help="hard spending cap in US dollars at list prices (default 15)")
    sub.add_parser("run-now", help="start the weekly report now")
    c = sub.add_parser("check", help="recent weekly runs: unblock, report status, download reports")
    c.add_argument("--last", type=int, default=3)
    c.add_argument("--interactive", action="store_true", help="ask before denying a paused call")
    args = p.parse_args()

    client = anthropic.Anthropic()  # uses `ant auth login`, or ANTHROPIC_API_KEY
    {"ask": cmd_ask, "run-now": cmd_run_now, "check": cmd_check}[args.cmd](client, args)


if __name__ == "__main__":
    main()
