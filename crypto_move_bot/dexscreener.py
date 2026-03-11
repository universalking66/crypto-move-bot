from __future__ import annotations

import json
import time
from collections import defaultdict
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from crypto_move_bot.models import CoinSeed, PairSnapshot, TokenCandidate


USER_AGENT = "crypto-move-bot/0.1"
REQUEST_TIMEOUT_SECONDS = 15
TOKEN_BATCH_SIZE = 30

DEXSCREENER_API_BASE = "https://api.dexscreener.com"
LATEST_TOKEN_PROFILES_URL = f"{DEXSCREENER_API_BASE}/token-profiles/latest/v1"
LATEST_TOKEN_BOOSTS_URL = f"{DEXSCREENER_API_BASE}/token-boosts/latest/v1"
TOP_TOKEN_BOOSTS_URL = f"{DEXSCREENER_API_BASE}/token-boosts/top/v1"


class DexScreenerClient:
    def fetch_json(self, url: str) -> list[dict] | dict:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            payload = response.read().decode("utf-8")
        return json.loads(payload)

    def fetch_latest_profiles(self) -> list[dict]:
        payload = self.fetch_json(LATEST_TOKEN_PROFILES_URL)
        return payload if isinstance(payload, list) else []

    def fetch_latest_boosts(self) -> list[dict]:
        payload = self.fetch_json(LATEST_TOKEN_BOOSTS_URL)
        return payload if isinstance(payload, list) else []

    def fetch_top_boosts(self) -> list[dict]:
        payload = self.fetch_json(TOP_TOKEN_BOOSTS_URL)
        return payload if isinstance(payload, list) else []

    def discover_candidates(
        self,
        allowed_chains: Iterable[str],
        manual_tokens: dict[str, tuple[str, ...]],
    ) -> list[TokenCandidate]:
        allowed = {chain.strip().lower() for chain in allowed_chains}
        candidates: dict[tuple[str, str], TokenCandidate] = {}

        def add_candidate(chain_id: str | None, token_address: str | None, source: str) -> None:
            if not chain_id or not token_address:
                return
            chain_key = chain_id.strip().lower()
            token_key = token_address.strip()
            if not chain_key or not token_key or chain_key not in allowed:
                return
            candidates[(chain_key, token_key)] = TokenCandidate(
                chain_id=chain_key,
                token_address=token_key,
                source=source,
            )

        for payload in (self.fetch_latest_profiles(), self.fetch_latest_boosts(), self.fetch_top_boosts()):
            for item in payload:
                add_candidate(item.get("chainId"), item.get("tokenAddress"), "dexscreener")

        for chain_id, token_addresses in manual_tokens.items():
            for token_address in token_addresses:
                add_candidate(chain_id, token_address, "manual")

        return list(candidates.values())

    def fetch_pairs_for_tokens(
        self,
        chain_id: str,
        token_addresses: list[str],
    ) -> list[PairSnapshot]:
        snapshots: list[PairSnapshot] = []

        for start in range(0, len(token_addresses), TOKEN_BATCH_SIZE):
            batch = token_addresses[start : start + TOKEN_BATCH_SIZE]
            joined = ",".join(quote(address, safe="") for address in batch)
            url = f"{DEXSCREENER_API_BASE}/tokens/v1/{chain_id}/{joined}"
            payload = self.fetch_json(url)
            if not isinstance(payload, list):
                continue
            for item in payload:
                snapshot = parse_pair_snapshot(item)
                if snapshot is not None:
                    snapshots.append(snapshot)
            time.sleep(0.1)

        return snapshots

    def search_pairs(self, query: str) -> list[PairSnapshot]:
        if not query.strip():
            return []
        url = f"{DEXSCREENER_API_BASE}/latest/dex/search/?q={quote(query.strip())}"
        payload = self.fetch_json(url)
        pairs = payload.get("pairs", []) if isinstance(payload, dict) else []
        snapshots: list[PairSnapshot] = []
        for item in pairs:
            snapshot = parse_pair_snapshot(item)
            if snapshot is not None:
                snapshots.append(snapshot)
        return snapshots

    def find_best_pairs_for_seeds(
        self,
        seeds: list[CoinSeed],
        allowed_chains: Iterable[str],
    ) -> tuple[list[PairSnapshot], list[str]]:
        allowed = {chain.strip().lower() for chain in allowed_chains}
        matched: list[PairSnapshot] = []
        errors: list[str] = []
        total = len(seeds)

        if total:
            print(
                f"Discovery progress: starting DexScreener pair resolution for {total} seeds.",
                flush=True,
            )

        for index, seed in enumerate(seeds, start=1):
            snapshots = self._search_seed_snapshots(seed, errors)
            if not snapshots:
                if index == 1 or index % 25 == 0 or index == total:
                    print(
                        f"Discovery progress: checked {index}/{total} seeds, matched {len(matched)} pairs so far.",
                        flush=True,
                    )
                continue

            best = self._pick_best_seed_match(seed, snapshots, allowed)
            if best is not None:
                matched.append(best)
            time.sleep(0.05)
            if index == 1 or index % 25 == 0 or index == total:
                print(
                    f"Discovery progress: checked {index}/{total} seeds, matched {len(matched)} pairs so far.",
                    flush=True,
                )

        return matched, errors

    def _search_seed_snapshots(self, seed: CoinSeed, errors: list[str]) -> list[PairSnapshot]:
        queries = [seed.symbol]
        if seed.name and seed.name.upper() != seed.symbol:
            queries.append(seed.name)

        for query in queries:
            try:
                snapshots = self.search_pairs(query)
            except (HTTPError, URLError, TimeoutError, OSError) as exc:
                errors.append(f"{seed.coin_id}:{query}: {exc}")
                continue
            if snapshots:
                return snapshots
        return []

    def _pick_best_seed_match(
        self,
        seed: CoinSeed,
        snapshots: list[PairSnapshot],
        allowed_chains: set[str],
    ) -> PairSnapshot | None:
        exact_symbol = [
            snapshot
            for snapshot in snapshots
            if snapshot.chain_id in allowed_chains and snapshot.base_symbol.upper() == seed.symbol
        ]
        if exact_symbol:
            return max(
                exact_symbol,
                key=lambda item: (
                    item.market_cap_usd or item.fdv_usd,
                    item.liquidity_usd,
                    item.volume_1h_usd,
                ),
            )

        loose_name = [
            snapshot
            for snapshot in snapshots
            if snapshot.chain_id in allowed_chains
            and snapshot.base_name.strip().lower() == seed.name.strip().lower()
        ]
        if loose_name:
            return max(
                loose_name,
                key=lambda item: (
                    item.market_cap_usd or item.fdv_usd,
                    item.liquidity_usd,
                    item.volume_1h_usd,
                ),
            )
        return None


