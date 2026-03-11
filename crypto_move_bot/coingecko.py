from __future__ import annotations

import json
from collections import OrderedDict
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from crypto_move_bot.models import CoinSeed


COINGECKO_API_BASE = "https://api.coingecko.com/api/v3"
USER_AGENT = "crypto-move-bot/0.1"
REQUEST_TIMEOUT_SECONDS = 15


class CoinGeckoClient:
    def fetch_top_coins(self, order: str, per_page: int) -> list[CoinSeed]:
        params = urlencode(
            {
                "vs_currency": "usd",
                "order": order,
                "per_page": str(per_page),
                "page": "1",
                "sparkline": "false",
            }
        )
        url = f"{COINGECKO_API_BASE}/coins/markets?{params}"
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))

        seeds: list[CoinSeed] = []
        for item in payload:
            coin_id = str(item.get("id", "")).strip()
            symbol = str(item.get("symbol", "")).strip().upper()
            name = str(item.get("name", "")).strip()
            if not (coin_id and symbol):
                continue
            seeds.append(
                CoinSeed(
                    coin_id=coin_id,
                    symbol=symbol,
                    name=name or symbol,
                    source=order,
                )
            )
        return seeds

    def fetch_union_top_coins(
        self,
        top_market_cap: int,
        top_volume: int,
    ) -> list[CoinSeed]:
        ordered: OrderedDict[str, CoinSeed] = OrderedDict()

        for seed in self.fetch_top_coins("market_cap_desc", top_market_cap):
            ordered[seed.coin_id] = seed

        for seed in self.fetch_top_coins("volume_desc", top_volume):
            existing = ordered.get(seed.coin_id)
            if existing is None:
                ordered[seed.coin_id] = seed
            else:
                ordered[seed.coin_id] = CoinSeed(
                    coin_id=existing.coin_id,
                    symbol=existing.symbol,
                    name=existing.name,
                    source=f"{existing.source}+{seed.source}",
                )

        return list(ordered.values())
