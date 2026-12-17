from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.db import Item, SessionLocal, init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="radar", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"])


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/items")
def list_items(source: str | None = None, category: str | None = None, limit: int = 50) -> list[dict]:
    query = select(Item).order_by(Item.collected_at.desc()).limit(limit)
    if source:
        query = query.where(Item.source == source)
    if category:
        query = query.where(Item.category == category)
    with SessionLocal() as session:
        return [
            {
                "id": i.id,
                "source": i.source,
                "category": i.category,
                "title": i.title,
                "url": i.url,
                "price": float(i.price) if i.price is not None else None,
                "discount_percent": i.discount_percent,
                "published_at": i.published_at,
            }
            for i in session.scalars(query)
        ]
