"""Settrade Agent Kit configuration and MCP command-line interface."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from settrade_core.config import ProfileName, initialize_config, load_profile
from settrade_core.exceptions import SettradeError


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI parser."""

    parser = argparse.ArgumentParser(prog="settrade")
    commands = parser.add_subparsers(dest="command", required=True)

    config = commands.add_parser("config", help="จัดการ local config")
    config_commands = config.add_subparsers(dest="config_command", required=True)
    init_parser = config_commands.add_parser(
        "init",
        help="สร้าง ~/.settrade/config.toml จาก template",
    )
    init_parser.add_argument(
        "--force",
        action="store_true",
        help="เขียนทับไฟล์ config ที่มีอยู่",
    )
    config_commands.add_parser("path", help="แสดง path ของไฟล์ config")
    validate_parser = config_commands.add_parser(
        "validate",
        help="ตรวจรูปแบบและ required fields ของ profile โดยไม่แสดง secrets",
    )
    validate_parser.add_argument("--profile", choices=("demo", "live"), required=True)

    mcp_parser = commands.add_parser("mcp", help="เริ่ม MCP Server ผ่าน stdio")
    mcp_parser.add_argument("--profile", choices=("demo", "live"), default="demo")
    mcp_parser.add_argument(
        "--modules",
        default="all",
        help="market,analytics,equity,derivatives,account,system หรือ all",
    )
    trading = mcp_parser.add_mutually_exclusive_group()
    trading.add_argument("--read-only", action="store_true")
    trading.add_argument("--enable-trading", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the Settrade CLI."""

    from settrade_core.config import config_path

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "config" and args.config_command == "init":
            path = initialize_config(force=args.force)
            print(f"สร้าง template แล้ว: {path}")
            print("เปิดไฟล์และกรอก credentials ของ profile demo/live ก่อนเริ่ม MCP")
            return 0
        if args.command == "config" and args.config_command == "path":
            print(config_path())
            return 0
        if args.command == "config" and args.config_command == "validate":
            profile = load_profile(args.profile)
            fields = ["app_id", "app_secret", "app_code", "broker_id"]
            print(
                f"profile {profile.name} ถูกต้อง; ตรวจแล้ว: {', '.join(fields)} "
                "(ไม่แสดงค่า)"
            )
            return 0
        if args.command == "mcp":
            from settrade_mcp.main import main as mcp_main

            return mcp_main(
                [
                    "--profile",
                    args.profile,
                    "--modules",
                    args.modules,
                    *(["--read-only"] if args.read_only else []),
                    *(["--enable-trading"] if args.enable_trading else []),
                ]
            )
        parser.error("คำสั่ง CLI ไม่ถูกต้อง")
    except SettradeError as exc:
        print(f"[{exc.code}] {exc.message}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
