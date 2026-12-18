"""Notícias por RSS. Para adicionar ou trocar uma fonte, edite FEEDS."""

import logging
from datetime import datetime, timezone

import feedparser
import httpx

from app.collectors import CollectedItem

log = logging.getLogger(__name__)

FEEDS: dict[str, list[str]] = {
    "futebol": ["https://ge.globo.com/rss/ge/futebol/"],
    "ufc": ["https://www.mmafighting.com/rss/current"],
    "f1": ["https://www.formula1.com/en/latest/all.xml"],
    "devops": [
        "https://devops.com/feed/",
        "https://kubernetes.io/feed.xml",
        "https://github.blog/feed/",
    ],
}
MAX_PER_FEED = 20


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
    for category, urls in FEEDS.items():
        for url in urls:
            try:
                resp = client.get(url)
                resp.raise_for_status()
                items.extend(parse_feed(resp.content, category))
            except httpx.HTTPError as exc:
                log.warning("Feed %s falhou: %s", url, exc)
    log.info("Notícias: %d itens", len(items))
    return items
