from __future__ import annotations

import unittest
from decimal import Decimal

from settrade_mcp.analytics import (
    candle_time_utc,
    calculate_indicators,
    calculate_range,
    calculate_volume,
    extract_candles,
    sdk_decimal,
)
from settrade_mcp.safety import json_safe


class AnalyticsTests(unittest.TestCase):
    def test_decimal_value_dto_value_is_not_scaled(self) -> None:
        value = sdk_decimal({"value": "123.4500", "decimalPlaces": 4})
        self.assertEqual(value, Decimal("123.4500"))

    def test_json_serializer_preserves_decimal_digits(self) -> None:
        value = Decimal("1234567890123.123456789")
        self.assertEqual(json_safe({"value": value, "decimalPlaces": 9}), {
            "value": "1234567890123.123456789",
            "decimalPlaces": 9,
        })

    def test_epoch_candle_time_is_reported_in_utc(self) -> None:
        self.assertEqual(
            candle_time_utc(1797526800),
            "2026-12-17T17:00:00+00:00",
        )

    def test_extracts_and_time_sorts_column_oriented_candles(self) -> None:
        candles = extract_candles(
            {
                "time": [2, 1],
                "close": ["20.00", {"value": "10.00", "decimalPlaces": 2}],
                "high": ["21", "11"],
                "low": ["19", "9"],
                "volume": [200, 100],
                "value": [4000, 1000],
            }
        )
        self.assertEqual([candle.close for candle in candles], [Decimal("10.00"), Decimal("20.00")])
        self.assertEqual(calculate_range(candles, 2)["highest_observed_price"], "21")
        self.assertEqual(calculate_volume(candles)["latest_volume"], "200")

    def test_short_history_returns_null_indicators(self) -> None:
        indicators = calculate_indicators([Decimal("1"), Decimal("2")])
        self.assertEqual(indicators["sma_20"], None)
        self.assertEqual(indicators["rsi_14"], None)
        self.assertEqual(indicators["macd_12_26_9"]["line"], None)

    def test_full_history_calculates_indicator_families(self) -> None:
        closes = [Decimal(index) for index in range(1, 41)]
        indicators = calculate_indicators(closes)
        self.assertEqual(indicators["sma_20"], "30.5")
        self.assertEqual(indicators["rsi_14"], "100")
        self.assertIsNotNone(indicators["macd_12_26_9"]["line"])
        self.assertIsNotNone(indicators["macd_12_26_9"]["signal"])
        self.assertIsNotNone(indicators["bollinger_20_2"]["upper"])


if __name__ == "__main__":
    unittest.main()
