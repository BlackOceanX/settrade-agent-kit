---
name: settrade-account
description: Read Settrade account information, cash balance and order status from the locally configured profile.
---

# Settrade account

Use get_account_info, get_cash_balance and get_order_status for reads. Select equity or derivatives explicitly when the user is referring to a particular account.

## Reading results

- Broker fields vary by account and broker. get_cash_balance returns a recognized cash field when present and includes the broker response so that missing or differently named fields remain visible.
- Do not infer buying power from portfolio value or treat a missing balance field as zero.
- Account data can be sensitive. Share only the fields needed to answer the user's question.

## Common errors

- CONFIG_ERROR: run settrade config validate for the selected profile and add the account number required by the tool.
- AUTH_FAILED: check app credentials locally. Never ask the user to send secrets in chat.
- SESSION_EXPIRED: the server tries one re-login. If it fails, restart the process.
- PERMISSION_DENIED: the account or key may not have account-read access; contact the broker.
- NETWORK_ERROR or RATE_LIMITED: wait briefly and retry a read once.
- UNKNOWN_ERROR: return the standardized code and sanitized detail without exposing credentials.
