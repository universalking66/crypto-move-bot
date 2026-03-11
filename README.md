# Crypto Move Bot

Crypto Move Bot is a lightweight alert bot for traders and researchers who want to catch short-term crypto moves without watching charts all day.

## What It Does

- Builds a monitored universe from CoinGecko top 100 by market cap union top 100 by volume
- Resolves those assets to on-chain pairs through DexScreener
- Filters pairs by liquidity, volume, age, and market-cap-like size
- Watches a 60-second rolling window
- Triggers alerts when a tracked pair moves 5 percent or more within 60 seconds
- Confirms a signal twice before alerting
- Sends alerts to stdout and Feishu webhook
- Stores alerts in SQLite

## Data Sources

Official sources used by the bot:

- CoinGecko API: <https://www.coingecko.com/en/api>
- CoinGecko docs: <https://docs.coingecko.com/>
- CoinGecko markets endpoint: <https://docs.coingecko.com/reference/coins-markets>
- DexScreener site: <https://dexscreener.com/>
- DexScreener API docs: <https://docs.dexscreener.com/api/reference>

## Quick Start

1. Use Python 3.11 or newer.
2. Optionally export your Feishu webhook:

```bash
export FEISHU_WEBHOOK_URL='https://open.feishu.cn/open-apis/bot/v2/hook/your-webhook'
```

3. Run the self-test:

```bash
python3 -m crypto_move_bot.main --self-test
```

4. Start the bot:

```bash
python3 -m crypto_move_bot.main --config crypto_move_bot.example.json
```

## Default Alert Rule

- 60-second rolling window
- 5 percent move threshold
- 2 consecutive hits required
- 30-minute cooldown per pair and direction

## Default Chains

- Ethereum
- BNB Chain
- Base
- Arbitrum
- Solana
- Optimism

## Project Layout

- `crypto_move_bot/`: source code
- `crypto_move_bot.example.json`: safe example config
- `docs/IMPLEMENTATION_NOTES.md`: implementation notes
- `docs/PRODUCT_PRD.md`: product PRD
- `PUBLISH_TO_GITHUB.md`: GitHub publishing checklist

## Current Limitations

- Pair matching is still search-based, not contract-exact
- Public API coverage is good but not perfect
- First discovery can be slow
- This is an alert product, not an auto-trading system
