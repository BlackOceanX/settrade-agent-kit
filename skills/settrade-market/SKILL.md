---
name: settrade-market
description: Read Settrade quotes, historical candles, symbol snapshots and realtime bids/offers through the local MCP server.
---

# Settrade market data

Use the market tools for factual broker data. Available tools are get_quote, get_candles, get_orderbook, get_bids_offers and get_symbol_info.

## How to use

- Use the exact exchange symbol supplied by the user. Normalize to uppercase only when the meaning is unchanged.
- Call get_quote for a current quote and get_candles for a dated price series. State the interval and returned timestamps when summarizing.
- get_orderbook and get_bids_offers open a short lived SDK MQTT subscription and return the first available top of book snapshot. A timeout means that no snapshot arrived within the requested window.
- get_symbol_info is backed by the SDK quote snapshot because Settrade SDK v2 has no separate symbol master operation.
- Treat market data as observations, not recommendations or promises of execution.

## Common errors

- SESSION_EXPIRED: the MCP retries once after re-login. If the retry fails, restart the MCP process and verify the local profile credentials.
- RATE_LIMITED: wait before calling again and avoid repeated quote or candle requests.
- NETWORK_ERROR: check the local host's internet connection and Settrade availability, then retry once after a short pause.
- INVALID_ORDER: for market reads this commonly means the symbol or interval was not accepted. Verify spelling and supported interval.
- UNKNOWN_ERROR: report the stable error code and sanitized detail; never request or reveal app secrets or PINs.
