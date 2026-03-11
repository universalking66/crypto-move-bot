from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TokenCandidate:
    chain_id: str
    token_address: str
    source: str


@dataclass(frozen=True)
class CoinSeed:
    coin_id: str
    symbol: str
    name: str
    source: str


@dataclass(frozen=True)
class PairSnapshot:
    chain_id: str
    token_address: str
    pair_address: str
    dex_id: str
    base_symbol: str
    base_name: str
    price_usd: float
    liquidity_usd: float
    volume_5m_usd: float
    volume_1h_usd: float
    fdv_usd: float
    market_cap_usd: float
    pair_created_at_ms: int | None
    url: str


@dataclass(frozen=True)
class AlertEvent:
    pair_address: str
    chain_id: str
    dex_id: str
    base_symbol: str
    base_name: str
    direction: str
    change_percent: float
    latest_price_usd: float
    baseline_price_usd: float
    liquidity_usd: float
    volume_5m_usd: float
    url: str
    triggered_at_ms: int