def parse_pair_snapshot(payload: dict) -> PairSnapshot | None:
    try:
        chain_id = str(payload.get("chainId", "")).strip().lower()
        token_address = str(payload["baseToken"]["address"]).strip()
        pair_address = str(payload["pairAddress"]).strip()
        dex_id = str(payload.get("dexId", "")).strip()
        base_symbol = str(payload["baseToken"].get("symbol", "")).strip()
        base_name = str(payload["baseToken"].get("name", "")).strip()
        price_usd = float(payload.get("priceUsd") or 0.0)
        liquidity_usd = float((payload.get("liquidity") or {}).get("usd") or 0.0)
        volume = payload.get("volume") or {}
        volume_5m_usd = float(volume.get("m5") or 0.0)
        volume_1h_usd = float(volume.get("h1") or 0.0)
        fdv_usd = float(payload.get("fdv") or 0.0)
        market_cap_usd = float(payload.get("marketCap") or 0.0)
        pair_created_at_ms = payload.get("pairCreatedAt")
        url = str(payload.get("url", "")).strip()
    except (KeyError, TypeError, ValueError):
        return None

    if not (chain_id and token_address and pair_address and price_usd > 0):
        return None

    return PairSnapshot(
        chain_id=chain_id,
        token_address=token_address,
        pair_address=pair_address,
        dex_id=dex_id,
        base_symbol=base_symbol or token_address[:6],
        base_name=base_name or base_symbol or token_address[:6],
        price_usd=price_usd,
        liquidity_usd=liquidity_usd,
        volume_5m_usd=volume_5m_usd,
        volume_1h_usd=volume_1h_usd,
        fdv_usd=fdv_usd,
        market_cap_usd=market_cap_usd,
        pair_created_at_ms=int(pair_created_at_ms) if pair_created_at_ms else None,
        url=url,
    )


def group_candidates_by_chain(candidates: Iterable[TokenCandidate]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    for candidate in candidates:
        grouped[candidate.chain_id].append(candidate.token_address)
    return grouped


def fetch_pairs_for_candidates(
    client: DexScreenerClient,
    candidates: Iterable[TokenCandidate],
) -> list[PairSnapshot]:
    grouped = group_candidates_by_chain(candidates)
    snapshots: list[PairSnapshot] = []
    for chain_id, token_addresses in grouped.items():
        snapshots.extend(client.fetch_pairs_for_tokens(chain_id, token_addresses))
    return snapshots


def safe_fetch_pairs_for_candidates(
    client: DexScreenerClient,
    candidates: Iterable[TokenCandidate],
) -> tuple[list[PairSnapshot], list[str]]:
    grouped = group_candidates_by_chain(candidates)
    snapshots: list[PairSnapshot] = []
    errors: list[str] = []

    for chain_id, token_addresses in grouped.items():
        try:
            snapshots.extend(client.fetch_pairs_for_tokens(chain_id, token_addresses))
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            errors.append(f"{chain_id}: {exc}")

    return snapshots, errors


def build_manual_candidates(
    allowed_chains: Iterable[str],
    manual_tokens: dict[str, tuple[str, ...]],
) -> list[TokenCandidate]:
    allowed = {chain.strip().lower() for chain in allowed_chains}
    candidates: dict[tuple[str, str], TokenCandidate] = {}

    for chain_id, token_addresses in manual_tokens.items():
        chain_key = str(chain_id).strip().lower()
        if chain_key not in allowed:
            continue
        for token_address in token_addresses:
            token_key = str(token_address).strip()
            if not token_key:
                continue
            candidates[(chain_key, token_key)] = TokenCandidate(
                chain_id=chain_key,
                token_address=token_key,
                source="manual",
            )

    return list(candidates.values())
