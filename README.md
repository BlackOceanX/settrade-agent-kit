# Settrade Agent Kit

**English** | [ไทย](README.th.md)

[![CI](https://github.com/BlackOceanX/settrade-agent-kit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/BlackOceanX/settrade-agent-kit/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/BlackOceanX/settrade-agent-kit?include_prereleases)](https://github.com/BlackOceanX/settrade-agent-kit/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A local-first MCP server, CLI, and Agent Skills for the Settrade Open API. It uses Python 3.11+ and the official `settrade-v2` SDK.

Read the [AI Use Policy](AI_USE_POLICY.md) before enabling tools that submit orders. This project is distributed under the [MIT License](LICENSE).

The server is designed to run as a local process over stdio. It supports two profiles: `demo` and `live`. App ID, App Secret, and PIN are read from a local config file and remain inside the MCP process. MCP clients do not send an Authorization header, and credentials are not tool arguments.

## Features

- MCP stdio server with `market`, `analytics`, `equity`, `derivatives`, `account`, and `system` modules
- Separate demo and live profiles in `~/.settrade/config.toml`
- Reuse of the Settrade Investor session, with one automatic re-login and retry after session expiry
- Structured errors for SDK, HTTP, and network failures
- Read-only by default for both profiles; `--enable-trading` explicitly registers order-write tools
- Per-process rate limiting and the SDK auto queue
- SDK file logging disabled to avoid persisting raw broker errors
- CLI commands to initialize and validate local config
- Agent Skills for the tool groups
- Realtime exchange status through the official Exchange Info MQTT feed
- Decimal-aware JSON parsing and candle analytics that return decimal strings

## Requirements

- Python 3.11 or newer
- Settrade Open API credentials issued by your broker
- Settrade SDK v2 entitlements for the market, equity, or derivatives data you use

See the [Settrade Open API](https://developer.settrade.com/open-api) and the [`settrade-v2` package on PyPI](https://pypi.org/project/settrade-v2/).

## Installation

Example for Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
settrade config init
```

Edit `~/.settrade/config.toml` and fill in the profile you intend to use. Validate a profile without displaying its secrets:

```powershell
settrade config validate --profile demo
settrade config validate --profile live
```

`settrade config init` does not overwrite an existing file. Use this command only when you want to replace it with a fresh template:

```powershell
settrade config init --force
```

The config file can access your brokerage account. Keep it on a trusted machine and never commit it or send it to an AI assistant.

## Example config

`settrade config init` creates a template with two profiles:

```toml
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
```

For demo, use Sandbox credentials and set `broker_id` to `SANDBOX` or `098`. For live, use the three-digit broker ID issued by your broker. Add account numbers only for enabled markets. The PIN stays local so the MCP process can use it for order submission without returning it to the client.

## Quick start: Grok Bot and Grok Build over stdio

Install the package and place the config in the same runtime that starts the stdio process. This TOML example works with Grok Build Terminal UI (`~/.grok/config.toml`) and MCP hosts that use the same config schema:

```toml
[mcp_servers.settrade]
command = "C:/path/to/settrade-agent-kit/.venv/Scripts/settrade-mcp.exe"
args = ["--profile", "demo", "--modules", "all", "--read-only"]
startup_timeout_sec = 30
```

If `settrade-mcp` is on `PATH`, use it as the command. This example enables demo reads and omits order-write tools:

```toml
[mcp_servers.settrade]
command = "settrade-mcp"
args = ["--profile", "demo", "--modules", "market,analytics,account,system", "--read-only"]
```

Grok Build starts the process when the MCP connection is opened and communicates over stdin/stdout. There is no URL or client Authorization header for stdio. Restart or reconnect MCP after changing the code or config.

Grok Bot can run a local stdio process on its Bot cloud computer. Install the package and place `~/.settrade/config.toml` in that runtime; your laptop config is not copied there automatically. Use a command such as `settrade-mcp --profile demo --modules all --read-only`. Do not put credentials in MCP config, command-line arguments, or chat messages. See the [Grok Bot MCP documentation](https://docs.grok.com/grok-bot/mcp).

When connected, the selected modules determine which tools appear. Order-write tools are absent by default, including with `--profile live`. `--read-only` explicitly selects this default. Only `--enable-trading` registers `place_equity_order`, `cancel_equity_order`, `place_derivatives_order`, and `cancel_derivatives_order`. The two flags cannot be combined.

## MCP client compatibility

The server uses standard MCP stdio and can be configured with hosts that support local stdio servers. Current examples cover Grok Bot, Grok Build, Claude Code, Claude Desktop, Codex, Cursor, VS Code with Copilot, Hermes Agent, OpenClaw, Gemini CLI, Zed, Cline, and Continue. Host configuration and local runtime support vary; see [Client Compatibility](docs/CLIENT_COMPATIBILITY.md) for setup examples.

stdio starts the process on the machine or runtime where the host runs. Install the package and place `~/.settrade/config.toml` in that same runtime. Grok Build and Grok Bot use separate runtimes. ChatGPT Web does not automatically read a local `~/.codex/config.toml` file.

## Start the MCP server

Start a read-only server with market, analytics, account, and local connector status tools:

```powershell
settrade-mcp --profile demo --modules market,analytics,account,system --read-only
```

Enable all modules for demo reads (the default):

```powershell
settrade-mcp --profile demo --modules all
```

Read a live account without order tools:

```powershell
settrade-mcp --profile live --modules all
```

Enable order tools only when the account owner has authorized trading:

```powershell
settrade-mcp --profile demo --modules all --enable-trading
settrade-mcp --profile live --modules all --enable-trading
```

You can also start MCP through the main CLI:

```powershell
settrade mcp --profile demo --modules all --read-only
```

The default profile is `demo`. `--modules` accepts `all` or a comma-separated list of `market`, `analytics`, `equity`, `derivatives`, `account`, and `system`. Application logs go to stderr so they do not mix with MCP protocol messages on stdout.

## MCP tools

| Module | Tools |
|---|---|
| Market | `get_quote`, `get_candles`, `get_orderbook`, `get_bids_offers`, `get_symbol_info`, `market_status` |
| Analytics | `multi_quote`, `get_technical_indicators`, `get_multi_symbol_indicators`, `get_support_resistance`, `get_volume_analysis` |
| Equity | `get_equity_orders`, `get_equity_portfolio`, `get_equity_trades`, `place_equity_order`, `cancel_equity_order` |
| Derivatives | `get_derivatives_positions`, `get_derivatives_orders`, `get_derivatives_trades`, `place_derivatives_order`, `cancel_derivatives_order` |
| Account | `get_account_info`, `get_account_snapshot`, `get_cash_balance`, `get_order_status` |
| System | `connector_status` |

`get_orderbook`, `get_bids_offers`, and `market_status` use SDK realtime MQTT and wait up to four seconds for the first snapshot by default. `market_status` returns the exchange data received and the UTC observation time; it does not calculate holidays or predict whether the market will open. Use `market_type="equity", exchange="SET"` for equities or `market_type="derivatives", exchange="TXI"` for the TFEX index market. `get_symbol_info` uses the quote snapshot because SDK v2 has no separate symbol-master method. `get_cash_balance` returns recognized balance fields when present and includes the broker response so differing field names remain visible.

`get_account_snapshot` reads account info, positions, orders, and matched executions from the selected account. It labels each endpoint as successful or failed and marks partial results. Calls are sequential rather than atomic, so this tool returns raw broker data and is not a reconciled ledger or P&L statement. Equity and derivatives trade tools expose matched executions as the broker returns them, including `matchAmount`, `matchFeeInclVat`, and `entryDate` when present. Do not treat an empty trade list as proof of no activity outside the history returned by Settrade.

Technical tools calculate SMA(20), EMA(20), RSI(14), MACD(12,26,9), Bollinger Bands(20,2), recent high/low extrema, and volume summaries from Settrade candles using Decimal arithmetic. Results include the interval and the latest candle time in UTC when the SDK provides a Unix timestamp. Analytics values are decimal strings; indicators are `null` when the requested history is too short. High/low extrema are observed period values, not guaranteed support or resistance levels. These tools do not generate buy or sell signals.

SDK 2.3.0 changed some numeric response fields to `DecimalValueDto`, which includes `value` and `decimalPlaces`. The connector patches the SDK response parser to read JSON fractional numbers as Python `Decimal` before the values are returned by the SDK. The serializer returns these values as decimal strings and preserves `decimalPlaces`. If an API path has already converted a value to a Python float upstream, the connector can avoid additional float arithmetic but cannot recover digits already lost.

Calendar data such as `is_trading_day`, `next_trading_day`, `market_holidays`, `trading_sessions`, and corporate actions such as XD/XR/XW/XM are not integrated yet. The Stock Calendar page confirms the event types and filters, but no permitted machine-readable API has been confirmed; this project does not scrape the page or infer holidays from weekdays. `connector_status` reports local process state only. There is no `api_status` tool because the SDK does not expose a supported health endpoint. Portfolio performance, volatility, and stress testing are deferred until account endpoints and cash flow, costs, fees, and realized P/L definitions are verified.

Order-write tools include warnings in their descriptions and results. MCP warnings are hints for the client; review the profile, symbol, side, price, volume, and account state before every order. An order sent to a live broker account can have real financial consequences.

For either order placement tool, `validity_type="GTD"` requires `valid_till_date="YYYY-MM-DD"`. The date is passed to the SDK's equity `valid_till_date` or derivatives `validity_date_condition` field. Other validity types must omit the date. The broker still decides whether the selected date and order are permitted; this has not been verified by placing a live order.

## Error handling

Every tool handler catches Settrade SDK, HTTP, and network exceptions and returns a structured result:

```json
{
  "success": false,
  "error": {
    "code": "NETWORK_ERROR",
    "message": "ไม่ทราบว่าคำสั่งซื้อขายหรือยกเลิกสำเร็จหรือไม่ ตรวจสอบสถานะคำสั่งกับโบรกเกอร์ก่อนดำเนินการต่อ ห้ามส่งซ้ำอัตโนมัติ",
    "detail": "sanitized broker or SDK message",
    "retryable": false,
    "outcome_unknown": true
  }
}
```

| Code | Retryable | What to do |
|---|---:|---|
| `AUTH_FAILED` | No | Check App ID, App Secret, App Code, and credential entitlements in the local config. |
| `SESSION_EXPIRED` | Reads only | The server re-logs in and retries once. If it still fails, restart MCP and check order status before resubmitting an order. |
| `RATE_LIMITED` | Reads only | Wait for quota to recover and reduce repeated calls. |
| `INSUFFICIENT_BALANCE` | No | Check cash, credit, or margin with your broker and adjust the order if appropriate. |
| `INVALID_ORDER` | No | Check symbol, side, volume, price, order type, and validity. |
| `ORDER_REJECTED` | No | Review sanitized detail and the broker or market risk rules. |
| `PERMISSION_DENIED` | No | Ask the broker to check key, account, and trading entitlements. |
| `NETWORK_ERROR` | Reads only | Check connectivity. For writes, the outcome may be unknown: inspect broker orders and executions before taking any further action. |
| `CONFIG_ERROR` | No | Run `settrade config validate` and correct the selected local profile. |
| `UNKNOWN_ERROR` | No | Record the stable code and sanitized detail. Never attach credentials. |

Error details are length-limited and scrub credential terms, configured account numbers, and common terms such as PIN, secret, token, and authorization. Raw errors are not logged; logs include only the error code. Rate-limit errors are logged as warnings, while authentication and configuration failures are logged as errors.

Every write-tool error has `retryable: false`, even when a read error with the same code is retryable. `NETWORK_ERROR` and `UNKNOWN_ERROR` on writes also include `outcome_unknown: true`. An AI must not interpret either result as proof that the broker rejected the first order.

If an account endpoint returns `Account not found`, the connector maps it to `CONFIG_ERROR`; verify the configured account number and broker entitlement locally. Other HTTP 404 responses are not automatically labelled as invalid orders unless their message identifies an order or order field problem.

## Session and rate limits

The MCP process creates one Investor object and reuses its SDK session. The SDK refreshes tokens before expiry. When the API reports an expired session or token, the connector attempts one login and retries the operation once. It does not retry an order after a network failure, to avoid accidentally submitting the same order twice.

The per-process limiter allows up to 4 calls per second and 55 calls per minute, and the SDK auto queue remains enabled. Actual quotas can vary by broker and credentials. Settrade rate-limit responses are returned as `RATE_LIMITED`.

SDK HTTP requests use a 3.05-second connect timeout and an 8-second read timeout.

At startup, the connector logs in and, when account numbers are configured, checks account-read access with account-info calls where possible. A successful read-access check does not confirm permission to place orders. Trading permissions are determined by the broker and the response to each order.

Sandbox account endpoints may be incomplete or broker-specific. Validate account reads against the broker and do not infer missing cash, positions, executions, fees, or P&L as zero.

## Security and algo trading

- The server starts read-only for demo and live; use `--enable-trading` only when order tools are needed.
- A live profile with `--enable-trading` can submit real orders. Review the account and all order arguments before each write.
- PIN, App Secret, and App ID are not in tool schemas or results, and SDK file logging is disabled.
- MCP does not sandbox its host. An agent with shell or filesystem access in the same OS account or runtime may be able to read `~/.settrade/config.toml`; use file permissions and host access controls.
- Never add secrets to Git, shell commands, prompts, screenshots, public issues, or external logs.
- Settrade pre-trade controls and broker permissions still apply, but they do not replace your own order review and risk limits.
- This project is not investment advice. Verify orders and account state in your broker's application.
- If an order write has an unclear result, check order status before deciding whether to submit it again.

See the [AI Use Policy](AI_USE_POLICY.md) for agent-specific guidance.

## GitHub Actions and releases

- `CI` runs on pushes to `main`, pull requests to `main`, and `workflow_dispatch`. It builds the package, installs the wheel, checks dependencies, runs unit tests, and compiles source on Python 3.11–3.13.
- `Release` runs when a tag beginning with `v` is pushed. It builds a wheel and source distribution, then creates a GitHub pre-release with those files attached.
- The version in `pyproject.toml` must match the tag; for example, version `0.1.1` uses tag `v0.1.1`.
- Releases are marked as pre-releases because CI does not connect to or submit orders to a Settrade account.

## Security and quality

- GitHub Actions builds the package, checks dependency consistency, runs unit tests, and compiles source without credentials.
- Dependency Review checks changed dependencies in pull requests and fails on high-severity or higher findings.
- The dependency graph, Dependabot alerts, and Dependabot security updates are enabled. Dependabot checks Python packages and GitHub Actions weekly and opens patch PRs for vulnerable dependencies.
- CodeQL uses GitHub's default setup to scan Python in this public repository.
- GitHub secret scanning and private vulnerability reporting are enabled for the public repository.
- GitHub AI Scan and Agentic Autofix are not enabled by default because they use GitHub AI credits.
- Repository-level push protection is not enabled because GitHub identifies it as a paid GitHub Secret Protection feature.

Review repository settings at [GitHub Security and analysis](https://github.com/BlackOceanX/settrade-agent-kit/settings/security_analysis). Paid GitHub Advanced Security or Secret Protection features are not enabled.

## Project structure

```text
packages/
  core/settrade_core/       Config, Investor wrapper, exceptions, error mapping
  mcp/settrade_mcp/         stdio server, safety checks, analytics, and MCP tools
  cli/settrade_cli/         settrade config and mcp commands
skills/                     Agent Skills by tool group
examples/                   Example local config
docs/                       Client compatibility notes
tests/                      Decimal handling and analytics unit tests
```

## References

- [Settrade Open API](https://developer.settrade.com/open-api)
- [Settrade SDK v2 package](https://pypi.org/project/settrade-v2/)
- [Settrade Open API release notes](https://open-api.settrade.com/open-api/release-note)
- [Settrade Exchange Info API reference](https://open-api.settrade.com/open-api/api-reference/reference/sdkv2/python/market-mqtt-realtime-data/8_subscribeDerivativesExchangeInfo)
- [SETTRADE Stock Calendar](https://www.settrade.com/th/equities/stock-calendar)
- [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Grok Bot MCP support](https://docs.grok.com/grok-bot/mcp)
- [Supported MCP clients and setup examples](docs/CLIENT_COMPATIBILITY.md)
