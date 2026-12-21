"""Safety contracts for live tool exposure, ambiguous writes, and GTD dates."""

from __future__ import annotations

import asyncio
import importlib
import inspect
import unittest
from types import SimpleNamespace
from typing import Any
from unittest.mock import Mock, patch

from mcp.server.mcpserver import MCPServer
from settrade_v2.derivatives import InvestorDerivatives
from settrade_v2.equity import InvestorEquity

from settrade_cli.main import main as cli_main
from settrade_core.client import SettradeClient
from settrade_core.config import SettradeProfile
from settrade_core.error_handler import error_result
from settrade_mcp.server import create_server
from settrade_mcp.tools.common import ToolContext
from settrade_mcp.tools.derivatives import register_derivatives_tools
from settrade_mcp.tools.equity import register_equity_tools

mcp_main = importlib.import_module("settrade_mcp.main")


class _OrderAPI:
    def __init__(self) -> None:
        self.submitted: list[dict[str, Any]] = []
        self.failure: Exception | None = None

    def place_order(self, **kwargs: Any) -> dict[str, str]:
        if self.failure:
            raise self.failure
        self.submitted.append(kwargs)
        return {"orderNo": "123"}

    def cancel_order(self, **kwargs: Any) -> dict[str, str]:
        if self.failure:
            raise self.failure
        return {"status": "cancelled"}


class _Client:
    def __init__(self, *, read_only: bool = False) -> None:
        self.profile = SimpleNamespace(name="live", pin="test-pin")
        self.read_only = read_only
        self.secrets = ("test-pin",)
        self.api = _OrderAPI()

    def require_writable(self) -> None:
        if self.read_only:
            raise AssertionError("write tool should not have been exposed")

    def equity(self) -> _OrderAPI:
        return self.api

    def derivatives(self) -> _OrderAPI:
        return self.api

    @staticmethod
    def execute(operation: Any) -> Any:
        return operation()


