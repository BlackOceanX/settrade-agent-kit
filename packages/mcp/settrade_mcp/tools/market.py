"""Market data tools backed by Settrade SDK v2."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from settrade_core.exceptions import InvalidOrderError

from .common import ToolContext, register_tool, run_tool
from ..safety import validate_symbol


def register_market_tools(server: MCPServer, context: ToolContext) -> None:
    """Register quote, candle, orderbook and symbol snapshot tools."""

    def get_quote(symbol: str) -> dict[str, Any]:
        """Get the latest Settrade quote for a stock or derivatives symbol."""

        return run_tool(
            context,
            lambda: context.client.market().get_quote_symbol(validate_symbol(symbol)),
        )

    def get_candles(
        symbol: str,
        interval: str = "1d",
        limit: int = 100,
    ) -> dict[str, Any]:
        """Get historical candlesticks; limit must be between 1 and 500."""

        def operation() -> Any:
            normalized_symbol = validate_symbol(symbol)
            if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
                raise InvalidOrderError("limit ต้องอยู่ระหว่าง 1 ถึง 500")
            if not interval.strip():
                raise InvalidOrderError("interval ห้ามเป็นค่าว่าง")
            allowed_intervals = {
                "1m", "3m", "5m", "10m", "15m", "30m", "60m",
                "120m", "240m", "1d", "1w", "1M",
            }
            if interval.strip() not in allowed_intervals:
                raise InvalidOrderError(
                    "interval ต้องเป็น 1m, 3m, 5m, 10m, 15m, 30m, 60m, "
                    "120m, 240m, 1d, 1w หรือ 1M"
                )
            return context.client.market().get_candlestick(
                symbol=normalized_symbol,
                interval=interval.strip(),
                limit=limit,
            )

        return run_tool(context, operation)

    def get_orderbook(symbol: str, timeout_seconds: float = 4.0) -> dict[str, Any]:
        """Get one realtime top-of-book bids/offers snapshot from Settrade MQTT."""

        def operation() -> Any:
            normalized_symbol = validate_symbol(symbol)
            if (
                isinstance(timeout_seconds, bool)
                or not isinstance(timeout_seconds, (int, float))
                or not 1 <= timeout_seconds <= 15
            ):
                raise InvalidOrderError("timeout_seconds ต้องอยู่ระหว่าง 1 ถึง 15")
            return context.client.get_orderbook(normalized_symbol, timeout_seconds)

        return run_tool(context, operation, already_executed=True)

    def get_symbol_info(symbol: str) -> dict[str, Any]:
        """Return the SDK quote snapshot; Settrade SDK v2 has no separate symbol master call."""

        return run_tool(
            context,
            lambda: context.client.market().get_quote_symbol(validate_symbol(symbol)),
        )

    def market_status(
        market_type: Literal["equity", "derivatives"] = "equity",
        exchange: str = "SET",
        timeout_seconds: float = 4.0,
    ) -> dict[str, Any]:
        """Read the current exchange status from Settrade realtime exchange info."""

        def operation() -> dict[str, Any]:
            normalized_exchange = validate_symbol(exchange)
            if not 1 <= timeout_seconds <= 15:
                raise InvalidOrderError("timeout_seconds ต้องอยู่ระหว่าง 1 ถึง 15")
            payload = context.client.get_market_status(
                market_type,
                normalized_exchange,
                timeout_seconds,
            )
            return {
                "market_type": market_type,
                "exchange": normalized_exchange,
                "observed_at": datetime.now(timezone.utc).isoformat(),
                "observed_at_timezone": "UTC",
                "source": "Settrade SDK v2 realtime exchange-info MQTT",
                "market_info": payload.get("market_info", payload),
            }

        return run_tool(context, operation, already_executed=True)

    register_tool(
        server,
        name="get_quote",
        title="Get Settrade quote",
        description="Read the current Settrade quote. This tool does not place orders.",
        read_only=True,
        function=get_quote,
    )
    register_tool(
        server,
        name="get_candles",
        title="Get historical candles",
        description="Read historical Settrade candlesticks for a symbol and interval.",
        read_only=True,
        function=get_candles,
    )
    register_tool(
        server,
        name="get_orderbook",
        title="Get bids and offers",
        description="Read one realtime bids/offers snapshot over the official SDK MQTT connection.",
        read_only=True,
        function=get_orderbook,
    )
    register_tool(
        server,
        name="get_bids_offers",
        title="Get bids and offers",
        description="Alias of get_orderbook; reads one realtime bids/offers snapshot.",
        read_only=True,
        function=get_orderbook,
    )
    register_tool(
        server,
        name="get_symbol_info",
        title="Get symbol snapshot",
        description=(
            "Read the quote snapshot returned by the Settrade SDK. The SDK does not "
            "provide a separate symbol-master endpoint."
        ),
        read_only=True,
        function=get_symbol_info,
    )
    register_tool(
        server,
        name="market_status",
        title="Get current market status",
        description=(
            "Read the current exchange status from Settrade realtime exchange info. "
            "Use market_type='equity', exchange='SET' for equities or "
            "market_type='derivatives', exchange='TXI' for the TFEX index market. "
            "This is a live status snapshot, not a holiday calendar or a prediction."
        ),
        read_only=True,
        function=market_status,
    )
