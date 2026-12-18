import json
from pathlib import Path

import httpx

from app.collectors import news, skins, steam

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str):
    return json.loads((FIXTURES / name).read_text())


def test_steam_specials_dedupes_and_skips_full_price():
    specials = steam.parse_specials(load("featured.json"))
    assert [g["id"] for g in specials] == [1091500]


def test_steam_match_genre_uses_wanted_list():
    details = load("appdetails.json")["1091500"]["data"]
    assert steam.match_genre(details, ["RPG"]) == "rpg"
    assert steam.match_genre(details, ["Strategy"]) is None
    assert steam.match_genre(details, []) == "action"


def test_steam_collect_end_to_end(monkeypatch):
    monkeypatch.setattr(steam.settings, "steam_genres", "RPG")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("featuredcategories"):
            return httpx.Response(200, json=load("featured.json"))
        return httpx.Response(200, json=load("appdetails.json"))

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        items = steam.collect(client, pause_seconds=0)
    assert len(items) == 1
    item = items[0]
    assert (item.category, item.price, item.discount_percent) == ("rpg", 79.99, 60)
    assert item.url == "https://store.steampowered.com/app/1091500"


def test_skins_keeps_only_cheap_knives_sorted():
    items = skins.parse_items(load("skinport.json"), max_price=800, currency="BRL")
    assert [i.title for i in items] == [
        "★ Gut Knife | Rust Coat (Battle-Scarred) (Phase 1)",
        "★ Navaja Knife | Safari Mesh (Field-Tested)",
    ]
    assert items[0].price == 380.0
    assert all(i.category == "faca" for i in items)


def test_skins_sends_brotli_header():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["encoding"] = request.headers.get("accept-encoding")
        return httpx.Response(200, json=load("skinport.json"))

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert len(skins.collect(client)) == 2
    assert seen["encoding"] == "br"


def test_news_parses_feed_and_skips_entries_without_link():
    items = news.parse_feed((FIXTURES / "feed.xml").read_bytes(), "devops")
    assert len(items) == 1
    assert items[0].title == "Kubernetes 1.36 lançado"
    assert items[0].external_id == "news:k8s-136"
    assert items[0].published_at.year == 2026


def test_news_collect_survives_broken_feed(monkeypatch):
    monkeypatch.setattr(news, "FEEDS", {"devops": ["https://ok.test/feed", "https://down.test/feed"]})

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "down.test":
            return httpx.Response(503)
        return httpx.Response(200, content=(FIXTURES / "feed.xml").read_bytes())

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert len(news.collect(client)) == 1