class TradingSafetyTests(unittest.TestCase):
    def test_installed_sdk_has_both_gtd_date_parameters(self) -> None:
        self.assertIn("valid_till_date", inspect.signature(InvestorEquity.place_order).parameters)
        self.assertIn(
            "validity_date_condition",
            inspect.signature(InvestorDerivatives.place_order).parameters,
        )

    def test_live_profile_defaults_to_read_only_at_startup(self) -> None:
        profile = SettradeProfile(
            name="live", app_id="id", app_secret="secret", app_code="code", broker_id="001"
        )
        self.assertTrue(SettradeClient(profile).read_only)
        server = Mock()
        with (
            patch.object(mcp_main, "load_profile", return_value=profile),
            patch.object(mcp_main, "SettradeClient") as client_type,
            patch.object(mcp_main, "create_server", return_value=server) as factory,
        ):
            self.assertEqual(mcp_main.main(["--profile", "live"]), 0)
        self.assertTrue(client_type.call_args.kwargs["read_only"])
        self.assertTrue(factory.call_args.kwargs["read_only"])
        server.run.assert_called_once_with(transport="stdio")

    def test_enable_trading_explicitly_changes_startup_mode(self) -> None:
        profile = SettradeProfile(
            name="live", app_id="id", app_secret="secret", app_code="code", broker_id="001"
        )
        with (
            patch.object(mcp_main, "load_profile", return_value=profile),
            patch.object(mcp_main, "SettradeClient") as client_type,
            patch.object(mcp_main, "create_server", return_value=Mock()) as factory,
        ):
            self.assertEqual(mcp_main.main(["--profile", "live", "--enable-trading"]), 0)
        self.assertFalse(client_type.call_args.kwargs["read_only"])
        self.assertFalse(factory.call_args.kwargs["read_only"])

    def test_server_does_not_expose_writes_when_client_is_read_only(self) -> None:
        client = _Client(read_only=True)
        server = create_server(
            client, modules=("equity", "derivatives"), read_only=False  # type: ignore[arg-type]
        )
        names = {tool.name for tool in asyncio.run(server.list_tools())}
        self.assertNotIn("place_equity_order", names)
        self.assertNotIn("cancel_derivatives_order", names)

    def test_enable_trading_exposes_writes_only_when_requested(self) -> None:
        client = _Client()
        server = create_server(
            client, modules=("equity", "derivatives"), read_only=False  # type: ignore[arg-type]
        )
        names = {tool.name for tool in asyncio.run(server.list_tools())}
        self.assertIn("place_equity_order", names)
        self.assertIn("cancel_derivatives_order", names)

    def test_flags_are_mutually_exclusive_and_cli_forwards_enable_trading(self) -> None:
        with self.assertRaises(SystemExit):
            mcp_main.build_parser().parse_args(["--read-only", "--enable-trading"])
        with patch.object(mcp_main, "main", return_value=0) as forwarded:
            self.assertEqual(cli_main(["mcp", "--profile", "live", "--enable-trading"]), 0)
        self.assertIn("--enable-trading", forwarded.call_args.args[0])

    def test_network_error_is_retryable_for_reads_but_not_writes(self) -> None:
        read_error = error_result(TimeoutError("read timed out"))["error"]
        write_error = error_result(
            TimeoutError("write timed out"), write_operation=True
        )["error"]
        self.assertEqual(read_error["code"], "NETWORK_ERROR")
        self.assertTrue(read_error["retryable"])
        self.assertFalse(write_error["retryable"])
        self.assertTrue(write_error["outcome_unknown"])
        self.assertIn("ห้ามส่งซ้ำ", write_error["message"])

    def test_order_tool_preserves_ambiguous_network_outcome(self) -> None:
        client = _Client()
        client.api.failure = TimeoutError("broker response timed out")
        server = MCPServer(name="write-timeout-test")
        register_equity_tools(
            server,
            ToolContext(client=client, profile_name="live", read_only=False),  # type: ignore[arg-type]
            read_only=False,
        )
        result = asyncio.run(
            server.call_tool(
                "place_equity_order",
                {"symbol": "PTT", "side": "Buy", "volume": 100, "price": 35.0},
            )
        ).structured_content
        self.assertFalse(result["success"])
        self.assertEqual(result["error"]["code"], "NETWORK_ERROR")
        self.assertFalse(result["error"]["retryable"])
        self.assertTrue(result["error"]["outcome_unknown"])

        cancelled = asyncio.run(
            server.call_tool("cancel_equity_order", {"order_no": "123"})
        ).structured_content
        self.assertFalse(cancelled["error"]["retryable"])
        self.assertTrue(cancelled["error"]["outcome_unknown"])

    def test_gtd_date_is_required_and_forwarded_to_both_sdk_methods(self) -> None:
        for market, register, tool_name, sdk_arg, inputs in (
            (
                "equity", register_equity_tools, "place_equity_order", "valid_till_date",
                {"symbol": "PTT", "side": "Buy", "volume": 100, "price": 35.0},
            ),
            (
                "derivatives", register_derivatives_tools,
                "place_derivatives_order", "validity_date_condition",
                {"symbol": "S50Z26", "side": "Long", "position": "Open", "volume": 1, "price": 900.0},
            ),
        ):
            with self.subTest(market=market):
                client = _Client()
                server = MCPServer(name=f"{market}-gtd-test")
                register(
                    server,
                    ToolContext(client=client, profile_name="live", read_only=False),  # type: ignore[arg-type]
                    read_only=False,
                )
                gtd = {**inputs, "validity_type": "GTD"}
                missing = asyncio.run(server.call_tool(tool_name, gtd)).structured_content
                self.assertEqual(missing["error"]["code"], "INVALID_ORDER")
                self.assertFalse(missing["error"]["retryable"])
                self.assertEqual(client.api.submitted, [])

                invalid = asyncio.run(
                    server.call_tool(tool_name, {**gtd, "valid_till_date": "2026-02-30"})
                ).structured_content
                self.assertEqual(invalid["error"]["code"], "INVALID_ORDER")
                self.assertEqual(client.api.submitted, [])

                placed = asyncio.run(
                    server.call_tool(tool_name, {**gtd, "valid_till_date": "2026-12-31"})
                ).structured_content
                self.assertTrue(placed["success"])
                self.assertEqual(client.api.submitted[0][sdk_arg], "2026-12-31")

                extraneous = asyncio.run(
                    server.call_tool(tool_name, {**inputs, "valid_till_date": "2026-12-31"})
                ).structured_content
                self.assertEqual(extraneous["error"]["code"], "INVALID_ORDER")
                self.assertEqual(len(client.api.submitted), 1)


if __name__ == "__main__":
    unittest.main()
