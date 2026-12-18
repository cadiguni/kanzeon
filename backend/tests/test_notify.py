from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx
import pytest

from app import notify
from app.db import Alert, Event, Item


@pytest.fixture
def channels(monkeypatch):
    monkeypatch.setattr(notify.settings, "telegram_bot_token", "123:abc")
    monkeypatch.setattr(notify.settings, "telegram_chat_id", "42")
    monkeypatch.setattr(notify.settings, "discord_webhook_url", "https://discord.test/api/webhooks/1/x")


def recorder(status=200, fail_host=None):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.url.host == fail_host:
            return httpx.Response(500)
        return httpx.Response(status, json={"ok": True})

    return calls, httpx.Client(transport=httpx.MockTransport(handler))


def test_no_channels_configured(monkeypatch):
    monkeypatch.setattr(notify.settings, "telegram_bot_token", "")
    monkeypatch.setattr(notify.settings, "discord_webhook_url", "")
    calls, client = recorder()
    assert notify.channels() == []
    assert notify.send(client, "oi") == []
    assert calls == []


def test_send_to_telegram_and_discord(channels):
    calls, client = recorder()
    assert notify.send(client, "oi") == ["telegram", "discord"]
    assert calls[0].url.path == "/bot123:abc/sendMessage"
    assert b'"chat_id":"42"' in calls[0].content
    assert calls[1].url.host == "discord.test"


def test_one_channel_failing_does_not_stop_the_other(channels):
    _, client = recorder(fail_host="api.telegram.org")
    assert notify.send(client, "oi") == ["discord"]


def test_formats_in_portuguese_and_local_time():
    alert = Alert(term="karambit", max_price=800)
    item = Item(title="★ Karambit | Safari Mesh", url="https://skinport.com/x")
    assert notify.format_hit(alert, item, 1234.5) == (
        '🔔 ★ Karambit | Safari Mesh por R$ 1.234,50 (alerta "karambit" até R$ 800,00)\nhttps://skinport.com/x'
    )
    event = Event(sport="f1", title="Australian Grand Prix", details="Corrida",
                  starts_at=datetime(2027, 3, 7, 4, 0, tzinfo=timezone.utc))
    assert notify.format_event(event, ZoneInfo("America/Sao_Paulo")) == (
        "⏰ F1: Australian Grand Prix (Corrida) começa às 01:00"
    )


@pytest.mark.db
def test_reminders_and_hits_are_sent_once(client, channels, monkeypatch):
    from app.alerts import check_alerts
    from app.collectors import CollectedEvent, CollectedItem
    from app.db import SessionLocal
    from app.store import save, save_events

    monkeypatch.setattr(notify.settings, "event_reminder_minutes", 30)
    now = datetime.now(timezone.utc)
    save_events([
        CollectedEvent("f1", "soon", "GP", now + timedelta(minutes=20), "Corrida"),
        CollectedEvent("ufc", "later", "UFC", now + timedelta(hours=5)),
    ])
    save([CollectedItem("skins", "faca", "s:1", "★ Karambit | Safari Mesh", "u", price=700)])
    client.post("/alerts", json={"term": "karambit", "max_price": 750})
    with SessionLocal.begin() as s:
        check_alerts(s)

    # Primeira tentativa: Telegram e Discord fora do ar -> nada é marcado como enviado
    _, down = recorder(status=500)
    with SessionLocal.begin() as s:
        assert notify.notify_upcoming_events(s, down) == 0
        assert notify.notify_alert_hits(s, down) == 0

    calls, http = recorder()
    with SessionLocal.begin() as s:
        assert notify.notify_upcoming_events(s, http) == 1
        assert notify.notify_alert_hits(s, http) == 1
    with SessionLocal.begin() as s:
        assert notify.notify_upcoming_events(s, http) == 0
        assert notify.notify_alert_hits(s, http) == 0
    assert len(calls) == 4  # 2 mensagens x 2 canais
