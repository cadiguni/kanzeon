"""Notificações no Telegram e no Discord.

Telegram: crie um bot com o @BotFather e use o token dele e o ID do seu chat.
Discord: crie um webhook no canal (Editar canal > Integrações > Webhooks).
"""

import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Alert, AlertHit, Event, Item, SentNotification

log = logging.getLogger(__name__)

SPORT_LABEL = {"f1": "F1", "ufc": "UFC", "futebol": "Futebol", "cs": "CS"}


def channels() -> list[str]:
    active = []
    if settings.telegram_bot_token and settings.telegram_chat_id:
        active.append("telegram")
    if settings.discord_webhook_url:
        active.append("discord")
    return active


def send(client: httpx.Client, text: str) -> list[str]:
    """Manda o texto para todos os canais configurados e devolve os que deram certo."""
    sent = []
    for channel in channels():
        try:
            if channel == "telegram":
                resp = client.post(
                    f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
                    json={"chat_id": settings.telegram_chat_id, "text": text, "disable_web_page_preview": True},
                )
            else:
                resp = client.post(settings.discord_webhook_url, json={"content": text})
            resp.raise_for_status()
            sent.append(channel)
        except httpx.HTTPError as exc:
            # Não loga a exceção inteira: a URL do Telegram contém o token
            log.warning("Falha ao enviar para %s: %s", channel, type(exc).__name__)
    return sent


def _claim(session: Session, key: str) -> bool:
    """Marca a chave como enviada. Devolve False se ela já tinha sido enviada antes."""
    inserted = session.scalar(
        insert(SentNotification).values(key=key).on_conflict_do_nothing(index_elements=["key"]).returning(SentNotification.id)
    )
    return inserted is not None


def _money(value) -> str:
    return f"R$ {float(value):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_hit(alert: Alert, item: Item, price) -> str:
    return f"🔔 {item.title} por {_money(price)} (alerta \"{alert.term}\" até {_money(alert.max_price)})\n{item.url}"


def format_event(event: Event, tz: ZoneInfo) -> str:
    when = event.starts_at.astimezone(tz).strftime("%H:%M")
    sport = SPORT_LABEL.get(event.sport, event.sport)
    details = f" ({event.details})" if event.details else ""
    return f"⏰ {sport}: {event.title}{details} começa às {when}"


def _deliver(session: Session, client: httpx.Client, key: str, text: str) -> bool:
    # Reserva a chave antes de enviar; se o envio falhar em todos os canais, desfaz para tentar de novo
    with session.begin_nested() as savepoint:
        if not _claim(session, key):
            return False
        if not send(client, text):
            savepoint.rollback()
            return False
    return True


def notify_alert_hits(session: Session, client: httpx.Client) -> int:
    """Avisa os disparos de alerta das últimas 24 h que ainda não foram avisados."""
    if not channels():
        return 0
    since = datetime.now(timezone.utc) - timedelta(days=1)
    rows = session.execute(
        select(AlertHit, Alert, Item)
        .join(Alert, AlertHit.alert_id == Alert.id)
        .join(Item, AlertHit.item_id == Item.id)
        .where(AlertHit.created_at >= since)
        .order_by(AlertHit.created_at)
    ).all()
    return sum(_deliver(session, client, f"hit:{hit.id}", format_hit(alert, item, hit.price)) for hit, alert, item in rows)


def notify_upcoming_events(session: Session, client: httpx.Client) -> int:
    """Avisa os compromissos que começam nos próximos `event_reminder_minutes`."""
    if not channels() or settings.event_reminder_minutes <= 0:
        return 0
    now = datetime.now(timezone.utc)
    events = session.scalars(
        select(Event)
        .where(Event.starts_at > now, Event.starts_at <= now + timedelta(minutes=settings.event_reminder_minutes))
        .order_by(Event.starts_at)
    ).all()
    tz = ZoneInfo(settings.timezone)
    # A chave inclui o horário: se o evento for remarcado, o aviso sai de novo
    return sum(
        _deliver(session, client, f"event:{e.id}:{e.starts_at.isoformat()}", format_event(e, tz)) for e in events
    )
