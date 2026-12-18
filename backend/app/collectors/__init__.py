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
