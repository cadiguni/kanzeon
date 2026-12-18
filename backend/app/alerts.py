"""Alertas de preço: depois de cada coleta, procura itens que bateram em algum alerta."""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import Alert, AlertHit, Item

log = logging.getLogger(__name__)

# Ofertas e preços vistos há mais tempo que isso são considerados vencidos
FRESH_WINDOW = timedelta(days=1)


def matches(alert: Alert, item: Item) -> bool:
    """O item bate no alerta se tiver todas as palavras do termo, for da fonte certa e estiver no preço."""
    if item.price is None or float(item.price) > float(alert.max_price):
        return False
    if alert.source and item.source != alert.source:
        return False
    title = item.title.lower()
    return all(word in title for word in alert.term.lower().split())


def check_alerts(session: Session) -> int:
    """Grava os novos disparos e devolve quantos foram."""
    since = datetime.now(timezone.utc) - FRESH_WINDOW
    alerts = session.scalars(select(Alert).where(Alert.active)).all()
    if not alerts:
        return 0
    items = session.scalars(
        select(Item).where(Item.price.is_not(None), Item.collected_at >= since)
    ).all()
    new_hits = 0
    for alert in alerts:
        for item in items:
            if not matches(alert, item):
                continue
            inserted = session.scalar(
                insert(AlertHit)
                .values(alert_id=alert.id, item_id=item.id, price=item.price)
                .on_conflict_do_nothing(index_elements=["alert_id", "item_id"])
                .returning(AlertHit.id)
            )
            if inserted is not None:
                new_hits += 1
                log.info("Alerta '%s': %s por %s", alert.term, item.title, item.price)
    return new_hits
