"""The agent: connect to the MCP server, ask the AI, run the tools it asks for, repeat.

    python agent.py                    # default incident
    python agent.py cache_down         # db_slow_queries, db_disk_full, cache_down or bad_deploy
    python agent.py "[ALERT] ..."      # or give any alert text

By default the agent starts tools.py itself. To use a server that is already running
(for example `python tools.py http`), set MCP_URL first:
    set MCP_URL=http://localhost:8765/mcp
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

from mcp import Client, MCPError, StdioServerParameters

import llm
from incident_report import write_report
from shop_data import FAULT_TYPES, INCIDENTS, SERVICES  # only used for the demo incidents and the answer format

MAX_STEPS = 8  # stop after this many rounds, so it can never run forever

SYSTEM = """You are an on-call engineer for an online shop.
An alert has fired. The alerting service is often only a victim: the real problem
is usually in something it depends on. Investigate with the tools:
1. See how services depend on each other.
2. Compare metrics of the alerting service and the services it depends on.
3. Read error logs and check recent deploys to confirm.
When you are sure, call submit_diagnosis. Do not guess before you have seen evidence."""

# The final answer is also a "tool", so the AI has to give it in a clean, fixed format.
SUBMIT_TOOL = {"type": "function", "function": {
    "name": "submit_diagnosis",
    "description": "Submit the final root cause. Call this once, at the end.",
    "parameters": {"type": "object", "required": ["root_cause_service", "fault_type", "evidence"], "properties": {
        "root_cause_service": {"type": "string", "enum": SERVICES},
        "fault_type": {"type": "string", "enum": FAULT_TYPES},
        "evidence": {"type": "string", "description": "One or two sentences of proof."},
    }},
}}


def connect(incident_name):
    """Connect to a running MCP server (MCP_URL), or start tools.py ourselves."""
    url = os.environ.get("MCP_URL")
    if url:
        return Client(url)
    here = os.path.dirname(os.path.abspath(__file__))
    return Client(StdioServerParameters(
        command=sys.executable,
        args=[os.path.join(here, "tools.py")],
        env={**os.environ, "INCIDENT": incident_name},
    ))


def describe_for_ai(tool):
    """Turn an MCP tool into the AI's format. The `incident` argument is ours to fill in, so the AI never sees it."""
    schema = dict(tool.input_schema)
    schema["properties"] = {k: v for k, v in schema.get("properties", {}).items() if k != "incident"}
    schema["required"] = [k for k in schema.get("required", []) if k != "incident"]
    return {"type": "function", "function": {"name": tool.name, "description": tool.description, "parameters": schema}}


async def run_tool(client, name, args, incident_name, takes_incident):
    """Run one tool on the MCP server. If it fails, the error goes back to the AI as text."""
    if name in takes_incident:
        args = {**args, "incident": incident_name}  # tell a shared server which incident this client is on
    try:
        result = await client.call_tool(name, args)
        return "\n".join(block.text for block in result.content if block.type == "text") or "(empty)"
    except MCPError as error:
        return f"tool error: {error}"


async def investigate(alert, incident_name):
    async with connect(incident_name) as client:
        # Ask the server which tools it has, and describe them to the AI.
        listed = await client.list_tools()
        tools = [describe_for_ai(t) for t in listed.tools] + [SUBMIT_TOOL]
        takes_incident = {t.name for t in listed.tools if "incident" in t.input_schema.get("properties", {})}
        print("Tools from the MCP server:", [t.name for t in listed.tools], "\n")

        # The conversation so far. The AI sees all of it every time.
        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": alert},
        ]

        for step in range(MAX_STEPS):
            message, calls = llm.ask(messages, tools)      # 1. the AI decides what to do
            messages.append(message)

            if not calls:
                messages.append({"role": "user", "content": "Use a tool, or call submit_diagnosis if you are done."})
                continue

            for call in calls:                              # 2. did it finish?
                if call["name"] == "submit_diagnosis":
                    return call["args"]

            for call in calls:                              # 3. run the tools it asked for
                print(f"  tool -> {call['name']}({call['args']})")
                output = await run_tool(client, call["name"], call["args"], incident_name, takes_incident)
                messages.append({"role": "tool", "tool_call_id": call["id"], "content": output})
            # 4. loop: the AI now sees the results and decides the next step

    return None  # ran out of steps


def main(argv=None):
    parser = argparse.ArgumentParser(description="Investigate a synthetic incident or alert.")
    parser.add_argument("incident", nargs="?", default="db_slow_queries")
    parser.add_argument("--report", type=Path, metavar="PATH.zip",
                        help="Save a ZIP containing the diagnosis after a completed run.")
    args = parser.parse_args(argv)
    if args.report is not None and args.report.suffix.lower() != ".zip":
        parser.error("--report must end in .zip")

    arg = args.incident
    known = arg in INCIDENTS
    alert = INCIDENTS[arg]["alert"] if known else arg
    print(alert, "\n")
    answer = asyncio.run(investigate(alert, arg if known else "db_slow_queries"))

    print("\nDiagnosis:", answer or "none (ran out of steps)")
    if known and answer:
        truth = INCIDENTS[arg]["answer"]
        print("Truth:    ", truth, "/", arg)
        print("Correct!" if answer["root_cause_service"] == truth else "Wrong service.")

    if args.report is None:
        return 0
    if not answer:
        print("No diagnosis submitted; no report was created.", file=sys.stderr)
        return 1
    try:
        write_report(args.report, alert, answer, scenario=arg if known else None)
    except (OSError, ValueError) as error:
        print(f"Could not save incident report: {error}", file=sys.stderr)
        return 1
    print(f"Incident report saved: {args.report.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
