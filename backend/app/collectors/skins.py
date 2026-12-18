"""Preços de facas de CS2 pela API pública do Skinport.

A API exige `Accept-Encoding: br`, permite 8 chamadas a cada 5 minutos e
devolve todos os itens do jogo numa chamada só.
"""

import logging

import httpx

from app.collectors import CollectedItem
from app.config import settings

log = logging.getLogger(__name__)

ITEMS_URL = "https://api.skinport.com/v1/items"
NOT_KNIVES = ("Gloves", "Hand Wraps")


def is_knife(name: str) -> bool:
    # No CS, facas e luvas começam com ★; as luvas têm "Gloves" ou "Hand Wraps" no nome
    return name.startswith("★") and not any(word in name for word in NOT_KNIVES)


def parse_items(data: list[dict], max_price: float, currency: str) -> list[CollectedItem]:
    items = []
    for raw in data:
        name = raw["market_hash_name"]
        price = raw.get("min_price")
        if not is_knife(name) or price is None or price > max_price:
            continue
        version = raw.get("version")
        title = f"{name} ({version})" if version else name
        items.append(
            CollectedItem(
                source="skins",
                category="faca",
                external_id=f"skinport:{name}:{version or ''}",
                title=title,
                url=raw["item_page"],
                price=price,
            )
        )
    items.sort(key=lambda i: i.price)
    return items


def collect(client: httpx.Client) -> list[CollectedItem]:
    resp = client.get(
        ITEMS_URL,
        params={"app_id": 730, "currency": settings.skin_currency, "tradable": 0},
        headers={"Accept-Encoding": "br"},
    )
    resp.raise_for_status()
    items = parse_items(resp.json(), settings.skin_max_price, settings.skin_currency)
    log.info("Skins: %d facas até %s %.2f", len(items), settings.skin_currency, settings.skin_max_price)
    return items
