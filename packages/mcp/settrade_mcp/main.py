"""Command-line entry point for the Settrade MCP stdio server."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence

from settrade_core.client import SettradeClient
from settrade_core.config import load_profile
from settrade_core.error_handler import map_exception

from .server import AVAILABLE_MODULES, create_server

LOGGER = logging.getLogger("settrade_agent_kit.mcp")


def _parse_modules(value: str) -> tuple[str, ...]:
    if value.strip().lower() == "all":
        return AVAILABLE_MODULES
    modules = tuple(part.strip().lower() for part in value.split(",") if part.strip())
    unknown = sorted(set(modules) - set(AVAILABLE_MODULES))
    if not modules or unknown:
        choices = ", ".join(AVAILABLE_MODULES)
        raise argparse.ArgumentTypeError(
            f"เลือก modules จาก {choices} หรือ all"
        )
    return tuple(dict.fromkeys(modules))


def build_parser() -> argparse.ArgumentParser:
    """Build the MCP command-line argument parser."""

    parser = argparse.ArgumentParser(
        prog="settrade-mcp",
        description="Local Settrade Open API MCP server. Uses stdio transport.",
    )
    parser.add_argument(
        "--profile",
        choices=("demo", "live"),
        default="demo",
        help="เลือก profile local; ค่าเริ่มต้นคือ demo",
    )
    parser.add_argument(
        "--modules",
        type=_parse_modules,
        default=AVAILABLE_MODULES,
        metavar="MODULES",
        help="กลุ่ม tools: market,analytics,equity,derivatives,account,system หรือ all",
    )
    trading = parser.add_mutually_exclusive_group()
    trading.add_argument(
        "--read-only",
        action="store_true",
        help="ไม่ลงทะเบียน tools ที่ส่งหรือยกเลิกคำสั่ง (ค่าเริ่มต้น)",
    )
    trading.add_argument(
        "--enable-trading",
        action="store_true",
        help="เปิด tools ส่ง/ยกเลิกคำสั่งอย่างชัดเจน รวมถึง profile live",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Start the Settrade MCP server over standard input and output."""

    logging.basicConfig(
        level=logging.WARNING,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    args = build_parser().parse_args(argv)
    read_only = not args.enable_trading
    try:
        profile = load_profile(args.profile)
        client = SettradeClient(profile, read_only=read_only)
        client.initialize(verify_account_access=True)
        server = create_server(
            client,
            modules=args.modules,
            read_only=read_only,
        )
        server.run(transport="stdio")
        return 0
    except Exception as exc:
        mapped = map_exception(exc)
        LOGGER.error("Settrade MCP startup failed code=%s", mapped.code)
        print(
            f"Settrade MCP startup failed [{mapped.code}]: {mapped.message}",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
