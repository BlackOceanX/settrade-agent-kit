"""Local MCP connector information that does not expose credentials."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from typing import Any

from mcp.server.mcpserver import MCPServer

from .common import ToolContext, register_tool, run_tool


def register_system_tools(server: MCPServer, context: ToolContext) -> None:
    """Register local process and SDK status tools."""

    def connector_status() -> dict[str, Any]:
        """Return local connector metadata without account or credential fields."""

        def operation() -> dict[str, Any]:
            try:
                sdk_version: str | None = version("settrade-v2")
            except PackageNotFoundError:
                sdk_version = None
            return {
                "connector": "settrade-agent-kit",
                "profile": context.profile_name,
                "mode": "demo sandbox" if context.profile_name == "demo" else "live",
                "read_only": context.read_only,
                "investor_initialized": context.client.initialized,
                "settrade_sdk_version": sdk_version,
            }

        return run_tool(context, operation, already_executed=True)

    register_tool(
        server,
        name="connector_status",
        title="Get local connector status",
        description=(
            "Read the MCP process profile, read-only setting, initialized session "
            "state and SDK version. This does not send account identifiers or secrets."
        ),
        read_only=True,
        function=connector_status,
    )
