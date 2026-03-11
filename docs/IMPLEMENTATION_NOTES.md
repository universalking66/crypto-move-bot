# Crypto Move Bot

This is a free-MVP multi-chain move alert bot built around CoinGecko top-coin seeds plus DexScreener REST.

## What it does

- Builds a union seed set from top market-cap coins and top volume coins
- Searches DexScreener for the best matching pair on the configured chains
- Optionally adds any manually configured token addresses on top of that union seed set
- Filters by liquidity, 5 minute volume, 1 hour volume, market-cap-like size, and pair age
- Polls tracked tokens every 15 seconds
- Maintains a 60 second rolling window per tracked pair
- Triggers an alert when the 60 second move reaches 5 percent or more
- Prints alerts to stdout and optionally posts them to a Feishu webhook
- Stores alert history in SQLite

## Quick start

1. Copy `crypto_move_bot.example.json` to your real config file if you want to customize it.
2. Set `FEISHU_WEBHOOK_URL` in your shell if you want Feishu delivery.
3. Run the self-test:

```bash
python3 -m crypto_move_bot.main --self-test
```

4. Start the bot:

```bash
python3 -m crypto_move_bot.main --config crypto_move_bot.example.json
```

## Notes

- This MVP uses official DexScreener REST for discovery and monitoring. It does not depend on an unofficial websocket feed.
- Ranking can be switched between `market_cap`, `fdv`, `liquidity`, `volume_1h`, and `volume_5m`.
- The default `max_pairs` cap is 250 so the market-cap top 100 and volume top 100 union is not truncated back to 100.
- The free version is intentionally conservative. It does not claim full-chain full-token coverage.
- Seed count and tracked pair count are not the same number: some top coins will not have a matching DexScreener pair on the configured chains.
- If you want broader coverage later, the next extension is adding GeckoTerminal as a secondary discovery and confirmation source.
