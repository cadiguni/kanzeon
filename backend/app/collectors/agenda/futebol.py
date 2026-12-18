"""Jogos do time do coração pelo football-data.org (v4).

Precisa de um token gratuito (FOOTBALL_DATA_TOKEN). O plano grátis permite 10 chamadas por minuto;
este coletor faz no máximo 3 por rodada.
"""

import logging
import unicodedata
from datetime import datetime, timezone

import httpx

from app.collectors import CollectedEvent
from app.config import settings

log = logging.getLogger(__name__)

API = "https://api.football-data.org/v4"
UPCOMING = {"SCHEDULED", "TIMED", "IN_PLAY", "PAUSED"}

_team_id_cache: dict[str, int] = {}


def _normalize(text: str) -> str:
    """Minúsculas e sem acento, para "Grêmio" bater com "Gremio"."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


def find_team_id(teams_data: dict, team: str) -> int | None:
    wanted = _normalize(team)
    for t in teams_data.get("teams", []):
        names = [t.get("name") or "", t.get("shortName") or "", t.get("tla") or ""]
        if any(_normalize(n) == wanted for n in names):
            return t["id"]
    for t in teams_data.get("teams", []):
        if wanted in _normalize(t.get("name") or ""):
            return t["id"]
    return None


def parse_matches(data: dict, now: datetime | None = None) -> list[CollectedEvent]:
    now = now or datetime.now(timezone.utc)
    events = []
    for m in data.get("matches", []):
        if m.get("status") not in UPCOMING:
            continue
        starts_at = datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00"))
        if starts_at < now and m["status"] in {"SCHEDULED", "TIMED"}:
            continue
        home = m["homeTeam"].get("shortName") or m["homeTeam"].get("name") or "A definir"
        away = m["awayTeam"].get("shortName") or m["awayTeam"].get("name") or "A definir"
        competition = (m.get("competition") or {}).get("name")
        events.append(CollectedEvent("futebol", f"football-data:{m['id']}", f"{home} x {away}", starts_at, competition))
    return events


def _team_id(client: httpx.Client, headers: dict) -> int | None:
    if settings.football_data_team_id:
        return int(settings.football_data_team_id)
    team = settings.favorite_team.strip()
    if team in _team_id_cache:
        return _team_id_cache[team]
    resp = client.get(f"{API}/competitions/{settings.football_data_competition}/teams", headers=headers)
    resp.raise_for_status()
    team_id = find_team_id(resp.json(), team)
    if team_id is None:
        log.warning("Time %r não encontrado em %s; defina FOOTBALL_DATA_TEAM_ID", team, settings.football_data_competition)
        return None
    _team_id_cache[team] = team_id
    return team_id


def only_team(data: dict, team_id: int) -> dict:
    matches = [
        m
        for m in data.get("matches", [])
        if team_id in {(m.get("homeTeam") or {}).get("id"), (m.get("awayTeam") or {}).get("id")}
    ]
    return {"matches": matches}


def _matches(client: httpx.Client, headers: dict, team_id: int) -> dict:
    """Tenta os jogos do time (todas as competições). O plano grátis às vezes responde 403 aqui,
    porque o time joga torneios fora do plano; aí usa os jogos da competição e filtra o time."""
    resp = client.get(f"{API}/teams/{team_id}/matches", headers=headers, params={"limit": 100})
    if resp.status_code != 403:
        resp.raise_for_status()
        return resp.json()
    log.info("football-data: jogos do time bloqueados no plano, usando %s", settings.football_data_competition)
    resp = client.get(f"{API}/competitions/{settings.football_data_competition}/matches", headers=headers)
    resp.raise_for_status()
    return only_team(resp.json(), team_id)


def collect(client: httpx.Client) -> list[CollectedEvent]:
    if not settings.football_data_token or not settings.favorite_team.strip():
        return []
    headers = {"X-Auth-Token": settings.football_data_token}
    team_id = _team_id(client, headers)
    if team_id is None:
        return []
    events = parse_matches(_matches(client, headers, team_id))
    log.info("Futebol: %d jogos de %s", len(events), settings.favorite_team)
    return events
