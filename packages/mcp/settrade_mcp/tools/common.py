"""Shared MCP tool context, annotations and structured error results."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable

from mcp.types import ToolAnnotations
from mcp.server.mcpserver import MCPServer
from settrade_core.client import SettradeClient
from settrade_core.error_handler import error_result

from ..safety import json_safe

LOGGER = logging.getLogger("settrade_agent_kit.tools")
ORDER_WARNING = (
    "คำเตือน: เครื่องมือนี้ส่งคำสั่งไปยังบัญชี Settrade ของ profile ที่เลือก "
    "คำสั่งใน live อาจเกิดผลทางเงินจริง ตรวจ symbol, side, ราคา, จำนวน และ profile "
    "ให้ถูกต้องก่อนเรียกใช้"
)


@dataclass(frozen=True, slots=True)
class ToolContext:
    """Runtime dependencies shared by all registered tools."""

    client: SettradeClient
    profile_name: str
    read_only: bool


def register_tool(
    server: MCPServer,
    *,
    name: str,
    title: str,
    description: str,
    read_only: bool,
    function: Callable[..., Any],
) -> None:
    """Register a tool with explicit MCP behavior annotations."""

    annotations = ToolAnnotations(
        read_only_hint=read_only,
        destructive_hint=not read_only,
        idempotent_hint=read_only,
        open_world_hint=True,
    )
    server.tool(
        name=name,
        title=title,
        description=description,
        annotations=annotations,
        structured_output=True,
    )(function)


def run_tool(
    context: ToolContext,
    operation: Callable[[], Any],
    *,
    warning: str | None = None,
    already_executed: bool = False,
    write_operation: bool = False,
) -> dict[str, Any]:
    """Return a uniform success/error envelope and never leak SDK exceptions."""

    try:
        result = operation() if already_executed else context.client.execute(operation)
        response: dict[str, Any] = {
            "success": True,
            "data": json_safe(result),
            "profile": context.profile_name,
        }
        if warning:
            response["warning"] = warning
        return response
    except Exception as exc:
        LOGGER.debug("MCP tool returned a mapped Settrade error")
        return error_result(
            exc,
            secrets=context.client.secrets,
            write_operation=write_operation,
        )
