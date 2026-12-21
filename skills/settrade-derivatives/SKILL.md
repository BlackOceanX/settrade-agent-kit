---
name: settrade-derivatives
description: Read derivatives positions or submit and cancel Settrade derivatives orders through MCP.
---

# Settrade derivatives

Use get_derivatives_positions, get_derivatives_orders and get_derivatives_trades to inspect the configured account. Order placement uses the locally stored PIN and submits directly to the broker.

## Order workflow

- Before a write, confirm the user explicitly asked for that exact action. Verify profile, contract symbol, Long or Short side, Open, Close or Auto position, price, volume, validity and margin impact.
- Order tools are absent by default. The MCP host must start with `--enable-trading` to expose them. For GTD orders, require `valid_till_date` in `YYYY-MM-DD` format.
- Limit orders require a positive price. Check the broker response and then inspect the order or positions before describing the final state.
- place_derivatives_order and cancel_derivatives_order can affect real money in the live profile. The tool warning is advisory; verify the user's requested action before calling it.
- If a write has an ambiguous response, inspect the account's orders before attempting another write.

## Common errors

- SESSION_EXPIRED: the server retries once after re-login. If it persists, restart the MCP server and verify credentials. Check order state before repeating.
- INSUFFICIENT_BALANCE: derivatives require available margin. Do not retry unchanged.
- INVALID_ORDER: verify contract symbol, Long/Short side, position, price, volume and validity.
- ORDER_REJECTED: share the sanitized broker detail and ask the user to review contract or risk limits.
- PERMISSION_DENIED: ask the user to confirm derivatives trading access with the broker.
- RATE_LIMITED or NETWORK_ERROR: wait, inspect current state and only retry a read automatically.
- Write errors have `retryable: false`; `NETWORK_ERROR` or `UNKNOWN_ERROR` may also have `outcome_unknown: true`. Reconcile orders and executions with the broker before any further write.

Never request or reveal the configured PIN or app secret.
