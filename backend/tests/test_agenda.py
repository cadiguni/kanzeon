import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

from app.collectors import CollectedEvent
from app.collectors.agenda import f1

FIXTURES = Path(__file__).parent / "fixtures"


def test_f1_parses_race_qualifying_and_sprint_skipping_practice():
    events = f1.parse_races(json.loads((FIXTURES / "f1_races.json").read_text()))
    by_id = {e.external_id: e for e in events}

    race = by_id["f1:2027:1:Race"]
    assert race.title == "Australian Grand Prix"
    assert race.details == "Corrida"
    assert race.starts_at == datetime(2027, 3, 7, 4, 0, tzinfo=timezone.utc)
    assert "f1:2027:1:FirstPractice" not in by_id
    assert {"f1:2027:2:Sprint", "f1:2027:2:SprintQualifying", "f1:2027:2:Qualifying"} <= by_id.keys()
    # Corrida sem horário entra à meia-noite UTC
    assert by_id["f1:2027:3:Race"].starts_at == datetime(2027, 3, 28, tzinfo=timezone.utc)


def test_f1_collect_calls_jolpica():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.jolpi.ca"
        return httpx.Response(200, content=(FIXTURES / "f1_races.json").read_bytes())

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert len(f1.collect(client)) == 7


@pytest.mark.db
def test_events_endpoint_lists_upcoming_in_order(client):
    from app.store import save_events

    now = datetime.now(timezone.utc)
    save_events([
        CollectedEvent("f1", "e:race", "GP", now + timedelta(days=2), "Corrida"),
        CollectedEvent("ufc", "e:ufc", "UFC 400", now + timedelta(days=1), "Card principal"),
        CollectedEvent("f1", "e:old", "GP antigo", now - timedelta(days=1), "Corrida"),
        CollectedEvent("f1", "e:far", "GP distante", now + timedelta(days=60), "Corrida"),
    ])
    titles = [e["title"] for e in client.get("/events").json()]
    assert titles == ["UFC 400", "GP"]
    assert [e["title"] for e in client.get("/events", params={"sport": "f1", "days": 90}).json()] == ["GP", "GP distante"]

    # Horário mudou: atualiza em vez de duplicar
    save_events([CollectedEvent("f1", "e:race", "GP", now + timedelta(days=3), "Corrida")])
    assert len(client.get("/events", params={"sport": "f1"}).json()) == 1


def test_futebol_finds_team_ignoring_accents():
    from app.collectors.agenda import futebol

    teams = json.loads((FIXTURES / "fd_teams.json").read_text())
    assert futebol.find_team_id(teams, "Grêmio") == 1767
    assert futebol.find_team_id(teams, "gremio") == 1767
    assert futebol.find_team_id(teams, "Internacional") == 6684
    assert futebol.find_team_id(teams, "Palmeiras") is None


def test_futebol_keeps_only_upcoming_matches():
    from app.collectors.agenda import futebol

    data = json.loads((FIXTURES / "fd_matches.json").read_text())
    events = futebol.parse_matches(data, now=datetime(2027, 1, 20, tzinfo=timezone.utc))
    assert [(e.title, e.details) for e in events] == [
        ("Nacional x Grêmio", "Copa Libertadores"),
        ("Grêmio x A definir", "Campeonato Brasileiro Série A"),
    ]
    assert events[0].starts_at == datetime(2027, 2, 1, 23, 30, tzinfo=timezone.utc)


def test_futebol_collect_resolves_team_once_and_sends_token(monkeypatch):
    from app.collectors.agenda import futebol

    monkeypatch.setattr(futebol.settings, "football_data_token", "tok")
    monkeypatch.setattr(futebol.settings, "favorite_team", "Grêmio")
    monkeypatch.setattr(futebol.settings, "football_data_team_id", "")
    monkeypatch.setattr(futebol, "_team_id_cache", {})
    paths = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Auth-Token"] == "tok"
        paths.append(request.url.path)
        fixture = "fd_teams.json" if request.url.path.endswith("/teams") else "fd_matches.json"
        return httpx.Response(200, content=(FIXTURES / fixture).read_bytes())

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        futebol.collect(client)
        futebol.collect(client)
    assert paths == ["/v4/competitions/BSA/teams", "/v4/teams/1767/matches", "/v4/teams/1767/matches"]


def test_futebol_is_off_without_token(monkeypatch):
    from app.collectors.agenda import futebol

    monkeypatch.setattr(futebol.settings, "football_data_token", "")
    with httpx.Client(transport=httpx.MockTransport(lambda r: pytest.fail("não devia chamar"))) as client:
        assert futebol.collect(client) == []
