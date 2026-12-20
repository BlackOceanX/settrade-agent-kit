"""Technical analytics derived from broker-provided candle data."""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer
from settrade_core.exceptions import InvalidOrderError

from ..analytics import (
    candle_time_utc,
    calculate_indicators,
    calculate_range,
    calculate_volume,
    extract_candles,
)
from ..safety import validate_symbol
from .common import ToolContext, register_tool, run_tool


def _validate_symbols(symbols: list[str]) -> list[str]:
    if not isinstance(symbols, list) or not 1 <= len(symbols) <= 10:
        raise InvalidOrderError("symbols ต้องมีระหว่าง 1 ถึง 10 รายการ")
    normalized = [validate_symbol(symbol) for symbol in symbols]
    return list(dict.fromkeys(normalized))


def _validate_candle_request(interval: str, limit: int) -> str:
    allowed_intervals = {
        "1m", "3m", "5m", "10m", "15m", "30m", "60m",
        "120m", "240m", "1d", "1w", "1M",
    }
    if not isinstance(interval, str):
        raise InvalidOrderError("interval ต้องเป็นข้อความ")
    normalized_interval = interval.strip()
    if normalized_interval not in allowed_intervals:
        raise InvalidOrderError("interval ไม่รองรับโดย Settrade SDK v2")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise InvalidOrderError("limit ต้องอยู่ระหว่าง 1 ถึง 500")
    return normalized_interval


def _get_candles(context: ToolContext, symbol: str, interval: str, limit: int) -> Any:
    return context.client.market().get_candlestick(
        symbol=symbol,
        interval=interval,
        limit=limit,
    )


