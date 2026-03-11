from __future__ import annotations

import time
from collections import defaultdict

from crypto_move_bot.coingecko import CoinGeckoClient
from crypto_move_bot.config import AppConfig
from crypto_move_bot.dexscreener import (
    DexScreenerClient,
    build_manual_candidates,
    safe_fetch_pairs_for_candidates,
)
from crypto_move_bot.models import PairSnapshot
from crypto_move_bot.notifier import FeishuWebhookNotifier, MultiNotifier, StdoutNotifier
from crypto_move_bot.signals import RollingWindowSignalEngine
from crypto_move_bot.storage import AlertStore


class MoveAlertApp:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.seed_client = CoinGeckoClient()
        self.client = DexScreenerClient()
        self.engine = RollingWindowSignalEngine(config.signal)
        self.store = AlertStore(config.database_path)
        notifiers = [StdoutNotifier()]
        if config.feishu.webhook_url:
            notifiers.append(FeishuWebhookNotifier(config.feishu.webhook_url))
        self.notifier = MultiNotifier(notifiers)
        self.tracked_pairs: dict[str, PairSnapshot] = {}

    def run(self) -> None:
        next_discovery_at = 0.0
        while True:
            now = time.time()
            if now >= next_discovery_at or not self.tracked_pairs:
                self.refresh_discovery()
                next_discovery_at = now + self.config.signal.discovery_interval_seconds

            self.poll_once()
            time.sleep(self.config.signal.poll_interval_seconds)

    def refresh_discovery(self) -> None:
        print(
            "Starting discovery refresh: loading CoinGecko top market-cap and top-volume union seeds.",
            flush=True,
        )
        seeds = self.seed_client.fetch_union_top_coins(
            self.config.top_market_cap_seed_count,
            self.config.top_volume_seed_count,
        )
        print(
            f"Loaded {len(seeds)} union seeds. Resolving best DexScreener pairs now.",
            flush=True,
        )
        seed_snapshots, errors = self.client.find_best_pairs_for_seeds(seeds, self.config.chains)
        manual_candidates = build_manual_candidates(self.config.chains, self.config.manual_tokens)
        manual_snapshots: list[PairSnapshot] = []
        if manual_candidates:
            manual_snapshots, manual_errors = safe_fetch_pairs_for_candidates(self.client, manual_candidates)
            errors.extend(manual_errors)

        snapshots = self._dedupe_snapshots(seed_snapshots + manual_snapshots)
        if errors:
            for error in errors:
                print(f"Discovery warning: {error}", flush=True)
        print(
            "Discovery fetched "
            f"{len(seeds)} union seeds, matched {len(seed_snapshots)} seed pairs, "
            f"added {len(manual_snapshots)} manual pairs, and kept {len(snapshots)} unique raw pair snapshots.",
            flush=True,
        )

        selected = self._select_pairs(
            snapshots,
            min_liquidity_usd=self.config.filters.min_liquidity_usd,
            min_volume_5m_usd=self.config.filters.min_volume_5m_usd,
            min_volume_1h_usd=self.config.filters.min_volume_1h_usd,
            min_pair_age_minutes=self.config.filters.min_pair_age_minutes,
            min_market_cap_usd=self.config.filters.min_market_cap_usd,
            keyword_blacklist=tuple(keyword.lower() for keyword in self.config.filters.keyword_blacklist),
        )

        if not selected and snapshots:
            print(
                "Strict discovery filters returned 0 pairs. Falling back to relaxed filters.",
                flush=True,
            )
            selected = self._select_pairs(
                snapshots,
                min_liquidity_usd=min(self.config.filters.min_liquidity_usd, 25_000.0),
                min_volume_5m_usd=min(self.config.filters.min_volume_5m_usd, 2_000.0),
                min_volume_1h_usd=min(self.config.filters.min_volume_1h_usd, 25_000.0),
                min_pair_age_minutes=min(self.config.filters.min_pair_age_minutes, 120),
                min_market_cap_usd=min(self.config.filters.min_market_cap_usd, 5_000_000.0),
                keyword_blacklist=(),
            )

        self.tracked_pairs = {snapshot.pair_address: snapshot for snapshot in selected}
        print(f"Tracking {len(self.tracked_pairs)} pairs after discovery refresh.", flush=True)

    def poll_once(self) -> None:
        if not self.tracked_pairs:
            print("No tracked pairs yet. Waiting for discovery.", flush=True)
            return

        grouped: dict[str, list[str]] = defaultdict(list)
        for snapshot in self.tracked_pairs.values():
            grouped[snapshot.chain_id].append(snapshot.token_address)

        live_pairs: dict[str, PairSnapshot] = {}
        for chain_id, token_addresses in grouped.items():
            for snapshot in self.client.fetch_pairs_for_tokens(chain_id, token_addresses):
                if snapshot.pair_address in self.tracked_pairs:
                    live_pairs[snapshot.pair_address] = snapshot

        for pair_address, snapshot in live_pairs.items():
            event = self.engine.observe(snapshot)
            self.tracked_pairs[pair_address] = snapshot
            if event is None:
                continue
            self.store.record_alert(event)
            self.notifier.notify(event)

    def _select_pairs(
        self,
        snapshots: list[PairSnapshot],
        min_liquidity_usd: float,
        min_volume_5m_usd: float,
        min_volume_1h_usd: float,
        min_pair_age_minutes: int,
        min_market_cap_usd: float,
        keyword_blacklist: tuple[str, ...],
    ) -> list[PairSnapshot]:
        best_by_token: dict[tuple[str, str], PairSnapshot] = {}

        for snapshot in snapshots:
            if snapshot.chain_id not in self.config.chains:
                continue
            if snapshot.liquidity_usd < min_liquidity_usd:
                continue
            if snapshot.volume_5m_usd < min_volume_5m_usd:
                continue
            if snapshot.volume_1h_usd < min_volume_1h_usd:
                continue
            market_cap_like = snapshot.market_cap_usd or snapshot.fdv_usd
            if market_cap_like < min_market_cap_usd:
                continue
            if snapshot.pair_created_at_ms:
                age_minutes = (int(time.time() * 1000) - snapshot.pair_created_at_ms) / 60_000
                if age_minutes < min_pair_age_minutes:
                    continue

            haystack = f"{snapshot.base_symbol} {snapshot.base_name}".lower()
            if keyword_blacklist and any(keyword in haystack for keyword in keyword_blacklist):
                continue

            key = (snapshot.chain_id, snapshot.token_address)
            current = best_by_token.get(key)
            if current is None or (snapshot.liquidity_usd, snapshot.volume_5m_usd) > (
                current.liquidity_usd,
                current.volume_5m_usd,
            ):
                best_by_token[key] = snapshot

        ranked = sorted(best_by_token.values(), key=self._rank_key, reverse=True)
        return ranked[: self.config.filters.max_pairs]

    def _rank_key(self, snapshot: PairSnapshot) -> tuple[float, float, float]:
        rank_by = self.config.filters.rank_by.strip().lower()
        if rank_by == "volume_1h":
            primary = snapshot.volume_1h_usd
        elif rank_by == "volume_5m":
            primary = snapshot.volume_5m_usd
        elif rank_by == "liquidity":
            primary = snapshot.liquidity_usd
        elif rank_by == "fdv":
            primary = snapshot.fdv_usd
        else:
            primary = snapshot.market_cap_usd or snapshot.fdv_usd
        return (primary, snapshot.liquidity_usd, snapshot.volume_5m_usd)

    def _dedupe_snapshots(self, snapshots: list[PairSnapshot]) -> list[PairSnapshot]:
        by_pair: dict[str, PairSnapshot] = {}
        for snapshot in snapshots:
            current = by_pair.get(snapshot.pair_address)
            if current is None or self._rank_key(snapshot) > self._rank_key(current):
                by_pair[snapshot.pair_address] = snapshot
        return list(by_pair.values())


