from datetime import datetime, timedelta, timezone

import pytest

from app.alerts import matches
from app.db import Alert, Item


def item(title="★ Karambit | Safari Mesh (Field-Tested)", price=700, source="skins"):
    return Item(title=title, price=price, source=source)


def test_matches_all_words_case_insensitive():
    assert matches(Alert(term="karambit safari", max_price=800), item())
    assert not matches(Alert(term="karambit doppler", max_price=800), item())


def test_matches_respects_price_and_source():
    assert not matches(Alert(term="karambit", max_price=600), item())
    assert not matches(Alert(term="karambit", max_price=800, source="steam"), item())
    assert not matches(Alert(term="karambit", max_price=800), item(price=None))


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from sqlalchemy import text

    from app.db import engine
    from app.main import app

    with TestClient(app) as c:
        with engine.begin() as conn:
            conn.execute(text("TRUNCATE items, price_history, alerts, alert_hits RESTART IDENTITY CASCADE"))
        yield c


@pytest.mark.db
def test_feed_filters_and_alert_flow(client):
    from app.alerts import check_alerts
    from app.collectors import CollectedItem
    from app.db import Item, SessionLocal
    from app.store import save

    save([
        CollectedItem("skins", "faca", "s:1", "★ Karambit | Safari Mesh", "u1", price=700),
        CollectedItem("skins", "faca", "s:2", "★ Gut Knife | Rust Coat", "u2", price=380),
        CollectedItem("steam", "rpg", "g:1", "Elden Ring", "u3", price=99.9, discount_percent=50),
        CollectedItem("news", "f1", "n:1", "GP do Brasil", "u4"),
    ])
    # Uma oferta vencida não aparece no feed nem dispara alerta
    with SessionLocal.begin() as s:
        s.add(Item(source="steam", category="rpg", external_id="g:old", title="Elden Ring DLC", url="u",
                   price=10, collected_at=datetime.now(timezone.utc) - timedelta(days=3)))

    skins = client.get("/items", params={"source": "skins"}).json()
    assert [i["title"] for i in skins] == ["★ Gut Knife | Rust Coat", "★ Karambit | Safari Mesh"]
    assert len(client.get("/items", params={"q": "elden"}).json()) == 1
    assert len(client.get("/items", params={"max_price": 400}).json()) == 2  # faca de 380 e jogo de 99,90
    cats = {(c["source"], c["category"]): c["count"] for c in client.get("/categories").json()}
    assert cats == {("news", "f1"): 1, ("skins", "faca"): 2, ("steam", "rpg"): 1}

    assert client.post("/alerts", json={"term": "karambit", "max_price": 750, "source": "skins"}).status_code == 201
    assert client.post("/alerts", json={"term": "elden", "max_price": 50}).status_code == 201
    assert client.post("/alerts", json={"term": "x", "max_price": 10}).status_code == 422

    with SessionLocal.begin() as s:
        assert check_alerts(s) == 1
    with SessionLocal.begin() as s:
        assert check_alerts(s) == 0  # não dispara de novo para o mesmo item

    hits = client.get("/alerts/hits").json()
    assert hits[0]["item"]["title"] == "★ Karambit | Safari Mesh" and hits[0]["seen"] is False
    assert client.post("/alerts/hits/seen").status_code == 204
    assert client.get("/alerts/hits").json()[0]["seen"] is True

    alert_id = hits[0]["alert"]["id"]
    assert client.delete(f"/alerts/{alert_id}").status_code == 204
    assert client.get("/alerts/hits").json() == []


@pytest.mark.db
def test_price_history_records_only_changes(client):
    from app.collectors import CollectedItem
    from app.store import save

    knife = CollectedItem("skins", "faca", "s:hist", "★ Bayonet | Night", "u", price=900)
    save([knife])
    save([knife])  # mesmo preço: não grava de novo
    knife.price = 850
    save([knife])
    save([CollectedItem("news", "f1", "n:hist", "Notícia", "u")])  # sem preço: sem histórico

    item_id = client.get("/items", params={"q": "bayonet"}).json()[0]["id"]
    history = client.get(f"/items/{item_id}/history").json()
    assert [p["price"] for p in history["points"]] == [900.0, 850.0]
    assert history["item"]["title"] == "★ Bayonet | Night"
    assert client.get("/items/999999/history").status_code == 404
