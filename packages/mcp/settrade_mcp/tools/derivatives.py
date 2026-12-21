"""Derivatives account, positions and order tools."""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer
from settrade_core.exceptions import InvalidOrderError

from .common import ORDER_WARNING, ToolContext, register_tool, run_tool
from ..safety import validate_derivatives_order, validate_validity_date


def register_derivatives_tools(
    server: MCPServer,
    context: ToolContext,
    *,
    read_only: bool,
) -> None:
    """Register derivatives account reads and optional order writes."""

    def get_derivatives_positions() -> dict[str, Any]:
        """Read open positions from the configured derivatives account."""

        return run_tool(context, lambda: context.client.derivatives().get_portfolios())

    def get_derivatives_orders() -> dict[str, Any]:
        """List orders for the configured derivatives account."""

        return run_tool(context, lambda: context.client.derivatives().get_orders())

    def get_derivatives_trades() -> dict[str, Any]:
        """Read broker-reported matched executions for the derivatives account."""

        return run_tool(context, lambda: context.client.derivatives().get_trades())

    register_tool(
        server,
        name="get_derivatives_positions",
        title="Get derivatives positions",
        description="Read positions from the configured Settrade derivatives account.",
        read_only=True,
        function=get_derivatives_positions,
    )
    register_tool(
        server,
        name="get_derivatives_orders",
        title="Get derivatives orders",
        description="Read orders returned by Settrade for the configured derivatives account.",
        read_only=True,
        function=get_derivatives_orders,
    )
    register_tool(
        server,
        name="get_derivatives_trades",
        title="Get derivatives executions",
        description=(
            "Read matched derivatives trades returned by Settrade. Preserve broker "
            "fields such as match amount, fees, and entry date when provided."
        ),
        read_only=True,
        function=get_derivatives_trades,
    )

    if read_only:
        return

    def place_derivatives_order(
        symbol: str,
        side: str,
        position: str,
        volume: int,
        price: float,
        price_type: str = "Limit",
        validity_type: str = "Day",
        valid_till_date: str | None = None,
    ) -> dict[str, Any]:
        """WARNING: Submit a derivatives order to the selected Settrade account."""

        def operation() -> Any:
            context.client.require_writable()
            symbol_value, side_value, position_value, volume_value, price_value, type_value = (
                validate_derivatives_order(
                    symbol=symbol,
                    side=side,
                    position=position,
                    volume=volume,
                    price=price,
                    price_type=price_type,
                )
            )
            expiration_date = validate_validity_date(validity_type, valid_till_date)
            return context.client.derivatives().place_order(
                pin=context.client.profile.pin,
                symbol=symbol_value,
                side=side_value,
                position=position_value,
                volume=volume_value,
                price=price_value,
                price_type=type_value,
                validity_type=validity_type,
                validity_date_condition=expiration_date,
            )

        return run_tool(context, operation, warning=ORDER_WARNING, write_operation=True)

    def cancel_derivatives_order(order_no: int) -> dict[str, Any]:
        """WARNING: Cancel an open derivatives order using the configured PIN."""

        def operation() -> Any:
            context.client.require_writable()
            if isinstance(order_no, bool) or order_no <= 0:
                raise InvalidOrderError("order_no ต้องเป็นจำนวนเต็มบวก")
            return context.client.derivatives().cancel_order(
                order_no=order_no,
                pin=context.client.profile.pin,
            )

        return run_tool(context, operation, warning=ORDER_WARNING, write_operation=True)

    register_tool(
        server,
        name="place_derivatives_order",
        title="Place derivatives order",
        description=(
            "WARNING: Submits a derivatives order to the selected demo or live account. "
            "Live orders can affect real money. "
            "Check symbol, Long/Short side, Open/Close/Auto position, price, volume, "
            "profile and margin. For GTD, valid_till_date is required in "
            "YYYY-MM-DD format. The broker PIN is read from local config."
        ),
        read_only=False,
        function=place_derivatives_order,
    )
    register_tool(
        server,
        name="cancel_derivatives_order",
        title="Cancel derivatives order",
        description=(
            "WARNING: Cancels an order at the selected derivatives account. "
            "Verify order_no and profile. The PIN is read from local config."
        ),
        read_only=False,
        function=cancel_derivatives_order,
    )
