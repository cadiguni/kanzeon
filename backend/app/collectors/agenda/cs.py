"""Próximas partidas de CS2 dos times em CS_TEAMS, pela PandaScore (plano grátis, PANDASCORE_TOKEN)."""

import logging
from datetime import datetime

import httpx

from app.collectors import CollectedEvent
from app.collectors.news import mentions_any
from app.config import settings

log = logging.getLogger(__name__)

UPCOMING_URL = "https://api.pandascore.co/csgo/matches/upcoming"
MAX_PAGES = 3  # 300 partidas cobrem algumas semanas de calendário


def _team_names(match: dict) -> list[str]:
    return [o["opponent"]["name"] for o in match.get("opponents", []) if o.get("type") == "Team" and o.get("opponent")]


def _stream(match: dict) -> str | None:
    streams = match.get("streams_list") or []
    # Prefere transmissão em português, depois a oficial principal
    for pick in (lambda s: s.get("language") == "pt", lambda s: s.get("main"), lambda s: True):
        for s in streams:
            if pick(s) and s.get("raw_url"):
                return s["raw_url"]
    return None


def parse_matches(data: list[dict], teams: list[str]) -> list[CollectedEvent]:
    events = []
    for m in data:
        names = _team_names(m)
        if not any(mentions_any(name, teams) for name in names):
            continue
        when = m.get("begin_at") or m.get("scheduled_at")
        if not when:
            continue
        title = " vs ".join(names) if len(names) == 2 else m.get("name", "Partida")
        league = (m.get("league") or {}).get("name")
        serie = (m.get("serie") or {}).get("full_name")
        details = " · ".join(p for p in (league, serie) if p) or None
        events.append(
            CollectedEvent(
                sport="cs",
                external_id=f"pandascore:{m['id']}",
                title=title,
                starts_at=datetime.fromisoformat(when.replace("Z", "+00:00")),
                details=details,
                url=_stream(m),
            )
        )
    return events


def collect(client: httpx.Client) -> list[CollectedEvent]:
    if not settings.pandascore_token or not settings.cs_team_list:
        return []
    headers = {"Authorization": f"Bearer {settings.pandascore_token}"}
    events = []
    for page in range(1, MAX_PAGES + 1):
        resp = client.get(UPCOMING_URL, headers=headers, params={"per_page": 100, "page": page, "sort": "begin_at"})
        resp.raise_for_status()
        data = resp.json()
        events.extend(parse_matches(data, settings.cs_team_list))
        if len(data) < 100:
            break
    log.info("CS: %d partidas dos times escolhidos", len(events))
    return events
