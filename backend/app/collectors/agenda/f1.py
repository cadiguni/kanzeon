"""Calendário da F1 pela API da Jolpica (sucessora da Ergast). Gratuita e sem chave."""

import logging
from datetime import datetime, timezone

import httpx

from app.collectors import CollectedEvent

log = logging.getLogger(__name__)

RACES_URL = "https://api.jolpi.ca/ergast/f1/current/races/"

# Sessões que entram na agenda, com o nome em português
SESSIONS = {
    "SprintQualifying": "Classificação da sprint",
    "Sprint": "Sprint",
    "Qualifying": "Classificação",
}


def _when(session: dict) -> datetime | None:
    if not session.get("date"):
        return None
    time = session.get("time", "00:00:00Z").replace("Z", "+00:00")
    return datetime.fromisoformat(f"{session['date']}T{time}").astimezone(timezone.utc)


def parse_races(data: dict) -> list[CollectedEvent]:
    events = []
    for race in data["MRData"]["RaceTable"]["Races"]:
        base_id = f"f1:{race['season']}:{race['round']}"
        name = race["raceName"]
        url = race.get("url")
        for key, label in SESSIONS.items():
            when = _when(race.get(key) or {})
            if when:
                events.append(CollectedEvent("f1", f"{base_id}:{key}", name, when, label, url))
        when = _when(race)
        if when:
            events.append(CollectedEvent("f1", f"{base_id}:Race", name, when, "Corrida", url))
    return events


def collect(client: httpx.Client) -> list[CollectedEvent]:
    resp = client.get(RACES_URL, params={"limit": 100})
    resp.raise_for_status()
    events = parse_races(resp.json())
    log.info("F1: %d sessões no calendário", len(events))
    return events
