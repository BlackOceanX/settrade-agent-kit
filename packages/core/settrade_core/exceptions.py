"""Stable application exceptions used across the Settrade client and MCP tools."""

from __future__ import annotations


class SettradeError(Exception):
    """Base error with a stable machine-readable code and retry policy."""

    code = "UNKNOWN_ERROR"
    retryable = False
    default_message = "เกิดข้อผิดพลาดที่ไม่ทราบสาเหตุ"

    def __init__(
        self,
        message: str | None = None,
        *,
        detail: str | None = None,
        status_code: int | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.detail = detail
        self.status_code = status_code
        super().__init__(self.message)


class AuthenticationError(SettradeError):
    """Credentials were rejected or could not authenticate."""

    code = "AUTH_FAILED"
    default_message = "ยืนยันตัวตนกับ Settrade ไม่สำเร็จ กรุณาตรวจสอบ App ID, Secret และ App Code"


class SessionExpiredError(AuthenticationError):
    """The access session expired and could not be recovered."""

    code = "SESSION_EXPIRED"
    retryable = True
    default_message = "Session หมดอายุและระบบ re-login ไม่สำเร็จ กรุณาตรวจสอบการเชื่อมต่อแล้ว restart MCP"


class RateLimitError(SettradeError):
    """Settrade or the local request limiter rejected a request."""

    code = "RATE_LIMITED"
    retryable = True
    default_message = "เรียก Settrade API ถี่เกินไป กรุณารอสักครู่แล้วลองใหม่"


class InsufficientBalanceError(SettradeError):
    """The account lacks cash, credit or margin for the requested order."""

    code = "INSUFFICIENT_BALANCE"
    default_message = "เงินสดหรือหลักประกันในบัญชีไม่เพียงพอสำหรับคำสั่งนี้"


class InvalidOrderError(SettradeError):
    """Order parameters or symbol were not accepted."""

    code = "INVALID_ORDER"
    default_message = "ข้อมูลคำสั่งซื้อขายไม่ถูกต้อง กรุณาตรวจสอบ symbol, ราคา, จำนวน และชนิดคำสั่ง"


class OrderRejectedError(SettradeError):
    """The broker or exchange rejected a syntactically valid order."""

    code = "ORDER_REJECTED"
    default_message = "โบรกเกอร์หรือระบบตลาดปฏิเสธคำสั่งซื้อขาย"


class PermissionError(SettradeError):
    """The API key or account does not have the requested permission."""

    code = "PERMISSION_DENIED"
    default_message = "API key หรือบัญชีไม่มีสิทธิ์ทำรายการนี้ กรุณาติดต่อโบรกเกอร์"


class NetworkError(SettradeError):
    """The Settrade API could not be reached or returned a transient failure."""

    code = "NETWORK_ERROR"
    retryable = True
    default_message = "เชื่อมต่อ Settrade API ไม่สำเร็จ กรุณาตรวจสอบเครือข่ายแล้วลองใหม่"


class ConfigurationError(SettradeError):
    """The local profile is absent or invalid."""

    code = "CONFIG_ERROR"
    default_message = "การตั้งค่า Settrade ไม่ถูกต้อง กรุณาตรวจสอบ ~/.settrade/config.toml"
