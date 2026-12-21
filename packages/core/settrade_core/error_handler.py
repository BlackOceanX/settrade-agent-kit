"""Centralized Settrade SDK, HTTP and transport error mapping."""

from __future__ import annotations

import logging
import re
from typing import Any, Iterable

from .exceptions import (
    AuthenticationError,
    ConfigurationError,
    InsufficientBalanceError,
    InvalidOrderError,
    NetworkError,
    OrderRejectedError,
    PermissionError,
    RateLimitError,
    SessionExpiredError,
    SettradeError,
)

LOGGER = logging.getLogger("settrade_agent_kit.errors")

PUBLIC_MESSAGES: dict[str, str] = {
    "AUTH_FAILED": AuthenticationError.default_message,
    "SESSION_EXPIRED": SessionExpiredError.default_message,
    "RATE_LIMITED": RateLimitError.default_message,
    "INSUFFICIENT_BALANCE": InsufficientBalanceError.default_message,
    "INVALID_ORDER": InvalidOrderError.default_message,
    "ORDER_REJECTED": OrderRejectedError.default_message,
    "PERMISSION_DENIED": PermissionError.default_message,
    "NETWORK_ERROR": NetworkError.default_message,
    "CONFIG_ERROR": ConfigurationError.default_message,
    "UNKNOWN_ERROR": SettradeError.default_message,
}

_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(api[_ -]?key|app[_ -]?(?:id|secret)|pin|password|"
    r"authorization|token|access[_ -]?token|refresh[_ -]?token)\b"
    r"(\s*[:=]\s*)([^\s,;]+)"
)


def sanitize_detail(value: Any, secrets: Iterable[str] = ()) -> str | None:
    """Redact credentials from a bounded error detail string."""

    if value is None:
        return None
    detail = str(value)
    for secret in secrets:
        if secret:
            detail = detail.replace(secret, "[REDACTED]")
    detail = _SECRET_ASSIGNMENT.sub(r"\1\2[REDACTED]", detail)
    detail = re.sub(r"(?i)\bBearer\s+\S+", "Bearer [REDACTED]", detail)
    detail = re.sub(r"\s+", " ", detail).strip()
    return detail[:500] or None


