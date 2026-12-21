# AI Use Policy

This policy applies to AI agents and automation that use Settrade Agent Kit tools. The account owner remains responsible for all investment decisions and broker actions.

## Trading authorization

- Setup, exploration, and analysis are read-only by default for both profiles. `--enable-trading` registers write tools; do not use it for live unless the account owner explicitly asks for a specific broker action.
- Before calling a write tool, confirm the selected profile and the complete order details from the user's instruction: market, symbol, side or position, order type, price, volume, and validity. For cancellation, confirm the exact order identifier and symbol.
- Never infer missing order details, create a strategy, or submit a trade because an AI model believes it is beneficial. Ask the user when an instruction is incomplete or ambiguous.
- Do not run unattended trading loops or repeatedly submit orders. A tool warning is not a substitute for explicit user authorization.
- Do not retry a write after a timeout, network error, or uncertain response. Check the order status first to determine whether the broker accepted it. The core client may retry once only after a confirmed expired session.
- A write-tool error with `retryable: false` or `outcome_unknown: true` is not authorization to submit again. Reconcile broker orders and executions first, then request a fresh user decision if another write is needed.
- Treat balances, positions, portfolio data, and order history as private financial information. Return them only to the account owner and do not post them publicly or send them to unrelated services.

## Credentials and logs

- Never ask the user to paste an App ID, App Secret, PIN, access token, or other broker credential into a prompt or tool argument.
- Credentials belong in the local Settrade config file and must not be included in tool output, logs, screenshots, issues, pull requests, release notes, or examples.
- The MCP server does not expose credentials through tool schemas or results, but this does not sandbox the host application. A host or agent with shell/filesystem access to the same OS account or runtime may be able to read `~/.settrade/config.toml`; use restrictive OS permissions and host access controls, and do not give an agent broad shell access when trading credentials are present.
- Do not inspect or transmit the local config file. Do not attempt to bypass the configured profile, read-only flag, broker permissions, or Settrade controls.

## Data and errors

- Market data, order status, and account snapshots can be delayed, incomplete, or unavailable. State uncertainty and use the broker's official interface to verify important information.
- A `get_account_snapshot` result can be partial and is read sequentially, not atomically. Do not treat absent balances, positions, executions, or fees as zero, and do not describe the result as reconciled P&L.
- Preserve structured error codes. For rate limits, wait before reading again. For authentication or configuration errors, ask the account owner to correct the local configuration. Never repeat a failed write blindly.
- MCP output is operational data, not investment advice, a guarantee of execution, or a promise of profit. Do not present technical indicators or portfolio summaries as certain predictions.

## Human oversight

The account owner must review every live order and remains responsible for the trading account, risk limits, regulatory obligations, and broker terms. If the user withdraws authorization or asks to stop, stop issuing broker write calls immediately.

## License

The software is distributed under the MIT License in [`LICENSE`](LICENSE). This policy describes expected AI use; it does not replace the license, broker terms, or applicable law.
