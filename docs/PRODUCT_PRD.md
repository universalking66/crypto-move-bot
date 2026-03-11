# Crypto Move Bot PRD

Date: 2026-03-11
Stage: MVP / v0.1

## 1. Product Summary

Crypto Move Bot is a lightweight crypto alert product for traders and researchers who want to detect short-term market moves without staring at charts all day.

The MVP monitors a curated set of important coins, maps them to tradable on-chain pairs, watches short time windows, and sends alerts to Feishu when the move threshold is hit.

Current MVP signal rule:
- 60-second rolling window
- 5 percent up or down move
- 2 consecutive hits for confirmation
- Feishu webhook + terminal output

## 2. Problem Statement

Users who trade or research crypto have three practical problems:

- They cannot manually watch many coins all day.
- Important short-term moves happen fast and are easy to miss.
- Existing tools are often too expensive, too heavy, too exchange-centric, or not aligned with a Feishu-first workflow.

Most GitHub bots can "run," but many are still wrappers, demos, or single-source trackers rather than a usable alert product.

## 3. Target Users

Primary users:
- On-chain traders
- Short-term discretionary traders
- Crypto researchers

Secondary users:
- Community operators
- Alpha groups
- Small research teams
- Crypto content creators

User profile:
- Needs fast signal discovery
- Does not want to watch charts all day
- Values practical alerts over complex terminals
- Prefers a setup that can run locally and start working quickly

## 4. Product Goals

- Detect meaningful short-term moves among important coins.
- Reduce manual chart-watching time.
- Deliver alerts in the user's actual workflow, starting with Feishu.
- Build a free MVP that is immediately usable.
- Create a foundation that can later grow into a richer monitoring product.

## 5. Core Product Definition

This product is:
- An alerting system
- A short-term move detection tool
- A lightweight on-chain monitoring workflow

This product is not:
- An auto-trading bot
- A full market terminal
- A quant execution system
- A perfect full-market coverage engine

## 6. Data Sources and Official Links

Official data sources used by the product:

CoinGecko:
- API landing page: <https://www.coingecko.com/en/api>
- Official docs: <https://docs.coingecko.com/>
- Markets endpoint used in MVP: <https://docs.coingecko.com/reference/coins-markets>

DexScreener:
- Official site: <https://dexscreener.com/>
- Official API docs: <https://docs.dexscreener.com/api/reference>

How they are used:
- CoinGecko decides what to watch.
- DexScreener decides how to watch it at the pair level.

## 7. Why CoinGecko + DexScreener

CoinGecko is better for market-level asset selection:
- Top coins by market cap
- Top coins by volume
- Broad market context

DexScreener is better for on-chain pair-level monitoring:
- Pair discovery
- Pair liquidity
- 5-minute and 1-hour volume
- Pair-level price tracking

This separation is intentional:
- CoinGecko answers: which assets matter?
- DexScreener answers: which on-chain pair should be monitored?

## 8. Core Product Workflow

1. Pull top 100 coins by market cap from CoinGecko.
2. Pull top 100 coins by volume from CoinGecko.
3. Build the union of those two sets.
4. Resolve each seed coin to a best-fit DexScreener pair on configured chains.
5. Filter pairs by liquidity, volume, pair age, and market-cap-like size.
6. Poll tracked pairs every 15 seconds.
7. Maintain a 60-second rolling price window.
8. Trigger an alert when absolute move reaches 5 percent and the signal is confirmed twice.
9. Send alerts to Feishu and stdout.
10. Store alerts in SQLite.

## 9. Current MVP Functional Scope

Included now:
- Coin universe discovery
- Pair matching
- Pair filtering
- Rolling-window signal detection
- Alert cooldowns
- Feishu delivery
- Terminal delivery
- SQLite storage
- Manual token overrides

Not included yet:
- Contract-level exact mapping
- Dashboard
- Multi-user accounts
- Backtesting
- Automated order execution

## 10. Current Default Rules

Configured chains:
- Ethereum
- BNB Chain
- Base
- Arbitrum
- Solana
- Optimism

Default filters:
- min_liquidity_usd = 100000
- min_volume_5m_usd = 20000
- min_volume_1h_usd = 100000
- min_pair_age_minutes = 1440
- min_market_cap_usd = 10000000
- max_pairs = 250

Default signal:
- window_seconds = 60
- poll_interval_seconds = 15
- discovery_interval_seconds = 300
- threshold_percent = 5
- confirm_samples_required = 2
- cooldown_seconds = 1800

## 11. Core Technical Path

Current MVP technical path:
- Python CLI service
- CoinGecko markets API for seed discovery
- DexScreener REST API for pair resolution and live polling
- In-memory rolling window signal engine
- Feishu webhook notifier
- SQLite alert store

