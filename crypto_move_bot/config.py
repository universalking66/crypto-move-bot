from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_CHAINS = [
    "ethereum",
    "bsc",
    "base",
    "arbitrum",
    "solana",
    "optimism",
]


@dataclass(frozen=True)
class FilterConfig:
    min_liquidity_usd: float = 100_000.0
    min_volume_5m_usd: float = 20_000.0
    min_volume_1h_usd: float = 100_000.0
    min_pair_age_minutes: int = 24 * 60
    max_pairs: int = 250
    min_market_cap_usd: float = 0.0
    rank_by: str = "market_cap"
    keyword_blacklist: tuple[str, ...] = ()


@dataclass(frozen=True)
class SignalConfig:
    window_seconds: int = 60
    poll_interval_seconds: int = 15
    discovery_interval_seconds: int = 300
    threshold_percent: float = 5.0
    cooldown_seconds: int = 30 * 60
    confirm_samples_required: int = 2


@dataclass(frozen=True)
class FeishuConfig:
    webhook_url: str = ""


@dataclass(frozen=True)
class AppConfig:
    chains: tuple[str, ...] = tuple(DEFAULT_CHAINS)
    filters: FilterConfig = field(default_factory=FilterConfig)
    signal: SignalConfig = field(default_factory=SignalConfig)
    feishu: FeishuConfig = field(default_factory=FeishuConfig)
    database_path: str = "crypto_move_bot.sqlite3"
    manual_tokens: dict[str, tuple[str, ...]] = field(default_factory=dict)
    top_market_cap_seed_count: int = 100
    top_volume_seed_count: int = 100


def _tuple_of_strings(values: list[str] | tuple[str, ...] | None) -> tuple[str, ...]:
    if not values:
        return ()
    return tuple(str(item).strip() for item in values if str(item).strip())


def load_config(path: str | Path) -> AppConfig:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))

    filters = payload.get("filters", {})
    signal = payload.get("signal", {})
    feishu = payload.get("feishu", {})
    manual_tokens_raw = payload.get("manual_tokens", {})

    manual_tokens = {
        str(chain).strip().lower(): _tuple_of_strings(tokens)
        for chain, tokens in manual_tokens_raw.items()
        if _tuple_of_strings(tokens)
    }

    webhook_url = os.getenv("FEISHU_WEBHOOK_URL", feishu.get("webhook_url", ""))

    return AppConfig(
        chains=_tuple_of_strings(payload.get("chains")) or tuple(DEFAULT_CHAINS),
        filters=FilterConfig(
            min_liquidity_usd=float(filters.get("min_liquidity_usd", 100_000.0)),
            min_volume_5m_usd=float(filters.get("min_volume_5m_usd", 20_000.0)),
            min_volume_1h_usd=float(filters.get("min_volume_1h_usd", 100_000.0)),
            min_pair_age_minutes=int(filters.get("min_pair_age_minutes", 24 * 60)),
            max_pairs=int(filters.get("max_pairs", 250)),
            min_market_cap_usd=float(filters.get("min_market_cap_usd", 0.0)),
            rank_by=str(filters.get("rank_by", "market_cap")),
            keyword_blacklist=_tuple_of_strings(filters.get("keyword_blacklist")),
        ),
        signal=SignalConfig(
            window_seconds=int(signal.get("window_seconds", 60)),
            poll_interval_seconds=int(signal.get("poll_interval_seconds", 15)),
            discovery_interval_seconds=int(signal.get("discovery_interval_seconds", 300)),
            threshold_percent=float(signal.get("threshold_percent", 5.0)),
            cooldown_seconds=int(signal.get("cooldown_seconds", 30 * 60)),
            confirm_samples_required=int(signal.get("confirm_samples_required", 2)),
        ),
        feishu=FeishuConfig(webhook_url=webhook_url),
        database_path=str(payload.get("database_path", "crypto_move_bot.sqlite3")),
        manual_tokens=manual_tokens,
        top_market_cap_seed_count=int(payload.get("top_market_cap_seed_count", 100)),
        top_volume_seed_count=int(payload.get("top_volume_seed_count", 100)),
    )
