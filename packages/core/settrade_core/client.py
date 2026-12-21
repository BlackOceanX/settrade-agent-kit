"""Settrade Investor wrapper with shared session, safe logging and recovery."""

from __future__ import annotations

import importlib
import json
import logging
import threading
import time
from collections import deque
from collections.abc import Callable
from decimal import Decimal
from typing import Any, TypeVar

from .config import SettradeProfile
from .error_handler import map_exception
from .exceptions import (
    ConfigurationError,
    NetworkError,
    PermissionError,
    SessionExpiredError,
    SettradeError,
)

T = TypeVar("T")
LOGGER = logging.getLogger("settrade_agent_kit.client")


class _RateLimiter:
    """Small per-process sliding window limiter below the SDK default limits."""

    def __init__(self, per_second: int = 4, per_minute: int = 55) -> None:
        self._per_second = per_second
        self._per_minute = per_minute
        self._calls: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            while True:
                now = time.monotonic()
                while self._calls and now - self._calls[0] >= 60:
                    self._calls.popleft()
                second_calls = [stamp for stamp in self._calls if now - stamp < 1]
                waits: list[float] = []
                if len(second_calls) >= self._per_second:
                    waits.append(1 - (now - second_calls[0]))
                if len(self._calls) >= self._per_minute:
                    waits.append(60 - (now - self._calls[0]))
                delay = max(waits, default=0.0)
                if delay <= 0:
                    self._calls.append(now)
                    return
                time.sleep(delay)


