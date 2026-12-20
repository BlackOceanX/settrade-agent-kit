from __future__ import annotations

import asyncio
import unittest
from types import SimpleNamespace
from typing import Any

from mcp.server.mcpserver import MCPServer
from settrade_mcp.tools.account import register_account_tools
from settrade_mcp.tools.common import ToolContext


class _EndpointError(Exception):
    status_code = 404

    def __init__(self, account_number: str) -> None:
        super().__init__(f"Account {account_number} not found")


class _AccountAPI:
    def __init__(self, account_number: str) -> None:
        self.account_number = account_number

    def get_account_info(self) -> dict[str, Any]:
        raise _EndpointError(self.account_number)

    def get_portfolios(self) -> list[dict[str, Any]]:
        return []

    def get_orders(self) -> list[dict[str, Any]]:
        return []

    def get_trades(self) -> list[dict[str, Any]]:
        return []


class _Client:
    def __init__(self, account_number: str) -> None:
        self.profile = SimpleNamespace(pin="")
        self.secrets = (account_number,)
        self.read_only = True
        self.api = _AccountAPI(account_number)

    def equity(self) -> _AccountAPI:
        return self.api

    def derivatives(self) -> _AccountAPI:
        return self.api

    @staticmethod
    def execute(operation: Any) -> Any:
        return operation()


class AccountSnapshotTests(unittest.TestCase):
    def test_snapshot_marks_partial_and_redacts_account_identifier(self) -> None:
        account_number = "demo-account-123"
        client = _Client(account_number)
        server = MCPServer(name="account-snapshot-test")
        register_account_tools(
            server,
            ToolContext(client=client, profile_name="demo", read_only=True),  # type: ignore[arg-type]
        )

        result = asyncio.run(
            server.call_tool("get_account_snapshot", {"market": "equity"})
        )
        body = result.structured_content
        self.assertEqual(body["success"], True)
        snapshot = body["data"]["endpoints"]
        self.assertEqual(body["data"]["status"], "partial")
        self.assertFalse(snapshot["account_info"]["success"])
        self.assertEqual(snapshot["account_info"]["error"]["code"], "CONFIG_ERROR")
        self.assertEqual(snapshot["positions"]["data"], [])
        self.assertNotIn(account_number, snapshot["account_info"]["error"].get("detail", ""))


if __name__ == "__main__":
    unittest.main()
