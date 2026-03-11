from __future__ import annotations

import time
from collections import defaultdict, deque

from crypto_move_bot.config import SignalConfig
from crypto_move_bot.models import AlertEvent, PairSnapshot


class RollingWindowSignalEngine:
    def __init__(self, config: SignalConfig) -> None:
        self.config = config
        self.samples: dict[str, deque[tuple[int, float]]] = defaultdict(deque)
        self.pending_hits: dict[tuple[str, str], int] = defaultdict(int)
        self.cooldowns: dict[tuple[str, str], int] = {}

    def observe(self, snapshot: PairSnapshot, observed_at_ms: int | None = None) -> AlertEvent | None:
        now_ms = observed_at_ms or int(time.time() * 1000)
        queue = self.samples[snapshot.pair_address]
        queue.append((now_ms, snapshot.price_usd))

        max_age_ms = (self.config.window_seconds + self.config.poll_interval_seconds + 5) * 1000
        while queue and now_ms - queue[0][0] > max_age_ms:
            queue.popleft()

        if len(queue) < 2:
            return None

        baseline_ts, baseline_price = queue[0]
        if now_ms - baseline_ts < self.config.window_seconds * 1000:
            return None
        if baseline_price <= 0:
            return None

        change_ratio = (snapshot.price_usd - baseline_price) / baseline_price
        change_percent = change_ratio * 100.0
        if abs(change_percent) < self.config.threshold_percent:
            self._reset_pair(snapshot.pair_address)
            return None

        direction = "up" if change_percent > 0 else "down"
        key = (snapshot.pair_address, direction)
        cooldown_until = self.cooldowns.get(key)
        if cooldown_until and cooldown_until > now_ms:
            return None

        self.pending_hits[key] += 1
        if self.pending_hits[key] < self.config.confirm_samples_required:
            return None

        self.pending_hits[key] = 0
        self.cooldowns[key] = now_ms + self.config.cooldown_seconds * 1000

        return AlertEvent(
            pair_address=snapshot.pair_address,
            chain_id=snapshot.chain_id,
            dex_id=snapshot.dex_id,
            base_symbol=snapshot.base_symbol,
            base_name=snapshot.base_name,
            direction=direction,
            change_percent=change_percent,
            latest_price_usd=snapshot.price_usd,
            baseline_price_usd=baseline_price,
            liquidity_usd=snapshot.liquidity_usd,
            volume_5m_usd=snapshot.volume_5m_usd,
            url=snapshot.url,
            triggered_at_ms=now_ms,
        )

    def _reset_pair(self, pair_address: str) -> None:
        for direction in ("up", "down"):
            self.pending_hits[(pair_address, direction)] = 0
