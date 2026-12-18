from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert

from app.collectors import CollectedEvent, CollectedItem
from app.db import Event, Item, SessionLocal


def save(items: list[CollectedItem]) -> int:
    """Insere novos itens e atualiza preço/desconto dos que já existem."""
    if not items:
        return 0
    rows = {i.external_id: i.__dict__ for i in items}  # sem duplicados no mesmo lote
    stmt = insert(Item).values(list(rows.values()))
    stmt = stmt.on_conflict_do_update(
        index_elements=[Item.external_id],
        set_={
            "title": stmt.excluded.title,
            "price": stmt.excluded.price,
            "discount_percent": stmt.excluded.discount_percent,
            "collected_at": func.now(),
        },
    )
    with SessionLocal.begin() as session:
        session.execute(stmt)
    return len(rows)


def save_events(events: list[CollectedEvent]) -> int:
    """Insere novos compromissos e atualiza horário/título dos que mudaram."""
    if not events:
        return 0
    rows = {e.external_id: e.__dict__ for e in events}
    stmt = insert(Event).values(list(rows.values()))
    stmt = stmt.on_conflict_do_update(
        index_elements=[Event.external_id],
        set_={
            "title": stmt.excluded.title,
            "details": stmt.excluded.details,
            "url": stmt.excluded.url,
            "starts_at": stmt.excluded.starts_at,
            "collected_at": func.now(),
        },
    )
    with SessionLocal.begin() as session:
        session.execute(stmt)
    return len(rows)
