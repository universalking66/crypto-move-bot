from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from crypto_move_bot.models import AlertEvent


class AlertStore:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path)
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              triggered_at_ms INTEGER NOT NULL,
              pair_address TEXT NOT NULL,
              chain_id TEXT NOT NULL,
              dex_id TEXT NOT NULL,
              base_symbol TEXT NOT NULL,
              base_name TEXT NOT NULL,
              direction TEXT NOT NULL,
              change_percent REAL NOT NULL,
              latest_price_usd REAL NOT NULL,
              baseline_price_usd REAL NOT NULL,
              liquidity_usd REAL NOT NULL,
              volume_5m_usd REAL NOT NULL,
              url TEXT NOT NULL,
              payload_json TEXT NOT NULL
            )
            """
        )
        self.connection.commit()

    def record_alert(self, event: AlertEvent) -> None:
        payload_json = json.dumps(event.__dict__, sort_keys=True)
        self.connection.execute(
            """
            INSERT INTO alerts (
              triggered_at_ms,
              pair_address,
              chain_id,
              dex_id,
              base_symbol,
              base_name,
              direction,
              change_percent,
              latest_price_usd,
              baseline_price_usd,
              liquidity_usd,
              volume_5m_usd,
              url,
              payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.triggered_at_ms,
                event.pair_address,
                event.chain_id,
                event.dex_id,
                event.base_symbol,
                event.base_name,
                event.direction,
                event.change_percent,
                event.latest_price_usd,
                event.baseline_price_usd,
                event.liquidity_usd,
                event.volume_5m_usd,
                event.url,
                payload_json,
            ),
        )
        self.connection.commit()