def register_analytics_tools(server: MCPServer, context: ToolContext) -> None:
    """Register multi-symbol and candle-derived technical analytics tools."""

    def multi_quote(symbols: list[str]) -> dict[str, Any]:
        """Read quote snapshots for one to ten symbols."""

        def operation() -> list[dict[str, Any]]:
            normalized_symbols = _validate_symbols(symbols)
            market = context.client.market()
            quotes = []
            for symbol in normalized_symbols:
                quotes.append(
                    context.client.execute(
                        lambda symbol=symbol: market.get_quote_symbol(symbol)
                    )
                )
            return [
                {"symbol": symbol, "quote": quote}
                for symbol, quote in zip(normalized_symbols, quotes)
            ]

        return run_tool(context, operation, already_executed=True)

    def get_technical_indicators(
        symbol: str,
        interval: str = "1d",
        limit: int = 100,
    ) -> dict[str, Any]:
        """Calculate RSI, MACD, SMA, EMA and Bollinger bands from candles."""

        def operation() -> dict[str, Any]:
            normalized_symbol = validate_symbol(symbol)
            normalized_interval = _validate_candle_request(interval, limit)
            payload = _get_candles(
                context,
                normalized_symbol,
                normalized_interval,
                limit,
            )
            candles = extract_candles(payload)
            return {
                "symbol": normalized_symbol,
                "interval": normalized_interval,
                "source": "Settrade SDK v2 historical candles",
                "last_candle_time_raw": candles[-1].time,
                "last_candle_time_utc": candle_time_utc(candles[-1].time),
                "indicators": calculate_indicators([candle.close for candle in candles]),
                "interpretation": (
                    "Derived indicators are descriptive calculations, not guaranteed "
                    "buy or sell signals."
                ),
            }

        return run_tool(context, operation)

    def get_multi_symbol_indicators(
        symbols: list[str],
        interval: str = "1d",
        limit: int = 100,
    ) -> dict[str, Any]:
        """Calculate the same candle indicators for up to ten symbols."""

        def operation() -> dict[str, Any]:
            normalized_symbols = _validate_symbols(symbols)
            normalized_interval = _validate_candle_request(interval, limit)
            market = context.client.market()
            results: list[dict[str, Any]] = []
            for normalized_symbol in normalized_symbols:
                payload = context.client.execute(
                    lambda normalized_symbol=normalized_symbol: market.get_candlestick(
                        symbol=normalized_symbol,
                        interval=normalized_interval,
                        limit=limit,
                    )
                )
                candles = extract_candles(payload)
                results.append(
                    {
                        "symbol": normalized_symbol,
                        "last_candle_time_raw": candles[-1].time,
                        "last_candle_time_utc": candle_time_utc(candles[-1].time),
                        "indicators": calculate_indicators(
                            [candle.close for candle in candles]
                        ),
                    }
                )
            return {
                "interval": normalized_interval,
                "source": "Settrade SDK v2 historical candles",
                "symbols": results,
                "interpretation": (
                    "Indicators describe historical prices and are not guaranteed "
                    "buy or sell signals."
                ),
            }

        return run_tool(context, operation, already_executed=True)

    def get_support_resistance(
        symbol: str,
        interval: str = "1d",
        lookback: int = 60,
    ) -> dict[str, Any]:
        """Return recent period high and low extrema as context only."""

        def operation() -> dict[str, Any]:
            normalized_symbol = validate_symbol(symbol)
            normalized_interval = _validate_candle_request(interval, lookback)
            payload = _get_candles(
                context,
                normalized_symbol,
                normalized_interval,
                lookback,
            )
            candles = extract_candles(payload)
            return {
                "symbol": normalized_symbol,
                "interval": normalized_interval,
                "source": "Settrade SDK v2 historical candles",
                "last_candle_time_raw": candles[-1].time,
                "last_candle_time_utc": candle_time_utc(candles[-1].time),
                "range": calculate_range(candles, lookback),
            }

        return run_tool(context, operation)

    def get_volume_analysis(
        symbol: str,
        interval: str = "1d",
        limit: int = 60,
    ) -> dict[str, Any]:
        """Summarize candle volumes without assigning a directional signal."""

        def operation() -> dict[str, Any]:
            normalized_symbol = validate_symbol(symbol)
            normalized_interval = _validate_candle_request(interval, limit)
            payload = _get_candles(
                context,
                normalized_symbol,
                normalized_interval,
                limit,
            )
            candles = extract_candles(payload)
            return {
                "symbol": normalized_symbol,
                "interval": normalized_interval,
                "source": "Settrade SDK v2 historical candles",
                "last_candle_time_raw": candles[-1].time,
                "last_candle_time_utc": candle_time_utc(candles[-1].time),
                "volume": calculate_volume(candles),
            }

        return run_tool(context, operation)

    register_tool(
        server,
        name="multi_quote",
        title="Get quotes for multiple symbols",
        description="Read quote snapshots for up to ten equity or derivatives symbols.",
        read_only=True,
        function=multi_quote,
    )
    register_tool(
        server,
        name="get_technical_indicators",
        title="Calculate technical indicators",
        description=(
            "Calculate SMA(20), EMA(20), RSI(14), MACD(12,26,9) and Bollinger "
            "Bands(20,2) from Settrade historical candles. Values are decimal "
            "strings; unavailable indicators are null when history is too short."
        ),
        read_only=True,
        function=get_technical_indicators,
    )
    register_tool(
        server,
        name="get_multi_symbol_indicators",
        title="Compare indicators across symbols",
        description="Calculate the same historical indicators for up to ten symbols.",
        read_only=True,
        function=get_multi_symbol_indicators,
    )
    register_tool(
        server,
        name="get_support_resistance",
        title="Get recent price range extrema",
        description=(
            "Return the highest observed high and lowest observed low over the "
            "requested candles. These are descriptive period extrema, not guaranteed "
            "support or resistance levels."
        ),
        read_only=True,
        function=get_support_resistance,
    )
    register_tool(
        server,
        name="get_volume_analysis",
        title="Summarize historical volume",
        description=(
            "Return recent candle volume, average volume, latest-to-average ratio "
            "and the latest broker-provided value field when present."
        ),
        read_only=True,
        function=get_volume_analysis,
    )
