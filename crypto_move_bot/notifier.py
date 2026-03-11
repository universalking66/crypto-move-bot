from __future__ import annotations

import json
from urllib.request import Request, urlopen

from crypto_move_bot.models import AlertEvent


def format_alert_text(event: AlertEvent) -> str:
    arrow = "UP" if event.direction == "up" else "DOWN"
    return (
        f"[{arrow} {event.change_percent:+.2f}% in 60s] "
        f"{event.base_symbol} on {event.chain_id}/{event.dex_id} | "
        f"price ${event.latest_price_usd:.8f} | "
        f"liq ${event.liquidity_usd:,.0f} | "
        f"vol5m ${event.volume_5m_usd:,.0f} | "
        f"{event.url}"
    )


class Notifier:
    def notify(self, event: AlertEvent) -> None:  # pragma: no cover - interface
        raise NotImplementedError


class StdoutNotifier(Notifier):
    def notify(self, event: AlertEvent) -> None:
        print(format_alert_text(event), flush=True)


class FeishuWebhookNotifier(Notifier):
    def __init__(self, webhook_url: str) -> None:
        self.webhook_url = webhook_url

    def notify(self, event: AlertEvent) -> None:
        payload = {
            "msg_type": "text",
            "content": {
                "text": format_alert_text(event),
            },
        }
        request = Request(
            self.webhook_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=10) as response:
            response.read()


class MultiNotifier(Notifier):
    def __init__(self, notifiers: list[Notifier]) -> None:
        self.notifiers = notifiers

    def notify(self, event: AlertEvent) -> None:
        for notifier in self.notifiers:
            notifier.notify(event)
