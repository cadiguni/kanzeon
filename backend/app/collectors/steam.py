"""Ofertas da Steam filtradas por gênero.

1. `featuredcategories` traz a lista de jogos em promoção ("specials").
2. `appdetails` de cada jogo traz os gêneros, usados para filtrar e categorizar.
Nenhuma das duas APIs precisa de chave.
"""

import logging
import time

import httpx

from app.collectors import CollectedItem
from app.config import settings

log = logging.getLogger(__name__)

FEATURED_URL = "https://store.steampowered.com/api/featuredcategories"
DETAILS_URL = "https://store.steampowered.com/api/appdetails"


def parse_specials(data: dict) -> list[dict]:
    """Extrai os jogos em promoção, sem repetir."""
    seen: set[int] = set()
    specials = []
    for game in data.get("specials", {}).get("items", []):
        if game.get("discount_percent", 0) > 0 and game["id"] not in seen:
            seen.add(game["id"])
            specials.append(game)
    return specials


def match_genre(details: dict, wanted: list[str]) -> str | None:
    """Devolve o primeiro gênero do jogo que está na lista desejada (ou o primeiro gênero, se a lista for vazia)."""
    genres = [g["description"] for g in details.get("genres", [])]
    if not wanted:
        return genres[0].lower() if genres else "outros"
    wanted_lower = {w.lower() for w in wanted}
    for genre in genres:
        if genre.lower() in wanted_lower:
            return genre.lower()
    return None


def to_item(game: dict, details: dict, category: str) -> CollectedItem:
    price = details.get("price_overview") or {}
    final = price.get("final", game.get("final_price"))
    return CollectedItem(
        source="steam",
        category=category,
        external_id=f"steam:{game['id']}",
        title=details.get("name") or game["name"],
        url=f"https://store.steampowered.com/app/{game['id']}",
        price=final / 100 if final is not None else None,
        discount_percent=price.get("discount_percent", game.get("discount_percent")),
    )


def collect(client: httpx.Client, pause_seconds: float = 1.5) -> list[CollectedItem]:
    cc = settings.steam_country
    featured = client.get(FEATURED_URL, params={"cc": cc, "l": "english"}).json()
    items = []
    for game in parse_specials(featured):
        resp = client.get(DETAILS_URL, params={"appids": game["id"], "cc": cc, "l": "english"})
        entry = resp.json().get(str(game["id"]), {})
        if not entry.get("success"):
            continue
        details = entry["data"]
        category = match_genre(details, settings.steam_genre_list)
        if category:
            items.append(to_item(game, details, category))
        time.sleep(pause_seconds)  # appdetails tem limite de ~200 chamadas a cada 5 min
    log.info("Steam: %d ofertas nos gêneros escolhidos", len(items))
    return items
