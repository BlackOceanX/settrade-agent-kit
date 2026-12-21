---
name: settrade-equity
description: Read an equity portfolio and orders or submit and cancel equity orders through Settrade MCP.
---

# Settrade equity

Read orders with get_equity_orders, holdings with get_equity_portfolio, and matched executions with get_equity_trades. The app secret and PIN stay in the local config and are never MCP tool arguments.

## Order workflow

- Before a write, confirm the user explicitly asked for that exact action. Check the active profile, symbol, Buy or Sell side, volume, price, order type and validity.
- Order tools are absent by default. The MCP host must start with `--enable-trading` to expose them. For GTD orders, require `valid_till_date` in `YYYY-MM-DD` format.
- A Limit order requires a positive price. Check the broker response after a submission and use get_order_status or get_equity_orders to verify its state.
- place_equity_order and cancel_equity_order send changes to the selected broker account. The live profile can create real orders and real financial loss.
- If the result is ambiguous after a connection failure, read the order list before submitting another order. Do not repeat a write just because the model did not receive a response.

## Common errors

- SESSION_EXPIRED: the server attempts one re-login and one retry. If it remains, restart the MCP server and check credentials. Verify order status before repeating a write.
- INSUFFICIENT_BALANCE: do not retry unchanged. Ask the user to check cash, credit and account restrictions.
- INVALID_ORDER: check symbol, side, positive volume, price, order type and order validity.
- ORDER_REJECTED: show the sanitized detail and ask the user to review broker or exchange restrictions.
- PERMISSION_DENIED: check that the key and account have the required broker permissions.
- RATE_LIMITED or NETWORK_ERROR: wait and inspect current orders; do not repeat a write automatically.
- Write errors have `retryable: false`; `NETWORK_ERROR` or `UNKNOWN_ERROR` may also have `outcome_unknown: true`. Reconcile orders and executions with the broker before any further write.

Never ask the user to paste a PIN or app secret into the conversation. Do not describe an order as successful unless the broker response confirms it.
