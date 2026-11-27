"""The MCP server: the tools the AI can use. The same for every client.

    python tools.py            # talks over stdin/stdout (the agent starts this itself)
    python tools.py http       # exposed over HTTP at http://localhost:8765/mcp (change with MCP_PORT)

The tools only define WHAT can be asked. The shop's actual data comes from shop_data.py,
which is the one file you change for each client.

Every tool takes an optional `incident` argument, so many clients can share one server and each
look at a different incident. If a client doesn't say, the INCIDENT environment variable is used
(default: db_slow_queries).
"""

import os
import sys

from mcp.server.mcpserver import MCPServer

from shop_data import DEPENDENCIES, FAULT_TYPES, NORMAL, SERVICES, pick

mcp = MCPServer("shop-tools")


# ---- The four tools. The AI sees each one's name, docstring and arguments. ----

@mcp.tool()
def list_services() -> dict:
    """List every service and the services it calls."""
    return DEPENDENCIES


@mcp.tool()
def get_metrics(service: str, incident: str = "") -> dict:
    """Get latency, error rate, CPU and memory of one service: before the problem vs now."""
    if service not in DEPENDENCIES:
        return {"error": f"unknown service '{service}'. Valid: {SERVICES}"}
    data = pick(incident)
    if not data:
        return {"error": f"unknown incident '{incident}'. Valid: {FAULT_TYPES}"}
    changed = data["now"].get(service, {})
    return {metric: {"before": normal, "now": changed.get(metric, normal)} for metric, normal in NORMAL.items()}


@mcp.tool()
def search_logs(service: str, level: str = "ERROR", incident: str = "") -> list[str]:
    """Get recent log lines of one service. level is INFO, WARN or ERROR."""
    if service not in DEPENDENCIES:
        return [f"unknown service '{service}'. Valid: {SERVICES}"]
    data = pick(incident)
    if not data:
        return [f"unknown incident '{incident}'. Valid: {FAULT_TYPES}"]
    return [f"{lvl} {text}" for lvl, text in data["logs"].get(service, []) if lvl == level.upper()]


@mcp.tool()
def list_deploys(incident: str = "") -> list[dict]:
    """List recent deployments."""
    data = pick(incident)
    if not data:
        return [{"error": f"unknown incident '{incident}'. Valid: {FAULT_TYPES}"}]
    return data["deploys"]


if __name__ == "__main__":
    if "http" in sys.argv[1:]:
        mcp.run("streamable-http", port=int(os.environ.get("MCP_PORT", 8765)))
    else:
        mcp.run("stdio")