def map_exception(exc: BaseException) -> SettradeError:
    """Map Settrade SDK errors, HTTP status and common transport failures."""

    if isinstance(exc, SettradeError):
        return exc

    status = getattr(exc, "status_code", None)
    if status is None:
        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None)
    try:
        status_code = int(status) if status is not None else None
    except (TypeError, ValueError):
        status_code = None

    sdk_code = str(getattr(exc, "code", "") or "").upper()
    raw = str(exc)
    text = f"{sdk_code} {raw}".lower()
    normalized_text = re.sub(r"[^a-z0-9]+", " ", text)
    normalized_code = re.sub(r"[^A-Z0-9]+", " ", sdk_code)
    error_type = type(exc).__name__.lower()

    if status_code == 429 or any(
        token in normalized_text
        for token in ("rate limit", "too many request", "throttl")
    ) or any(token in normalized_code for token in ("RATE LIMIT", "TOO MANY", "THROTTL")):
        return RateLimitError(detail=raw, status_code=status_code)
    if any(
        token in normalized_text
        for token in (
            "insufficient balance",
            "insufficient fund",
            "insufficient margin",
            "insufficient buying power",
            "not enough margin",
            "not enough cash",
            "not enough funds",
            "not enough balance",
            "margin insufficient",
        )
    ) or any(token in normalized_code for token in ("INSUFFICIENT", "NO MARGIN")):
        return InsufficientBalanceError(detail=raw, status_code=status_code)
    if any(token in normalized_text for token in ("order rejected", "order reject", "rejected by")) or any(
        token in normalized_code for token in ("REJECT", "RISK")
    ):
        return OrderRejectedError(detail=raw, status_code=status_code)
    if status_code == 403 or any(
        token in normalized_text
        for token in ("permission denied", "forbidden", "not authorized", "not allow")
    ) or any(token in normalized_code for token in ("PERMISSION", "FORBIDDEN", "SCOPE")):
        return PermissionError(detail=raw, status_code=status_code)
    if (
        "session" in normalized_code and any(word in normalized_code for word in ("EXPIRED", "INVALID"))
    ) or any(token in normalized_code for token in ("TOKEN EXPIRED", "TOKEN INVALID")) or any(
        token in normalized_text
        for token in ("session expired", "token expired", "invalid access token", "expired token")
    ):
        return SessionExpiredError(detail=raw, status_code=status_code)
    if "permission" in error_type or "forbidden" in error_type:
        return PermissionError(detail=raw, status_code=status_code)
    if "authentication" in error_type or "auth" in error_type:
        return AuthenticationError(detail=raw, status_code=status_code)
    if any(
        token in normalized_text
        for token in (
            "invalid api key",
            "invalid app id",
            "invalid app secret",
            "invalid signature",
            "login failed",
            "authentication failed",
            "bad credentials",
        )
    ) or any(
        token in normalized_code
        for token in (
            "AUTH",
            "LOGIN",
            "CREDENTIAL",
            "API KEY INVALID",
            "APP ID INVALID",
            "APP SECRET INVALID",
            "SIGNATURE INVALID",
        )
    ):
        return AuthenticationError(detail=raw, status_code=status_code)
    if status_code == 401:
        if any(token in normalized_text for token in ("expired", "invalid token", "session", "refresh token")):
            return SessionExpiredError(detail=raw, status_code=status_code)
        return AuthenticationError(detail=raw, status_code=status_code)
    if any(token in normalized_text for token in ("invalid pin", "incorrect pin", "wrong pin", "pin mismatch")) or "PIN INVALID" in normalized_code:
        return PermissionError(detail=raw, status_code=status_code)
    if status_code == 402:
        return InsufficientBalanceError(detail=raw, status_code=status_code)
    if any(
        token in normalized_text
        for token in ("invalid order", "invalid symbol", "invalid price", "invalid volume", "bad request")
    ):
        return InvalidOrderError(detail=raw, status_code=status_code)
    if status_code in (400, 422):
        return InvalidOrderError(detail=raw, status_code=status_code)
    if status_code == 404:
        if "invalid account" in normalized_text or (
            "account" in normalized_text and "not found" in normalized_text
        ):
            return ConfigurationError(detail=raw, status_code=status_code)
        if "not found" in normalized_text and any(
            label in normalized_text for label in ("order", "symbol")
        ):
            return InvalidOrderError(detail=raw, status_code=status_code)
    if status_code is not None and status_code >= 500:
        return NetworkError(detail=raw, status_code=status_code)
    if any(
        token in normalized_text
        for token in (
            "disconnected",
            "connection refused",
            "temporarily unavailable",
            "service unavailable",
            "gateway timeout",
            "network failure",
        )
    ):
        return NetworkError(detail=raw, status_code=status_code)

    # Requests/httpx errors often expose their response status only through
    # .response, while SDK errors expose code and status_code directly.
    if any(token in error_type for token in ("timeout", "connection", "network")):
        return NetworkError(detail=raw, status_code=status_code)
    if any(token in normalized_code for token in ("INVALID", "BAD REQUEST", "SYMBOL", "PRICE", "VOLUME")):
        return InvalidOrderError(detail=raw, status_code=status_code)
    return SettradeError(detail=raw, status_code=status_code)


def error_result(
    exc: BaseException,
    *,
    secrets: Iterable[str] = (),
    write_operation: bool = False,
) -> dict[str, Any]:
    """Return a structured error; never invite blind retries of broker writes."""

    mapped = map_exception(exc)
    detail = sanitize_detail(mapped.detail or str(exc), secrets)
    message = PUBLIC_MESSAGES.get(mapped.code, PUBLIC_MESSAGES["UNKNOWN_ERROR"])
    outcome_unknown = write_operation and mapped.code in {"NETWORK_ERROR", "UNKNOWN_ERROR"}
    if outcome_unknown:
        message = (
            "ไม่ทราบว่าคำสั่งซื้อขายหรือยกเลิกสำเร็จหรือไม่ "
            "ตรวจสอบสถานะคำสั่งกับโบรกเกอร์ก่อนดำเนินการต่อ ห้ามส่งซ้ำอัตโนมัติ"
        )

    log = LOGGER.warning if mapped.code == "RATE_LIMITED" else LOGGER.error
    log("Settrade operation failed code=%s", mapped.code)

    error: dict[str, Any] = {
        "code": mapped.code,
        "message": message,
        "retryable": mapped.retryable and not write_operation,
    }
    if outcome_unknown:
        error["outcome_unknown"] = True
    if detail:
        error["detail"] = detail
    return {"success": False, "error": error}