def run_self_test() -> None:
    from crypto_move_bot.config import SignalConfig
    from crypto_move_bot.models import PairSnapshot

    engine = RollingWindowSignalEngine(
        SignalConfig(
            window_seconds=60,
            poll_interval_seconds=15,
            discovery_interval_seconds=300,
            threshold_percent=5.0,
            cooldown_seconds=600,
            confirm_samples_required=2,
        )
    )

    sample = PairSnapshot(
        chain_id="solana",
        token_address="token123",
        pair_address="pair123",
        dex_id="raydium",
        base_symbol="TEST",
        base_name="Test Token",
        price_usd=1.0,
        liquidity_usd=250_000.0,
        volume_5m_usd=75_000.0,
        volume_1h_usd=300_000.0,
        fdv_usd=10_000_000.0,
        market_cap_usd=8_000_000.0,
        pair_created_at_ms=int(time.time() * 1000) - 86_400_000,
        url="https://example.invalid/pair123",
    )

    base_ts = int(time.time() * 1000)
    points = [1.00, 1.02, 1.05, 1.09, 1.12, 1.13]
    for index, price in enumerate(points):
        event = engine.observe(
            PairSnapshot(
                chain_id=sample.chain_id,
                token_address=sample.token_address,
                pair_address=sample.pair_address,
                dex_id=sample.dex_id,
                base_symbol=sample.base_symbol,
                base_name=sample.base_name,
                price_usd=price,
                liquidity_usd=sample.liquidity_usd,
                volume_5m_usd=sample.volume_5m_usd,
                volume_1h_usd=sample.volume_1h_usd,
                fdv_usd=sample.fdv_usd,
                market_cap_usd=sample.market_cap_usd,
                pair_created_at_ms=sample.pair_created_at_ms,
                url=sample.url,
            ),
            observed_at_ms=base_ts + index * 15_000,
        )
        if event is not None:
            print("Self-test alert:", event)
            return

    raise SystemExit("Self-test failed: no alert generated.")
