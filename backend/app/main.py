from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select, update

from app.alerts import FRESH_WINDOW
from app.config import settings
from app.db import Alert, AlertHit, Event, Item, PriceHistory, SessionLocal, init_db

# Fontes com preço: só mostramos o que foi visto na última coleta recente
PRICED_SOURCES = ("steam", "skins")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="kanzeon", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()], allow_methods=["*"], allow_headers=["*"])


def item_dict(i: Item) -> dict:
    return {
        "id": i.id,
        "source": i.source,
        "category": i.category,
        "title": i.title,
        "url": i.url,
        "price": float(i.price) if i.price is not None else None,
        "discount_percent": i.discount_percent,
        "published_at": i.published_at,
        "collected_at": i.collected_at,
    }


def fresh_filter():
    since = datetime.now(timezone.utc) - FRESH_WINDOW
    return or_(Item.source.not_in(PRICED_SOURCES), Item.collected_at >= since)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/settings")
def get_settings() -> dict:
    """Configurações que a tela precisa mostrar."""
    from app.notify import channels

    return {"favorite_team": settings.favorite_team.strip() or None, "notification_channels": channels()}


@app.post("/notifications/test")
def test_notification() -> dict:
    """Manda uma mensagem de teste para conferir a configuração dos canais."""
    import httpx

    from app.notify import channels, send

    if not channels():
        raise HTTPException(400, "Nenhum canal configurado no .env")
    with httpx.Client(timeout=10) as client:
        sent = send(client, "✅ kanzeon conectado")
    return {"configured": channels(), "sent": sent}


@app.get("/items")
def list_items(
    source: str | None = None,
    category: str | None = None,
    q: str | None = None,
    max_price: float | None = None,
    limit: int = Query(default=100, le=500),
) -> list[dict]:
    query = select(Item).where(fresh_filter())
    if source:
        query = query.where(Item.source == source)
    if category:
        query = query.where(Item.category == category)
    if q:
        for word in q.split():
            query = query.where(Item.title.ilike(f"%{word}%"))
    if max_price is not None:
        query = query.where(Item.price <= max_price)
    # Notícias por data; ofertas e skins pelo menor preço
    if source in PRICED_SOURCES:
        query = query.order_by(Item.price.asc())
    else:
        query = query.order_by(func.coalesce(Item.published_at, Item.collected_at).desc())
    with SessionLocal() as session:
        return [item_dict(i) for i in session.scalars(query.limit(limit))]


@app.get("/items/{item_id}/history")
def item_history(item_id: int) -> dict:
    """Preços já vistos para um item, do mais antigo ao mais novo."""
    with SessionLocal() as session:
        item = session.get(Item, item_id)
        if not item:
            raise HTTPException(404, "Item não encontrado")
        points = session.scalars(
            select(PriceHistory).where(PriceHistory.item_id == item_id).order_by(PriceHistory.recorded_at, PriceHistory.id)
        )
        return {
            "item": item_dict(item),
            "points": [{"price": float(p.price), "recorded_at": p.recorded_at} for p in points],
        }


@app.get("/events")
def list_events(sport: str | None = None, days: int = Query(default=30, ge=1, le=365)) -> list[dict]:
    """Próximos compromissos. Mantém por 3 horas o que já começou, para ver o que está rolando."""
    now = datetime.now(timezone.utc)
    query = (
        select(Event)
        .where(Event.starts_at >= now - timedelta(hours=3), Event.starts_at <= now + timedelta(days=days))
        .order_by(Event.starts_at)
    )
    if sport:
        query = query.where(Event.sport == sport)
    with SessionLocal() as session:
        return [
            {
                "id": e.id,
                "sport": e.sport,
                "title": e.title,
                "details": e.details,
                "url": e.url,
                "starts_at": e.starts_at,
            }
            for e in session.scalars(query)
        ]


@app.get("/categories")
def list_categories() -> list[dict]:
    query = (
        select(Item.source, Item.category, func.count())
        .where(fresh_filter())
        .group_by(Item.source, Item.category)
        .order_by(Item.source, Item.category)
    )
    with SessionLocal() as session:
        return [{"source": s, "category": c, "count": n} for s, c, n in session.execute(query)]


class AlertIn(BaseModel):
    term: str = Field(min_length=2, max_length=200)
    max_price: float = Field(gt=0)
    source: str | None = Field(default=None, pattern="^(steam|skins)$")


def alert_dict(a: Alert) -> dict:
    return {"id": a.id, "term": a.term, "max_price": float(a.max_price), "source": a.source, "active": a.active}


@app.get("/alerts")
def list_alerts() -> list[dict]:
    with SessionLocal() as session:
        return [alert_dict(a) for a in session.scalars(select(Alert).order_by(Alert.id))]


@app.post("/alerts", status_code=201)
def create_alert(body: AlertIn) -> dict:
    with SessionLocal.begin() as session:
        alert = Alert(term=body.term.strip(), max_price=body.max_price, source=body.source)
        session.add(alert)
        session.flush()
        return alert_dict(alert)


@app.delete("/alerts/{alert_id}", status_code=204)
def delete_alert(alert_id: int) -> None:
    with SessionLocal.begin() as session:
        alert = session.get(Alert, alert_id)
        if not alert:
            raise HTTPException(404, "Alerta não encontrado")
        session.delete(alert)


@app.get("/alerts/hits")
def list_hits(limit: int = Query(default=50, le=200)) -> list[dict]:
    query = (
        select(AlertHit, Alert, Item)
        .join(Alert, AlertHit.alert_id == Alert.id)
        .join(Item, AlertHit.item_id == Item.id)
        .order_by(AlertHit.created_at.desc())
        .limit(limit)
    )
    with SessionLocal() as session:
        return [
            {
                "id": hit.id,
                "seen": hit.seen,
                "price": float(hit.price),
                "created_at": hit.created_at,
                "alert": alert_dict(alert),
                "item": item_dict(item),
            }
            for hit, alert, item in session.execute(query)
        ]


@app.post("/alerts/hits/seen", status_code=204)
def mark_hits_seen() -> None:
    with SessionLocal.begin() as session:
        session.execute(update(AlertHit).where(AlertHit.seen.is_(False)).values(seen=True))
