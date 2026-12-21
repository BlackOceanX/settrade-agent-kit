"""Input validation and output scrubbing shared by MCP tool modules."""

from __future__ import annotations

import math
import re
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from settrade_core.exceptions import InvalidOrderError

_SYMBOL = re.compile(r"^[A-Za-z0-9._-]{1,32}$")
_ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_SENSITIVE_KEYS = {
    "pin",
    "password",
    "appsecret",
    "app_secret",
    "appid",
    "secret",
    "apikey",
    "api_key",
    "authorization",
    "token",
    "accesstoken",
    "access_token",
    "refreshtoken",
    "refresh_token",
}


def validate_symbol(symbol: str) -> str:
    """Validate and normalize a Settrade symbol."""

    if not isinstance(symbol, str):
        raise InvalidOrderError("symbol ต้องเป็นข้อความ")
    normalized = symbol.strip().upper()
    if not _SYMBOL.fullmatch(normalized):
        raise InvalidOrderError("symbol ต้องเป็นตัวอักษร ตัวเลข จุด ขีด หรือ underscore")
    return normalized


def validate_volume(volume: int) -> int:
    """Validate a positive integer order volume."""

    if isinstance(volume, bool) or not isinstance(volume, int) or volume <= 0:
        raise InvalidOrderError("volume ต้องเป็นจำนวนเต็มบวก")
    return volume


def validate_validity_date(validity_type: str, valid_till_date: str | None) -> str | None:
    """Require a strict calendar date for GTD and reject dates on other types."""

    if validity_type not in {"Day", "FOK", "IOC", "GTD", "GTC"}:
        raise InvalidOrderError("validity_type ไม่รองรับ")
    if validity_type != "GTD":
        if valid_till_date is not None:
            raise InvalidOrderError("valid_till_date ใช้ได้เฉพาะ validity_type=GTD")
        return None
    if not isinstance(valid_till_date, str) or not _ISO_DATE.fullmatch(valid_till_date):
        raise InvalidOrderError("GTD ต้องระบุ valid_till_date รูปแบบ YYYY-MM-DD")
    try:
        date.fromisoformat(valid_till_date)
    except ValueError as exc:
        raise InvalidOrderError("valid_till_date ไม่ใช่วันที่จริง") from exc
    return valid_till_date


def _normalize_price_type(value: str) -> str | None:
    """Return Settrade's expected casing for the supported price types."""

    choices = {
        "limit": "Limit",
        "ato": "ATO",
        "atc": "ATC",
        "market": "Market",
    }
    return choices.get(value.strip().lower())


def validate_equity_order(
    *,
    symbol: str,
    side: str,
    volume: int,
    price: float,
    price_type: str,
) -> tuple[str, str, int, float, str]:
    """Validate equity order fields before calling the SDK."""

    normalized_symbol = validate_symbol(symbol)
    normalized_side = side.strip().capitalize()
    if normalized_side not in {"Buy", "Sell"}:
        raise InvalidOrderError("side ของ equity ต้องเป็น Buy หรือ Sell")
    normalized_type = _normalize_price_type(price_type)
    if normalized_type is None:
        raise InvalidOrderError("price_type ของ equity ไม่รองรับ")
    if not math.isfinite(price):
        raise InvalidOrderError("price ต้องเป็นตัวเลขที่มีค่าจำกัด")
    if normalized_type == "Limit" and price <= 0:
        raise InvalidOrderError("คำสั่ง Limit ต้องมี price มากกว่า 0")
    if price < 0:
        raise InvalidOrderError("price ต้องไม่น้อยกว่า 0")
    return (
        normalized_symbol,
        normalized_side,
        validate_volume(volume),
        float(price),
        normalized_type,
    )


def validate_derivatives_order(
    *,
    symbol: str,
    side: str,
    position: str,
    volume: int,
    price: float,
    price_type: str,
) -> tuple[str, str, str, int, float, str]:
    """Validate derivatives order fields before calling the SDK."""

    normalized_symbol = validate_symbol(symbol)
    normalized_side = side.strip().capitalize()
    if normalized_side not in {"Long", "Short"}:
        raise InvalidOrderError("side ของ derivatives ต้องเป็น Long หรือ Short")
    normalized_position = position.strip().capitalize()
    if normalized_position not in {"Open", "Close", "Auto"}:
        raise InvalidOrderError("position ต้องเป็น Open, Close หรือ Auto")
    normalized_type = _normalize_price_type(price_type)
    if normalized_type is None:
        raise InvalidOrderError("price_type ของ derivatives ไม่รองรับ")
    if not math.isfinite(price):
        raise InvalidOrderError("price ต้องเป็นตัวเลขที่มีค่าจำกัด")
    if normalized_type == "Limit" and price <= 0:
        raise InvalidOrderError("คำสั่ง Limit ต้องมี price มากกว่า 0")
    if price < 0:
        raise InvalidOrderError("price ต้องไม่น้อยกว่า 0")
    return (
        normalized_symbol,
        normalized_side,
        normalized_position,
        validate_volume(volume),
        float(price),
        normalized_type,
    )


def json_safe(value: Any) -> Any:
    """Convert SDK values to JSON-safe objects and remove credential fields."""

    if isinstance(value, dict):
        clean: dict[str, Any] = {}
        for key, item in value.items():
            normalized_key = str(key).replace("-", "").replace(" ", "").lower()
            if normalized_key in _SENSITIVE_KEYS:
                continue
            clean[str(key)] = json_safe(item)
        return clean
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Decimal):
        return format(value, "f") if value.is_finite() else None
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if hasattr(value, "to_dict"):
        try:
            return json_safe(value.to_dict())
        except Exception:
            return str(value)
    return str(value)
