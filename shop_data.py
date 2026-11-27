"""The data about ONE client's shop. This is the only file that is different for each client.

Right now it is pretend data. For a real client, this is the part you replace: the service map would come
from their tracing, the numbers from their Prometheus, the logs from their log store, and so on.
tools.py (the MCP tools) and agent.py do not change.
"""

import os

# Which service calls which (a service depends on the ones in its list).
DEPENDENCIES = {
    "frontend": ["checkout", "cart", "product-catalog"],
    "checkout": ["payment", "cart", "database"],
    "cart": ["cache"],
    "product-catalog": ["database"],
    "payment": [],
    "database": [],
    "cache": [],
}

# What a healthy service looks like.
NORMAL = {"latency_ms": 120, "error_pct": 0.5, "cpu_pct": 35, "memory_mb": 512}

# One pretend incident per fault. Under "now" only the values that changed are listed.
# (Real life has no INCIDENTS and no "answer": alerts, metrics, logs and deploys come live from their systems.)
INCIDENTS = {
    "db_slow_queries": {
        "alert": "[ALERT] checkout: p95 latency is above 400 ms",
        "answer": "database",
        "now": {
            "database": {"latency_ms": 960, "cpu_pct": 91},
            "checkout": {"latency_ms": 480},
            "product-catalog": {"latency_ms": 480},
            "frontend": {"latency_ms": 300},
            "payment": {"cpu_pct": 49},  # harmless decoy
        },
        "logs": {
            "database": [("ERROR", "slow query: duration 4200 ms, SELECT * FROM orders (seq scan)")],
            "checkout": [("ERROR", "timeout after 3000 ms waiting for database")],
            "payment": [("WARN", "scheduled batch job started, cpu usage higher than usual")],
        },
        "deploys": [{"service": "payment", "version": "v1.9.0", "minutes_ago": 28}],
    },
    "db_disk_full": {
        "alert": "[ALERT] checkout: error rate is above 5%",
        "answer": "database",
        "now": {
            "database": {"error_pct": 60},
            "checkout": {"error_pct": 45},
            "frontend": {"error_pct": 15},
            "cache": {"cpu_pct": 49},  # harmless decoy
        },
        "logs": {
            "database": [("ERROR", "could not extend file: No space left on device")],
            "checkout": [("ERROR", "failed to save order: database write error")],
            "cache": [("WARN", "scheduled batch job started, cpu usage higher than usual")],
        },
        "deploys": [{"service": "payment", "version": "v1.9.0", "minutes_ago": 28}],
    },
    "cache_down": {
        "alert": "[ALERT] cart: p95 latency is above 400 ms",
        "answer": "cache",
        "now": {
            "cache": {"error_pct": 95},
            "cart": {"latency_ms": 600, "error_pct": 20},
            "checkout": {"latency_ms": 240},
            "frontend": {"latency_ms": 190},
            "payment": {"cpu_pct": 49},  # harmless decoy
        },
        "logs": {
            "cache": [("ERROR", "redis: connection refused on port 6379")],
            "cart": [("WARN", "cache unavailable, falling back to slow path")],
            "payment": [("WARN", "scheduled batch job started, cpu usage higher than usual")],
        },
        "deploys": [{"service": "payment", "version": "v1.9.0", "minutes_ago": 28}],
    },
    "bad_deploy": {
        "alert": "[ALERT] frontend: error rate is above 5%",
        "answer": "checkout",
        "now": {
            "checkout": {"error_pct": 40},
            "frontend": {"error_pct": 15},
            "cache": {"cpu_pct": 49},  # harmless decoy
        },
        "logs": {
            "checkout": [("ERROR", "NullPointerException in PriceCalculator.applyDiscount (v2.4.1)")],
            "frontend": [("ERROR", "checkout service returned 500")],
            "cache": [("WARN", "scheduled batch job started, cpu usage higher than usual")],
        },
        "deploys": [
            {"service": "payment", "version": "v1.9.0", "minutes_ago": 28},
            {"service": "checkout", "version": "v2.4.1", "minutes_ago": 11},
        ],
    },
}

SERVICES = list(DEPENDENCIES)
FAULT_TYPES = list(INCIDENTS)

DEFAULT_INCIDENT = os.environ.get("INCIDENT", "db_slow_queries")  # used when a client doesn't name one


def pick(name):
    """Find the incident a client asked for. Many clients can use one server, each with its own incident."""
    return INCIDENTS.get(name or DEFAULT_INCIDENT)
