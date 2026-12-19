"""Load local Settrade profiles without exposing credentials to MCP clients."""

from __future__ import annotations

import os
import stat
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .exceptions import ConfigurationError

ProfileName = Literal["demo", "live"]


@dataclass(frozen=True, slots=True)
class SettradeProfile:
    """One local Settrade account profile.

    Secrets remain in this object inside the MCP process and are never included
    in tool schemas or results.
    """

    name: ProfileName
    app_id: str
    app_secret: str
    app_code: str
    broker_id: str
    equity_account_no: str = ""
    derivatives_account_no: str = ""
    pin: str = ""

    @property
    def sdk_environment(self) -> str:
        """Return the Settrade SDK environment name for this profile."""

        return "uat" if self.name == "demo" else "prod"


CONFIG_TEMPLATE = """# Settrade Agent Kit local configuration.
# Keep this file private. Never paste it into a prompt, issue or chat.

[profiles.demo]
app_id = "YOUR_DEMO_APP_ID"
app_secret = "YOUR_DEMO_APP_SECRET"
app_code = "SANDBOX"
broker_id = "SANDBOX"
equity_account_no = ""
derivatives_account_no = ""
pin = ""

[profiles.live]
app_id = "YOUR_LIVE_APP_ID"
app_secret = "YOUR_LIVE_APP_SECRET"
app_code = "YOUR_BROKER_APP_CODE"
broker_id = "000"
equity_account_no = ""
derivatives_account_no = ""
pin = ""
"""


def config_path() -> Path:
    """Return the standard per-user config path."""

    return Path.home() / ".settrade" / "config.toml"


def initialize_config(*, force: bool = False) -> Path:
    """Write a starter TOML file and apply owner-only permissions where possible."""

    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path.parent, stat.S_IRWXU)
    except OSError:
        # Windows ACLs, rather than POSIX mode bits, govern access there.
        pass

    if path.exists() and not force:
        raise ConfigurationError(
            f"ไฟล์ {path} มีอยู่แล้ว ใช้ --force หากต้องการเขียนทับ"
        )

    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as config_file:
        config_file.write(CONFIG_TEMPLATE)
    try:
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    return path


def load_profile(name: ProfileName | str, path: Path | None = None) -> SettradeProfile:
    """Load and validate one of the two supported profiles."""

    if name not in ("demo", "live"):
        raise ConfigurationError("profile ต้องเป็น demo หรือ live เท่านั้น")

    config_file = path or config_path()
    if not config_file.is_file():
        raise ConfigurationError(
            f"ไม่พบไฟล์ config ที่ {config_file} ให้รัน settrade config init ก่อน"
        )

    try:
        document = tomllib.loads(config_file.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigurationError(
            "อ่าน config.toml ไม่ได้หรือรูปแบบ TOML ไม่ถูกต้อง",
            detail=type(exc).__name__,
        ) from exc

    profiles = document.get("profiles")
    profile_data = profiles.get(name) if isinstance(profiles, dict) else None
    if not isinstance(profile_data, dict):
        raise ConfigurationError(f"ไม่พบ [profiles.{name}] ใน config.toml")

    def required(key: str) -> str:
        value = profile_data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ConfigurationError(f"ต้องกำหนด profiles.{name}.{key} ใน config.toml")
        return value.strip()

    app_id = required("app_id")
    app_secret = required("app_secret")
    app_code = required("app_code")
    broker_id = required("broker_id")
    if app_id.startswith("YOUR_") or app_secret.startswith("YOUR_"):
        raise ConfigurationError(f"กรุณาใส่ credentials ของ profile {name} ให้ครบ")
    if name == "demo" and broker_id.upper() not in ("SANDBOX", "098"):
        raise ConfigurationError("profile demo ต้องใช้ broker_id เป็น SANDBOX หรือ 098")
    if name == "live" and (not broker_id.isdigit() or len(broker_id) != 3):
        raise ConfigurationError("profile live ต้องใช้ broker_id ตัวเลข 3 หลัก")

    def optional(key: str) -> str:
        value = profile_data.get(key, "")
        if not isinstance(value, str):
            raise ConfigurationError(f"profiles.{name}.{key} ต้องเป็นข้อความ")
        return value.strip()

    return SettradeProfile(
        name=name,  # type: ignore[arg-type]
        app_id=app_id,
        app_secret=app_secret,
        app_code=app_code,
        broker_id=broker_id,
        equity_account_no=optional("equity_account_no"),
        derivatives_account_no=optional("derivatives_account_no"),
        pin=optional("pin"),
    )
