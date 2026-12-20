---
name: settrade-analytics
description: Compare Settrade quotes and derive technical indicators, price range extrema and volume summaries from historical candles.
---

# Settrade market analytics

Use `multi_quote` for up to ten quote snapshots. Use `get_technical_indicators` for one symbol and `get_multi_symbol_indicators` to compare up to ten symbols. Use `get_support_resistance` for observed period extrema and `get_volume_analysis` for volume summaries.

## Reading results

- Always state each symbol, interval, and available candle time. Do not describe missing values as zero; short history makes some indicators unavailable.
- Indicators are descriptive calculations, not buy or sell instructions. Period high and low are extrema, not guaranteed support or resistance levels.
- Numeric values are decimal strings. Keep decimal arithmetic when doing additional calculations and state any assumptions.
- For portfolio risk, use only account data that the broker returned. Do not infer realized profit, time-weighted return, or cash flows from holdings alone.

## Common errors

- `INVALID_ORDER`: verify symbols, requested interval, or the one-to-ten symbol limit.
- `RATE_LIMITED`: wait before retrying and reduce symbols per request.
- `NETWORK_ERROR`: check connectivity and retry once after a short pause.
- `SESSION_EXPIRED`: the MCP retries once after re-login. If it still fails, restart MCP and verify the selected local profile.
- `UNKNOWN_ERROR`: report the stable code and sanitized detail. Never request credentials or PIN in chat.