Current implementation modules:
- `crypto_move_bot/main.py`: entrypoint
- `crypto_move_bot/app.py`: orchestration
- `crypto_move_bot/coingecko.py`: market seed discovery
- `crypto_move_bot/dexscreener.py`: pair resolution and pair polling
- `crypto_move_bot/signals.py`: alert logic
- `crypto_move_bot/notifier.py`: stdout + Feishu delivery
- `crypto_move_bot/storage.py`: SQLite persistence

Planned technical evolution:
- Move from symbol/name search to contract-level exact mapping
- Add watchlists and strategy groups
- Add history queries and analytics
- Add dashboard and service mode
- Add API and multi-user support

## 12. Difference From GitHub Open-Source Projects

The live data in this product does not come from GitHub.

GitHub is only used as a reference layer for implementation ideas, wrappers, and comparable bot shapes.

Reference projects:
- DexScreener MCP wrapper: <https://github.com/openSVM/dexscreener-mcp-server>
- GeckoTerminal Python wrapper: <https://github.com/samuel-poon/geckoterminal>
- DexScreener tracker demo: <https://github.com/Hormold/dexscreener-tracker>

Most open-source repos fall into one of these categories:
- API wrapper
- Demo bot
- Single-channel notifier
- Trending tracker

This product is different because it is not designed as "just another wrapper" or "just a demo tracker." It is designed as a usable alert product with a defined asset universe, explicit signal logic, and an actual delivery workflow.

## 13. Core Differentiation

Core differentiator 1:
- The monitored universe is defined by market relevance, not just trending tokens.
- It uses top 100 by market cap union top 100 by volume.

Core differentiator 2:
- It splits the problem into two layers:
- market-level selection through CoinGecko
- on-chain monitoring through DexScreener

Core differentiator 3:
- It is event-driven, not only price-threshold driven.
- The focus is short-window moves, not only static price conditions.

Core differentiator 4:
- It is built for practical workflow delivery through Feishu, not only Telegram-centric hobby bot setups.

Core differentiator 5:
- It is lightweight and local-first.
- A user can run it quickly without adopting a heavy infrastructure stack.

## 14. Why This Is Not Just a GitHub Demo

This product adds product logic on top of raw integrations:
- explicit target users
- clear monitored universe design
- filtering logic
- short-term move detection logic
- confirmation logic
- cooldown logic
- Feishu-first alert delivery
- local storage for audit and follow-up

That is the difference between "a working script" and "an actual product direction."

## 15. Growth Roadmap

Phase 1: Personal Utility
- Make it useful for one trader on one machine
- Optimize alert quality
- Reduce setup friction

Phase 2: Trader Workbench
- Add watchlists
- Add configurable thresholds
- Add asset groups
- Add alert history browsing

Phase 3: Monitoring Product
- Add dashboard
- Add signal analytics
- Add multiple channels
- Add process management and hosted deployment options

Phase 4: Team Product
- Add multi-user support
- Add shared spaces
- Add role-based notification routing
- Add team-level strategy templates

## 16. Promotion / Go-To-Market Plan

Initial distribution:
- Founder-led distribution
- Show real alert screenshots and demos
- Start with a small set of active traders and researchers

Content strategy:
- Publish examples of missed moves vs. detected moves
- Explain why event-based alerts are better than static price alerts for this use case
- Compare lightweight setup vs. heavy terminal products

Community channels:
- X
- Telegram
- Discord
- WeChat groups
- Feishu groups
- Personal blog / landing page

Product-led growth hooks:
- Fast setup
- Useful default config
- Feishu-ready workflow
- Simple local run experience

## 17. Success Metrics

MVP success metrics:
- User can start the bot in under 10 minutes
- First alert is delivered reliably
- Users keep it running because it provides useful signals
- False alerts stay within acceptable tolerance

Product metrics to track later:
- 7-day retention
- Alert open/read rate
- Alert click-through rate
- Number of active watchlists
- Alert-to-action conversion

## 18. Current Risks

- Pair matching is still search-based, not contract-exact.
- Public APIs can be rate-limited or incomplete.
- Tracked pair count can be lower than seed count.
- Coverage is meaningful but not perfect.
- First discovery can be slow.

## 19. Current Product Thesis

The thesis behind this product is:

A lightweight alert tool can win if it does three things well:
- chooses the right assets to monitor
- detects meaningful short-term moves
- delivers alerts where the user actually works

That is the reason this product is built around:
- CoinGecko for asset relevance
- DexScreener for on-chain monitoring
- Feishu for workflow delivery

## 20. Conclusion

Crypto Move Bot is best defined as:

A lightweight crypto move alert product for traders and researchers, built on CoinGecko plus DexScreener, focused on short-term event detection rather than general charting.

It is not meant to be a generic open-source toy bot.
It is meant to become a practical monitoring product.
