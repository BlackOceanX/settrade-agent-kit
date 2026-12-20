---
name: settrade-account
description: Read Settrade account snapshots, account info, cash balance, orders and execution history from the locally configured profile.
---

# Settrade account

Use get_account_snapshot for a sequential read of account info, positions, orders and executions. Focused reads are available through get_account_info, get_cash_balance, get_order_status, get_equity_orders, get_equity_portfolio, get_equity_trades, get_derivatives_positions, get_derivatives_orders and get_derivatives_trades. Select equity or derivatives explicitly when the user is referring to a particular account.

## Reading results

- Broker fields vary by account and broker. get_cash_balance returns a recognized cash field when present and includes the broker response so that missing or differently named fields remain visible.
- Do not infer buying power from portfolio value or treat a missing balance field as zero.
- get_account_snapshot reports each endpoint independently and labels partial responses. Its reads are sequential, not atomic, and do not constitute a reconciled ledger or P&L statement.
- Treat executions as broker-reported matched trades. Fees, match amounts, and dates are available only when the broker response includes them; an empty result is not proof of no historical activity outside the endpoint's returned scope.
- Account data can be sensitive. Share only the fields needed to answer the user's question.

## Common errors

- CONFIG_ERROR: run settrade config validate for the selected profile and add the account number required by the tool.
- A `CONFIG_ERROR` detail of account not found means the configured account number or broker entitlement needs to be checked locally with the broker.
- AUTH_FAILED: check app credentials locally. Never ask the user to send secrets in chat.
- SESSION_EXPIRED: the server tries one re-login. If it fails, restart the process.
- PERMISSION_DENIED: the account or key may not have account-read access; contact the broker.
- NETWORK_ERROR or RATE_LIMITED: wait briefly and retry a read once.
- UNKNOWN_ERROR: return the standardized code and sanitized detail without exposing credentials.
