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
