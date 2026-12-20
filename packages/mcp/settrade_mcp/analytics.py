"""Precision-aware analytics for Settrade historical candles."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, localcontext
from typing import Any


@dataclass(frozen=True, slots=True)
class Candle:
    """One normalized OHLCV candle."""

    close: Decimal
    high: Decimal | None = None
    low: Decimal | None = None
    volume: Decimal | None = None
    value: Decimal | None = None
    time: Any = None


def sdk_decimal(value: Any) -> Decimal:
    """Convert numeric SDK values and DecimalValueDto objects without floats.

    Read a DecimalValueDto's reported ``value`` directly and leave its
    ``decimalPlaces`` metadata unchanged in the original tool response.
    """

    if isinstance(value, dict) and "value" in value and (
        "decimalPlaces" in value or "decimal_places" in value
    ):
        value = value["value"]
    elif not isinstance(value, (str, int, float, Decimal, bool)) and hasattr(value, "value"):
        value = value.value

    if isinstance(value, bool) or value is None:
        raise ValueError("candle field is not numeric")
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, float):
        result = Decimal(str(value))
    elif isinstance(value, (int, str)):
        try:
            result = Decimal(str(value).strip())
        except InvalidOperation as exc:
            raise ValueError("candle field is not numeric") from exc
    else:
        raise ValueError("candle field is not numeric")
    if not result.is_finite():
        raise ValueError("candle field is not finite")
    return result


def _field(row: dict[str, Any], *names: str) -> Any:
    for name in names:
        if name in row:
            return row[name]
        snake = []
        for char in name:
            if char.isupper():
                snake.extend(("_", char.lower()))
            else:
                snake.append(char)
        if "".join(snake) in row:
            return row["".join(snake)]
    return None


def _optional_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        return sdk_decimal(value)
    except ValueError:
        return None


def _timestamp_key(value: Any) -> tuple[int, Any]:
    if value is None:
        return (0, "")
    try:
        return (1, sdk_decimal(value))
    except ValueError:
        return (2, str(value))


def extract_candles(payload: Any) -> list[Candle]:
    """Normalize row- or column-oriented Settrade candle response payloads."""

    if isinstance(payload, dict):
        close_values = payload.get("close")
        if isinstance(close_values, list):
            length = len(close_values)

            def column(*keys: str) -> list[Any]:
                for key in keys:
                    values = payload.get(key)
                    if isinstance(values, list):
                        return values
                return []

            columns = {
                "time": column("time", "timestamp", "date"),
                "high": column("high"),
                "low": column("low"),
                "volume": column("volume"),
                "value": column("value", "turnover"),
            }
            rows: list[dict[str, Any]] = []
            for index, close in enumerate(close_values):
                row: dict[str, Any] = {"close": close}
                for key, values in columns.items():
                    if index < len(values):
                        row[key] = values[index]
                rows.append(row)
        else:
            rows = []
            for nested_key in ("candles", "candlestick", "data", "items"):
                nested = payload.get(nested_key)
                if isinstance(nested, (dict, list)):
                    return extract_candles(nested)
            if not rows:
                raise ValueError("Settrade candle response did not contain a close series")
    elif isinstance(payload, list):
        rows = [row for row in payload if isinstance(row, dict)]
    else:
        raise ValueError("Settrade candle response has an unsupported shape")

    candles: list[Candle] = []
    for row in rows:
        close = _optional_decimal(_field(row, "close", "closingPrice"))
        if close is None:
            continue
        candles.append(
            Candle(
                close=close,
                high=_optional_decimal(_field(row, "high", "highPrice")),
                low=_optional_decimal(_field(row, "low", "lowPrice")),
                volume=_optional_decimal(_field(row, "volume", "totalVolume")),
                value=_optional_decimal(_field(row, "value", "turnover", "totalValue")),
                time=_field(row, "time", "timestamp", "date", "datetime"),
            )
        )
    if not candles:
        raise ValueError("Settrade candle response contained no usable close values")
    if any(candle.time is not None for candle in candles):
        candles.sort(key=lambda candle: _timestamp_key(candle.time))
    return candles


def decimal_text(value: Decimal | None) -> str | None:
    """Format a Decimal as a compact JSON-safe decimal string."""

    if value is None:
        return None
    rendered = format(value, "f")
    if "." in rendered:
        rendered = rendered.rstrip("0").rstrip(".")
    return "0" if rendered in {"", "-0"} else rendered


def candle_time_utc(value: Any) -> str | None:
    """Format Unix-second or Unix-millisecond candle times as UTC ISO strings."""

    if value is None:
        return None
    try:
        timestamp = sdk_decimal(value)
    except ValueError:
        return None
    if abs(timestamp) >= Decimal("100000000000"):
        timestamp /= Decimal(1000)
    if abs(timestamp) < Decimal("1000000000"):
        return None
    return datetime.fromtimestamp(float(timestamp), tz=timezone.utc).isoformat()


def _mean(values: list[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / Decimal(len(values))


def _ema_series(values: list[Decimal], period: int) -> list[Decimal | None]:
    result: list[Decimal | None] = [None] * len(values)
    if len(values) < period:
        return result
    previous = _mean(values[:period])
    result[period - 1] = previous
    alpha = Decimal(2) / Decimal(period + 1)
    for index in range(period, len(values)):
        previous = values[index] * alpha + previous * (Decimal(1) - alpha)
        result[index] = previous
    return result


def calculate_indicators(closes: list[Decimal]) -> dict[str, Any]:
    """Calculate common indicators using Decimal arithmetic only."""

    with localcontext() as context:
        context.prec = 36
        sma_period = 20
        sma = _mean(closes[-sma_period:]) if len(closes) >= sma_period else None
        ema20_series = _ema_series(closes, 20)
        ema20 = ema20_series[-1] if ema20_series else None

        rsi: Decimal | None = None
        rsi_period = 14
        if len(closes) > rsi_period:
            changes = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
            gains = [max(change, Decimal(0)) for change in changes]
            losses = [max(-change, Decimal(0)) for change in changes]
            average_gain = _mean(gains[:rsi_period])
            average_loss = _mean(losses[:rsi_period])
            for index in range(rsi_period, len(changes)):
                average_gain = (
                    average_gain * Decimal(rsi_period - 1) + gains[index]
                ) / Decimal(rsi_period)
                average_loss = (
                    average_loss * Decimal(rsi_period - 1) + losses[index]
                ) / Decimal(rsi_period)
            if average_gain == 0 and average_loss == 0:
                rsi = Decimal(50)
            elif average_loss == 0:
                rsi = Decimal(100)
            else:
                relative_strength = average_gain / average_loss
                rsi = Decimal(100) - Decimal(100) / (Decimal(1) + relative_strength)

        ema12 = _ema_series(closes, 12)
        ema26 = _ema_series(closes, 26)
        macd_values: list[Decimal] = []
        for fast, slow in zip(ema12, ema26):
            if fast is not None and slow is not None:
                macd_values.append(fast - slow)
        macd_line = macd_values[-1] if macd_values else None
        macd_signal_series = _ema_series(macd_values, 9)
        macd_signal = macd_signal_series[-1] if macd_signal_series else None
        macd_histogram = (
            macd_line - macd_signal
            if macd_line is not None and macd_signal is not None
            else None
        )

        bollinger_middle: Decimal | None = None
        bollinger_upper: Decimal | None = None
        bollinger_lower: Decimal | None = None
        if len(closes) >= 20:
            window = closes[-20:]
            bollinger_middle = _mean(window)
            variance = sum(
                ((item - bollinger_middle) ** 2 for item in window), Decimal(0)
            ) / Decimal(20)
            deviation = variance.sqrt()
            bollinger_upper = bollinger_middle + Decimal(2) * deviation
            bollinger_lower = bollinger_middle - Decimal(2) * deviation

        return {
            "observations": len(closes),
            "sma_20": decimal_text(sma),
            "ema_20": decimal_text(ema20),
            "rsi_14": decimal_text(rsi),
            "macd_12_26_9": {
                "line": decimal_text(macd_line),
                "signal": decimal_text(macd_signal),
                "histogram": decimal_text(macd_histogram),
            },
            "bollinger_20_2": {
                "middle": decimal_text(bollinger_middle),
                "upper": decimal_text(bollinger_upper),
                "lower": decimal_text(bollinger_lower),
            },
            "unavailable_when_history_is_short": [
                name
                for name, value in (
                    ("sma_20", sma),
                    ("ema_20", ema20),
                    ("rsi_14", rsi),
                    ("macd_12_26_9.line", macd_line),
                    ("macd_12_26_9.signal", macd_signal),
                    ("bollinger_20_2", bollinger_middle),
                )
                if value is None
            ],
        }


def calculate_range(candles: list[Candle], lookback: int) -> dict[str, Any]:
    """Return recent observed high/low extrema, not interpreted signals."""

    window = candles[-lookback:]
    highs = [candle.high for candle in window if candle.high is not None]
    lows = [candle.low for candle in window if candle.low is not None]
    return {
        "lookback": len(window),
        "highest_observed_price": decimal_text(max(highs)) if highs else None,
        "lowest_observed_price": decimal_text(min(lows)) if lows else None,
        "interpretation": "Observed period extrema; not a guaranteed support or resistance level.",
    }


def calculate_volume(candles: list[Candle]) -> dict[str, Any]:
    """Summarize observed candle volume and broker value fields."""

    volumes = [candle.volume for candle in candles if candle.volume is not None]
    latest = candles[-1].volume if candles else None
    latest_value = candles[-1].value if candles else None
    average = _mean(volumes) if volumes else None
    ratio = latest / average if latest is not None and average else None
    return {
        "observations": len(candles),
        "latest_volume": decimal_text(latest),
        "average_volume": decimal_text(average),
        "latest_vs_average_ratio": decimal_text(ratio),
        "latest_value": decimal_text(latest_value),
    }
