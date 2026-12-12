"""Verify a synthetic incident report survives a FastMCP HTTP-resource read."""

import asyncio
import base64
import io
import json
from unittest.mock import patch
from zipfile import ZipFile

import httpx2
from fastmcp import Client, FastMCP
from fastmcp.resources import HttpResource
from mcp.types import BlobResourceContents

from incident_report import report_bytes


async def main():
    expected = report_bytes(
        "Synthetic checkout latency alert",
        {"root_cause_service": "cache", "fault_type": "unavailable",
         "evidence": "Example only: cache timeouts coincided with checkout latency."},
        scenario="cache_down",
    )
    resource = HttpResource(
        uri="incident://report.zip", name="incident-report",
        url="https://example.invalid/report.zip", mime_type="application/zip",
    )
    server = FastMCP("incident-report-demo")
    server.add_resource(resource)
    transport = httpx2.MockTransport(
        lambda request: httpx2.Response(200, content=expected,
                                        headers={"Content-Type": "application/zip"})
    )
    async with Client(server) as client:
        http = httpx2.AsyncClient(transport=transport)
        with patch("fastmcp.resources.types.httpx2.AsyncClient", return_value=http):
            (result,) = await client.read_resource(resource.uri)

    if not isinstance(result, BlobResourceContents):
        raise RuntimeError(f"Expected an MCP blob, got {type(result).__name__}")
    actual = base64.b64decode(result.blob, validate=True)
    if actual != expected:
        raise RuntimeError("The archive changed during the resource read")
    with ZipFile(io.BytesIO(actual)) as archive:
        report = json.loads(archive.read("incident-report.json"))
    print(f"Verified {len(actual)} unchanged bytes; scenario: {report['scenario']}")


if __name__ == "__main__":
    asyncio.run(main())
