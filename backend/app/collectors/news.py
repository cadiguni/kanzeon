"""Notícias por RSS. Para adicionar ou trocar uma fonte, edite FEEDS."""

import logging
import re
from datetime import datetime, timezone
from urllib.parse import urlencode

import feedparser
import httpx

from app.collectors import CollectedItem
from app.config import settings

log = logging.getLogger(__name__)

FEEDS: dict[str, list[str]] = {
    "futebol": ["https://ge.globo.com/rss/ge/futebol/"],
    "ufc": ["https://www.mmafighting.com/rss/current"],
    "f1": ["https://www.formula1.com/en/latest/all.xml"],
    "cs": ["https://www.hltv.org/rss/news"],
    "devops": [
        "https://devops.com/feed/",
        "https://kubernetes.io/feed.xml",
        "https://github.blog/feed/",
    ],
}
MAX_PER_FEED = 20
TEAM_CATEGORY = "meu-time"
CS_HIGHLIGHT_CATEGORY = "cs-br"


def mentions_any(title: str, names: list[str]) -> bool:
    """Procura os nomes como palavra inteira, sem diferenciar maiúsculas (paiN não bate em "pain" dentro de outra palavra)."""
    return any(re.search(rf"\b{re.escape(name)}\b", title, re.IGNORECASE) for name in names)


def highlight_cs(items: list[CollectedItem], teams: list[str]) -> list[CollectedItem]:
    for item in items:
        if item.category == "cs" and mentions_any(item.title, teams):
            item.category = CS_HIGHLIGHT_CATEGORY
    return items


def team_feed_url(team: str) -> str:
    """Busca do Google News em português, funciona para qualquer time."""
    query = urlencode({"q": f'"{team}" futebol', "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
    return f"https://news.google.com/rss/search?{query}"


def feeds_to_collect() -> dict[str, list[str]]:
    feeds = dict(FEEDS)
    if settings.favorite_team.strip():
        feeds[TEAM_CATEGORY] = [team_feed_url(settings.favorite_team.strip())]
    return feeds


def _published(entry) -> datetime | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime(*parsed[:6], tzinfo=timezone.utc) if parsed else None


def parse_feed(content: bytes, category: str) -> list[CollectedItem]:
    feed = feedparser.parse(content)
    items = []
    for entry in feed.entries[:MAX_PER_FEED]:
        link = entry.get("link")
        if not link or not entry.get("title"):
            continue
        items.append(
            CollectedItem(
                source="news",
                category=category,
                external_id=f"news:{entry.get('id') or link}",
                title=entry.title,
                url=link,
                published_at=_published(entry),
            )
        )
    return items


def collect(client: httpx.Client) -> list[CollectedItem]:
    items = []
    for category, urls in feeds_to_collect().items():
        for url in urls:
            try:
                resp = client.get(url)
                resp.raise_for_status()
                items.extend(parse_feed(resp.content, category))
            except httpx.HTTPError as exc:
                log.warning("Feed %s falhou: %s", url, exc)
    highlight_cs(items, settings.cs_team_list)
    log.info("Notícias: %d itens", len(items))
    return items
