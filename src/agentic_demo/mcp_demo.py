"""MCP v2 server exposing a tool, resource template, and prompt."""

from __future__ import annotations

import asyncio
import json


def build_mcp_server():
    try:
        from mcp.server import MCPServer
    except ImportError as exc:
        raise RuntimeError('Install the MCP extra: python -m pip install -e ".[mcp]"') from exc

    server = MCPServer("dummy-support-mcp")

    @server.tool()
    def get_service_status(service: str) -> dict[str, object]:
        """Read simulated status for payments, authentication, or search."""
        statuses = {
            "payments": "degraded",
            "authentication": "operational",
            "search": "operational",
        }
        return {
            "found": service in statuses,
            "service": service,
            "status": statuses.get(service, "unknown"),
            "simulated": True,
        }

    @server.resource("runbook://{service}")
    def read_runbook(service: str) -> str:
        """Return a small simulated runbook as application-controlled context."""
        return f"SIMULATED {service} runbook: verify health, errors, fallback, and owner."

    @server.prompt()
    def investigate_incident(service: str) -> str:
        """Build a user-selected prompt for a bounded incident investigation."""
        return (
            f"Investigate the simulated {service} service. Use read evidence first; "
            "do not perform writes without explicit human approval."
        )

    return server


async def _run_client() -> dict[str, object]:
    try:
        from mcp import Client
    except ImportError as exc:
        raise RuntimeError('Install the MCP extra: python -m pip install -e ".[mcp]"') from exc

    server = build_mcp_server()
    async with Client(server) as client:
        tools = await client.list_tools()
        resources = await client.list_resource_templates()
        prompts = await client.list_prompts()
        result = await client.call_tool("get_service_status", {"service": "payments"})
        return {
            "tools": [item.name for item in tools.tools],
            "resource_templates": [str(item.uri_template) for item in resources.resource_templates],
            "prompts": [item.name for item in prompts.prompts],
            "tool_result": result.structured_content,
        }


def run_mcp_demo() -> str:
    return json.dumps(asyncio.run(_run_client()), indent=2, default=str)
