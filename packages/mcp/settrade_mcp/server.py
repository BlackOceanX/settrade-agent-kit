"""Build the Settrade MCP tool registry for a selected local profile."""

from __future__ import annotations

from collections.abc import Iterable

from mcp.server.mcpserver import MCPServer
from settrade_core.client import SettradeClient

from .tools.account import register_account_tools
from .tools.analytics import register_analytics_tools
from .tools.common import ToolContext
from .tools.derivatives import register_derivatives_tools
from .tools.equity import register_equity_tools
from .tools.market import register_market_tools
from .tools.system import register_system_tools

AVAILABLE_MODULES = (
    "market",
    "analytics",
    "equity",
    "derivatives",
    "account",
    "system",
)


def create_server(
    client: SettradeClient,
    *,
    modules: Iterable[str] = AVAILABLE_MODULES,
    read_only: bool = True,
) -> MCPServer:
    """Create an MCP server and register the selected tool groups."""

    selected = tuple(dict.fromkeys(modules))
    unknown = sorted(set(selected) - set(AVAILABLE_MODULES))
    if unknown:
        raise ValueError(f"unknown MCP modules: {', '.join(unknown)}")

    # Never expose write tools when the underlying client refuses writes.
    read_only = read_only or client.read_only
    server = MCPServer(name="settrade-agent-kit")
    context = ToolContext(
        client=client,
        profile_name=client.profile.name,
        read_only=read_only,
    )
    if "market" in selected:
        register_market_tools(server, context)
    if "analytics" in selected:
        register_analytics_tools(server, context)
    if "equity" in selected:
        register_equity_tools(server, context, read_only=read_only)
    if "derivatives" in selected:
        register_derivatives_tools(server, context, read_only=read_only)
    if "account" in selected:
        register_account_tools(server, context)
    if "system" in selected:
        register_system_tools(server, context)
    return server
