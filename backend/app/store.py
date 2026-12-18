from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on, insert

from app.collectors import CollectedEvent, CollectedItem
from app.db import Event, Item, PriceHistory, SessionLocal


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
    ).returning(Item.id, Item.price)
    with SessionLocal.begin() as session:
        saved = session.execute(stmt).all()
        record_prices(session, saved)
    return len(rows)


def record_prices(session, saved: list) -> None:
    """Grava um ponto no histórico só quando o preço muda, para o gráfico não ficar cheio de pontos repetidos."""
    priced = {item_id: price for item_id, price in saved if price is not None}
    if not priced:
        return
    latest = (
        select(PriceHistory.item_id, PriceHistory.price)
        .ext(distinct_on(PriceHistory.item_id))
        .where(PriceHistory.item_id.in_(priced))
        .order_by(PriceHistory.item_id, PriceHistory.recorded_at.desc(), PriceHistory.id.desc())
    )
    last = dict(session.execute(latest).all())
    for item_id, price in priced.items():
        if last.get(item_id) != price:
            session.add(PriceHistory(item_id=item_id, price=price))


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