class SettradeClient:
    """Own one Settrade Investor, reuse its session and retry one expired call."""

    def __init__(self, profile: SettradeProfile, *, read_only: bool = True) -> None:
        self.profile = profile
        self.read_only = read_only
        self._investor: Any = None
        self._sdk_logger: logging.Logger | None = None
        self._operation_lock = threading.RLock()
        self._rate_limiter = _RateLimiter()

    @property
    def secrets(self) -> tuple[str, ...]:
        """Credential and account identifiers redacted from tool errors."""

        return (
            self.profile.app_id,
            self.profile.app_secret,
            self.profile.pin,
            self.profile.equity_account_no,
            self.profile.derivatives_account_no,
        )

    @property
    def initialized(self) -> bool:
        """Return whether an Investor object has been created in this process."""

        return self._investor is not None

    @property
    def investor(self) -> Any:
        if self._investor is None:
            raise ConfigurationError("Settrade session ยังไม่ได้เริ่มต้น")
        return self._investor

    def initialize(self, *, verify_account_access: bool = True) -> None:
        """Log in once and optionally check configured account read access."""

        if self._investor is not None:
            return
        try:
            config_module = importlib.import_module("settrade_v2.config")
            config_module.config["environment"] = self.profile.sdk_environment
            self._install_decimal_response_parser()
            context_module = importlib.import_module("settrade_v2.context")
            self._install_http_timeouts(context_module)
            investor_module = importlib.import_module("settrade_v2")
            self._disable_sdk_logging()
            broker_id = self.profile.broker_id
            if self.profile.name == "demo" and broker_id == "098":
                broker_id = "SANDBOX"
            self._investor = investor_module.Investor(
                app_id=self.profile.app_id,
                app_secret=self.profile.app_secret,
                app_code=self.profile.app_code,
                broker_id=broker_id,
                is_auto_queue=True,
            )
        except ImportError as exc:
            raise ConfigurationError(
                "ไม่พบ Settrade SDK กรุณาติดตั้ง dependencies ของ settrade-agent-kit"
            ) from exc
        except Exception as exc:
            raise map_exception(exc) from exc

        if verify_account_access:
            self._verify_configured_accounts()

    @staticmethod
    def _install_decimal_response_parser() -> None:
        """Keep JSON fractional values as Decimal inside SDK response dictionaries.

        SDK v2.3.0 exposes DecimalValueDto responses as ordinary dictionaries.
        Its default ``Response.json()`` parser first converts JSON numbers to
        binary floats, which can lose digits before an agent or analytics tool
        sees ``value``. Patch the SDK's shared response helper and the modules
        that imported it so REST values retain their original decimal text.
        """

        util_module = importlib.import_module("settrade_v2.util")
        current = getattr(util_module, "response_to_dict", None)
        if getattr(current, "_settrade_decimal_json", False):
            return

        sdk_error = importlib.import_module("settrade_v2.errors").SettradeError

        def response_to_decimal_dict(response: Any) -> Any:
            try:
                data = json.loads(
                    response.text,
                    parse_float=Decimal,
                    parse_constant=lambda _value: None,
                )
            except (json.JSONDecodeError, TypeError, AttributeError):
                # The SDK returns an empty payload for endpoints whose success
                # response has no JSON body (for example, order cancellation).
                data = {}

            if not response.ok:
                message = data.get("message", response.text) if isinstance(data, dict) else response.text
                code = data.get("code", "N/A") if isinstance(data, dict) else "N/A"
                raise sdk_error(
                    code=code,
                    status_code=response.status_code,
                    message=message,
                )
            return data

        setattr(response_to_decimal_dict, "_settrade_decimal_json", True)
        util_module.response_to_dict = response_to_decimal_dict

        for module_name in (
            "settrade_v2.market",
            "settrade_v2.equity",
            "settrade_v2.derivatives",
        ):
            module = importlib.import_module(module_name)
            if hasattr(module, "response_to_dict"):
                module.response_to_dict = response_to_decimal_dict

    def _disable_sdk_logging(self) -> None:
        """Disable the SDK's file logger, which can persist raw API error text."""

        sdk_logger = logging.getLogger("settradev2")
        for handler in list(sdk_logger.handlers):
            sdk_logger.removeHandler(handler)
            try:
                handler.close()
            except Exception:
                pass
        sdk_logger.disabled = True
        sdk_logger.propagate = False
        sdk_logger.setLevel(logging.CRITICAL)
        self._sdk_logger = sdk_logger

    @staticmethod
    def _install_http_timeouts(context_module: Any) -> None:
        """Give SDK HTTP requests bounded connect and read timeouts.

        The current Settrade SDK does not expose timeout arguments on Investor
        methods. Its Context delegates to a module-level requests function, so
        this narrow adapter applies defaults while preserving explicit values.
        """

        request = getattr(context_module, "request", None)
        if not callable(request) or getattr(request, "_settrade_agent_timeout", False):
            return

        def request_with_timeout(*args: Any, **kwargs: Any) -> Any:
            kwargs.setdefault("timeout", (3.05, 8.0))
            return request(*args, **kwargs)

        setattr(request_with_timeout, "_settrade_agent_timeout", True)
        context_module.request = request_with_timeout

    def _verify_configured_accounts(self) -> None:
        """Check account-read permission when an account number is configured."""

        checks: list[tuple[str, Callable[[], Any]]] = []
        if self.profile.equity_account_no:
            checks.append(("equity", lambda: self.equity().get_account_info()))
        if self.profile.derivatives_account_no:
            checks.append(("derivatives", lambda: self.derivatives().get_account_info()))
        for market, operation in checks:
            try:
                self.execute(operation)
            except SettradeError as exc:
                # Login has already succeeded. Account entitlements vary by broker,
                # so a failed optional check is reported without blocking market reads.
                LOGGER.warning(
                    "Startup account access check failed market=%s code=%s",
                    market,
                    exc.code,
                )

    def market(self) -> Any:
        return self.investor.MarketData()

    def equity(self) -> Any:
        if not self.profile.equity_account_no:
            raise ConfigurationError("กรุณากำหนด equity_account_no ใน profile ที่เลือก")
        return self.investor.Equity(self.profile.equity_account_no)

    def derivatives(self) -> Any:
        if not self.profile.derivatives_account_no:
            raise ConfigurationError(
                "กรุณากำหนด derivatives_account_no ใน profile ที่เลือก"
            )
        return self.investor.Derivatives(self.profile.derivatives_account_no)

    def require_writable(self) -> None:
        """Prevent write operations when the process was started read-only."""

        if self.read_only:
            raise PermissionError("MCP นี้เป็น read-only; ต้องเริ่มด้วย --enable-trading เพื่อส่งคำสั่ง")
        if not self.profile.pin:
            raise ConfigurationError("ต้องกำหนด PIN ใน profile ก่อนส่งคำสั่งซื้อขาย")

    def execute(self, operation: Callable[[], T]) -> T:
        """Run an SDK operation and recover an expired session at most once."""

        with self._operation_lock:
            self._rate_limiter.acquire()
            try:
                return operation()
            except Exception as raw_error:
                mapped = map_exception(raw_error)
                if not isinstance(mapped, SessionExpiredError):
                    raise mapped from raw_error

                try:
                    self._reauthenticate()
                except Exception as login_error:
                    raise map_exception(login_error) from login_error

                self._rate_limiter.acquire()
                try:
                    return operation()
                except Exception as retry_error:
                    raise map_exception(retry_error) from retry_error

    def _reauthenticate(self) -> None:
        """Refresh an expired Investor session once using its in-memory secret."""

        context = getattr(self.investor, "_ctx", None)
        login = getattr(context, "login", None)
        if not callable(login):
            self._investor = None
            self.initialize(verify_account_access=False)
            return
        login()

    def get_orderbook(self, symbol: str, timeout_seconds: float = 4.0) -> dict[str, Any]:
        """Read one live bid/offer update over the official SDK MQTT connection."""

        def receive_once() -> dict[str, Any]:
            realtime = self.investor.RealtimeDataConnection()
            received = threading.Event()
            outcome: dict[str, Any] = {}
            subscriber: Any = None

            def on_message(message: Any) -> None:
                if isinstance(message, dict) and message.get("is_success"):
                    outcome["data"] = message.get("data", {})
                else:
                    outcome["error"] = (
                        message.get("message")
                        or message.get("data")
                        or "Realtime orderbook subscription failed"
                        if isinstance(message, dict)
                        else str(message)
                    )
                received.set()

            try:
                subscriber = realtime.subscribe_bid_offer(symbol, on_message)
                subscriber.start()
                if not received.wait(timeout_seconds):
                    raise NetworkError(
                        "หมดเวลารอข้อมูล bids/offers จาก Settrade",
                        detail="realtime subscription timed out",
                    )
                if "error" in outcome:
                    raise RuntimeError(str(outcome["error"]))
                data = outcome.get("data")
                if not isinstance(data, dict):
                    raise RuntimeError("Settrade returned an invalid orderbook payload")
                return data
            finally:
                if subscriber is not None:
                    try:
                        subscriber.stop()
                    except Exception:
                        pass

        return self.execute(receive_once)

    def get_market_status(
        self,
        market_type: str,
        exchange: str,
        timeout_seconds: float = 4.0,
    ) -> dict[str, Any]:
        """Read current exchange info from the official SDK MQTT feed."""

        def receive_once() -> dict[str, Any]:
            realtime = self.investor.RealtimeDataConnection()
            received = threading.Event()
            outcome: dict[str, Any] = {}
            subscriber: Any = None

            def on_message(message: Any) -> None:
                if isinstance(message, dict) and message.get("is_success"):
                    outcome["data"] = message.get("data", {})
                else:
                    detail = (
                        message.get("message") or message.get("data") or ""
                        if isinstance(message, dict)
                        else str(message)
                    )
                    outcome["error"] = detail or "exchange info subscription failed"
                received.set()

            try:
                if market_type == "equity":
                    subscriber = realtime.subscribe_equity_exchange_info(exchange, on_message)
                elif market_type == "derivatives":
                    subscriber = realtime.subscribe_derivatives_exchange_info(exchange, on_message)
                else:
                    raise ConfigurationError("market_type ต้องเป็น equity หรือ derivatives")

                subscriber.start()
                if not received.wait(timeout_seconds):
                    raise NetworkError(
                        "หมดเวลารอ exchange info จาก Settrade",
                        detail="exchange info subscription timed out",
                    )
                if "error" in outcome:
                    raise RuntimeError(str(outcome["error"]))
                data = outcome.get("data")
                if not isinstance(data, dict):
                    raise RuntimeError("Settrade returned an invalid exchange info payload")
                return data
            finally:
                if subscriber is not None:
                    try:
                        subscriber.stop()
                    except Exception:
                        pass

        return self.execute(receive_once)
