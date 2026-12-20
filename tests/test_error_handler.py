from __future__ import annotations

import unittest

from settrade_core.error_handler import error_result, map_exception


class _HTTPError(Exception):
    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        super().__init__(message)


class AccountErrorMappingTests(unittest.TestCase):
    def test_account_not_found_is_configuration_error(self) -> None:
        mapped = map_exception(_HTTPError(404, "G001: Account not found"))
        self.assertEqual(mapped.code, "CONFIG_ERROR")

    def test_order_not_found_remains_invalid_order(self) -> None:
        mapped = map_exception(_HTTPError(404, "Order 123 not found"))
        self.assertEqual(mapped.code, "INVALID_ORDER")

    def test_symbol_not_found_is_invalid_order(self) -> None:
        mapped = map_exception(_HTTPError(404, "Symbol ABC not found"))
        self.assertEqual(mapped.code, "INVALID_ORDER")

    def test_unknown_404_is_not_assumed_to_be_an_invalid_order(self) -> None:
        mapped = map_exception(_HTTPError(404, "Resource unavailable"))
        self.assertEqual(mapped.code, "UNKNOWN_ERROR")

    def test_account_number_is_redacted_from_error_detail(self) -> None:
        result = error_result(
            _HTTPError(404, "Account 098-123456-7 not found"),
            secrets=("098-123456-7",),
        )
        self.assertEqual(result["error"]["code"], "CONFIG_ERROR")
        self.assertNotIn("098-123456-7", result["error"]["detail"])


if __name__ == "__main__":
    unittest.main()
