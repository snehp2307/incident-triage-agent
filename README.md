# Incident Triage Agent

A Python demo that investigates alerts from a simulated e-commerce system. It follows service dependencies, checks metrics and logs, and reviews recent deployments before returning a suspected root-cause service, fault type, and supporting evidence.

The agent discovers four read-only tools through the Model Context Protocol (MCP). It starts the MCP server locally over standard input and output and stops after at most eight model turns.

| Tool | What it returns |
| --- | --- |
| list_services | Service dependency graph |
| get_metrics | Before-and-after latency, error rate, CPU, and memory |
| search_logs | Log lines filtered by service and severity |
| list_deploys | Recent deployments |

## Run locally

Tested with Python 3.13. The demo needs an OpenAI-compatible model endpoint with function calling.

    python -m pip install -r requirements.txt

Copy .env.example to .env and set LLM_API_KEY and LLM_MODEL. Set LLM_BASE_URL when using a provider other than OpenAI. Keep .env local.

    python agent.py
    python agent.py cache_down

The four built-in scenarios are database slow queries, database disk exhaustion, a cache outage, and a faulty deployment. The CLI prints the expected root-cause service for each built-in scenario so you can compare it with the model's diagnosis. All service data, logs, and incidents are synthetic.

## Export an incident report

    python agent.py cache_down --report incident-report.zip

After the agent submits a diagnosis, the CLI saves a ZIP containing `incident-report.json`. It includes the alert, the demo scenario (when applicable), the suspected root-cause service, the fault type, and the model's supporting evidence. It does not include the full tool transcript or environment variables. If the run produces no diagnosis, no file is written. An existing file is never overwritten.

The report export is a later addition inspired by [FastMCP issue #7095](https://github.com/PrefectHQ/fastmcp/issues/7095): a ZIP is an example of an artifact that must stay binary if served as an MCP HTTP resource. This project's CLI saves the ZIP directly to disk; it does not fetch the report through FastMCP. The upstream fix is [PR #7096](https://github.com/PrefectHQ/fastmcp/pull/7096), released in [FastMCP v4.2.9](https://github.com/PrefectHQ/fastmcp/releases/tag/v4.2.9).

### Check the FastMCP round trip (optional)

    python -m pip install fastmcp==4.2.9
    python demo_fastmcp_report.py

This separate check packages a synthetic diagnosis in the same ZIP format. It serves the bytes from a mocked HTTP response and reads the resource through an in-process FastMCP client. It checks that the result is an MCP blob, the decoded bytes are identical, and the archive opens. The demo makes no external HTTP requests and uses no model credentials.
