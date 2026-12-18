from dataclasses import dataclass
from datetime import datetime


@dataclass
class CollectedItem:
    source: str
    category: str
    external_id: str
    title: str
    url: str
    price: float | None = None
    discount_percent: int | None = None
    published_at: datetime | None = None


@dataclass
class CollectedEvent:
    """Um compromisso da agenda: corrida, luta ou partida."""

    sport: str  # f1, ufc, futebol, cs
    external_id: str
    title: str
    starts_at: datetime
    details: str | None = None  # ex: "Classificação", "Card principal"
    url: str | None = None
