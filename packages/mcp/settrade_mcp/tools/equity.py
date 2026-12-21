"""Equity account and order tools."""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer
from settrade_core.exceptions import InvalidOrderError

from .common import ORDER_WARNING, ToolContext, register_tool, run_tool
from ..safety import validate_equity_order, validate_validity_date


def register_equity_tools(
    server: MCPServer,
    context: ToolContext,
    *,
    read_only: bool,
) -> None:
    """Register equity reads and, unless read-only, order write tools."""

    def get_equity_orders() -> dict[str, Any]:
        """List orders for the configured equity account."""

        return run_tool(context, lambda: context.client.equity().get_orders())

    def get_equity_portfolio() -> dict[str, Any]:
        """Read holdings and portfolio valuation for the configured equity account."""

        return run_tool(context, lambda: context.client.equity().get_portfolios())

    def get_equity_trades() -> dict[str, Any]:
        """Read broker-reported matched executions for the configured account."""

        return run_tool(context, lambda: context.client.equity().get_trades())

    register_tool(
        server,
        name="get_equity_orders",
        title="Get equity orders",
        description="List orders for the configured equity account.",
        read_only=True,
        function=get_equity_orders,
    )
    register_tool(
        server,
        name="get_equity_portfolio",
        title="Get equity portfolio",
        description="Read holdings and portfolio valuation for the configured equity account.",
        read_only=True,
        function=get_equity_portfolio,
    )
    register_tool(
        server,
        name="get_equity_trades",
        title="Get equity executions",
        description=(
            "Read matched equity trades returned by Settrade. Preserve broker fields "
            "such as match amount, fees, and entry date when provided; an empty list "
            "means no execution rows were returned for this request."
        ),
        read_only=True,
        function=get_equity_trades,
    )

    if read_only:
        return

    def place_equity_order(
        symbol: str,
        side: str,
        volume: int,
        price: float,
        price_type: str = "Limit",
        validity_type: str = "Day",
        trustee_id_type: str = "Local",
        valid_till_date: str | None = None,
    ) -> dict[str, Any]:
        """WARNING: Submit an equity order to the selected Settrade account."""

        def operation() -> Any:
            context.client.require_writable()
            symbol_value, side_value, volume_value, price_value, type_value = (
                validate_equity_order(
                    symbol=symbol,
                    side=side,
                    volume=volume,
                    price=price,
                    price_type=price_type,
                )
            )
            expiration_date = validate_validity_date(validity_type, valid_till_date)
            if trustee_id_type not in {"Local", "Foreign", "NVDR"}:
                raise InvalidOrderError("trustee_id_type ต้องเป็น Local, Foreign หรือ NVDR")
            return context.client.equity().place_order(
                pin=context.client.profile.pin,
                symbol=symbol_value,
                side=side_value,
                volume=volume_value,
                price=price_value,
                price_type=type_value,
                validity_type=validity_type,
                valid_till_date=expiration_date,
                trustee_id_type=trustee_id_type,
            )

        return run_tool(context, operation, warning=ORDER_WARNING, write_operation=True)

    def cancel_equity_order(order_no: str) -> dict[str, Any]:
        """WARNING: Cancel an open equity order using the configured account PIN."""

        def operation() -> Any:
            context.client.require_writable()
            normalized_order_no = order_no.strip()
            if not normalized_order_no or len(normalized_order_no) > 40:
                raise InvalidOrderError("order_no ไม่ถูกต้อง")
            return context.client.equity().cancel_order(
                order_no=normalized_order_no,
                pin=context.client.profile.pin,
            )

        return run_tool(context, operation, warning=ORDER_WARNING, write_operation=True)

    register_tool(
        server,
        name="place_equity_order",
        title="Place equity order",
        description=(
            "WARNING: Submits an order to the selected demo or live equity account. "
            "Live orders can affect real money. Check symbol, side, price, volume, "
            "profile and market status first. For GTD, valid_till_date is "
            "required in YYYY-MM-DD format. "
            "The broker PIN is read from local config and is never an MCP argument."
        ),
        read_only=False,
        function=place_equity_order,
    )
    register_tool(
        server,
        name="cancel_equity_order",
        title="Cancel equity order",
        description=(
            "WARNING: Cancels an equity order at the selected broker account. "
            "Verify order_no and profile. The PIN is read from local config."
        ),
        read_only=False,
        function=cancel_equity_order,
    )
