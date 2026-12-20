from __future__ import annotations

import unittest
from decimal import Decimal

from settrade_core.client import SettradeClient


class _Response:
    text = '{"value": 1234567890123.123456789, "decimalPlaces": 9}'
    ok = True
    status_code = 200


class DecimalResponseParserTests(unittest.TestCase):
    def test_sdk_json_fractions_are_parsed_as_decimal(self) -> None:
        SettradeClient._install_decimal_response_parser()
        from settrade_v2.util import response_to_dict

        result = response_to_dict(_Response())
        self.assertIsInstance(result["value"], Decimal)
        self.assertEqual(result["value"], Decimal("1234567890123.123456789"))


if __name__ == "__main__":
    unittest.main()
