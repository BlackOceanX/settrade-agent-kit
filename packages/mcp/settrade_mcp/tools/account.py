"""Account information, balance and order status tools."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from settrade_core.error_handler import error_result
from settrade_core.exceptions import ConfigurationError, InvalidOrderError

from .common import ToolContext, register_tool, run_tool

AccountMarket = Literal["equity", "derivatives"]


def register_account_tools(server: MCPServer, context: ToolContext) -> None:
    """Register generic account reads for the configured account numbers."""

    def account_api(market: AccountMarket) -> Any:
        if market == "equity":
            return context.client.equity()
        if market == "derivatives":
            return context.client.derivatives()
        raise ConfigurationError("market ต้องเป็น equity หรือ derivatives")

    def get_account_info(market: AccountMarket = "equity") -> dict[str, Any]:
        """Read the selected account's broker-provided account information."""

        return run_tool(context, lambda: account_api(market).get_account_info())

    def get_cash_balance(market: AccountMarket = "equity") -> dict[str, Any]:
        """Read broker account information and identify common available-cash fields."""

        def operation() -> Any:
            result = account_api(market).get_account_info()
            if not isinstance(result, dict):
                return {"market": market, "cash_balance": None, "broker_data": result}
            candidates = (
                "cashBalance",
                "cash_balance",
                "cashBalanceAvailable",
                "cash_balance_available",
                "availableCash",
                "available_cash",
            )
            key = next((candidate for candidate in candidates if candidate in result), None)
            return {
                "market": market,
                "cash_balance": result.get(key) if key else None,
                "source_field": key,
                "broker_data": result,
            }

        return run_tool(context, operation)

    def get_order_status(
        order_no: str,
        market: AccountMarket = "equity",
    ) -> dict[str, Any]:
        """Read the current status of one equity or derivatives order."""

        def operation() -> Any:
            normalized = order_no.strip()
            if not normalized or len(normalized) > 40:
                raise InvalidOrderError("order_no ไม่ถูกต้อง")
            api = account_api(market)
            sdk_order_no: str | int = normalized
            if market == "derivatives":
                try:
                    sdk_order_no = int(normalized)
                except ValueError as exc:
                    raise InvalidOrderError("order_no ของ derivatives ต้องเป็นตัวเลข") from exc
            return api.get_order(sdk_order_no)

        return run_tool(context, operation)

    def get_account_snapshot(market: AccountMarket = "equity") -> dict[str, Any]:
        """Collect account, positions, orders, and executions without aggregating."""

        def operation() -> dict[str, Any]:
            api = account_api(market)
            request_started_at = datetime.now(timezone.utc).isoformat()
            calls = {
                "account_info": api.get_account_info,
                "positions": api.get_portfolios,
                "orders": api.get_orders,
                "executions": api.get_trades,
            }
            outcomes: dict[str, tuple[bool, Any]] = {}
            first_error: Exception | None = None
            for name, call in calls.items():
                try:
                    outcomes[name] = (True, context.client.execute(call))
                except Exception as exc:
                    outcomes[name] = (False, exc)
                    if first_error is None:
                        first_error = exc

            success_count = sum(1 for success, _ in outcomes.values() if success)
            if success_count == 0 and first_error is not None:
                raise first_error

            endpoints: dict[str, Any] = {}
            for name, (success, result) in outcomes.items():
                if success:
                    endpoints[name] = {"success": True, "data": result}
                else:
                    endpoints[name] = error_result(
                        result,
                        secrets=context.client.secrets,
                    )

            return {
                "market": market,
                "status": "complete" if success_count == len(calls) else "partial",
                "request_started_at": request_started_at,
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "time_zone": "UTC",
                "snapshot_consistency": "Sequential endpoint reads; not an atomic broker snapshot.",
                "history_scope": "Each endpoint returns the history available from Settrade; no missing periods are inferred.",
                "endpoints": endpoints,
            }

        return run_tool(context, operation, already_executed=True)

    register_tool(
        server,
        name="get_account_info",
        title="Get account information",
        description="Read Settrade account information for the configured account.",
        read_only=True,
        function=get_account_info,
    )
    register_tool(
        server,
        name="get_account_snapshot",
        title="Get account reconciliation snapshot",
        description=(
            "Read account info, positions, orders, and matched executions for the "
            "configured account. The result is a sequential raw broker snapshot, "
            "not an accounting reconciliation or a calculated P&L statement. "
            "Unavailable endpoints are reported individually when other reads succeed."
        ),
        read_only=True,
        function=get_account_snapshot,
    )
    register_tool(
        server,
        name="get_cash_balance",
        title="Get cash balance",
        description=(
            "Read account information and return common cash balance fields when "
            "the broker includes one. A null value means the SDK response has no "
            "recognized cash balance field."
        ),
        read_only=True,
        function=get_cash_balance,
    )
    register_tool(
        server,
        name="get_order_status",
        title="Get order status",
        description="Read the status of one order from the selected account.",
        read_only=True,
        function=get_order_status,
    )
