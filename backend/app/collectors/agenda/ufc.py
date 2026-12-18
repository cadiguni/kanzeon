"""Próximos eventos do UFC pela UFCalendar (UFCALENDAR_API_KEY).

O plano grátis tem 100 chamadas por mês, então o worker só chama esta API
uma vez a cada AGENDA_INTERVAL_HOURS, mesmo se for reiniciado.
"""

import logging
from datetime import datetime

import httpx

from app.collectors import CollectedEvent
from app.config import settings

log = logging.getLogger(__name__)

EVENTS_URL = "https://api.ufcalendar.com/v1/events"


def _dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def parse_events(data: dict) -> list[CollectedEvent]:
    events = []
    for e in data.get("data", []):
        if e.get("status") in {"completed", "cancelled", "canceled"}:
            continue
        # O que interessa é o card principal; se não vier, usa o início do evento
        when = _dt(e.get("main_card_at")) or _dt(e.get("starts_at"))
        if not when:
            continue
        details = "Card principal" + (" · PPV" if e.get("is_ppv") else "")
        events.append(
            CollectedEvent(
                sport="ufc",
                external_id=f"ufcalendar:{e['slug']}",
                title=e["title"],
                starts_at=when,
                details=details,
                url=f"https://www.ufcalendar.com/events/{e['slug']}",
            )
        )
    return events


def collect(client: httpx.Client) -> list[CollectedEvent]:
    if not settings.ufcalendar_api_key:
        return []
    resp = client.get(
        EVENTS_URL,
        headers={"Authorization": f"Bearer {settings.ufcalendar_api_key}"},
        params={"org": "ufc"},
    )
    resp.raise_for_status()
    events = parse_events(resp.json())
    log.info("UFC: %d eventos", len(events))
    return events
