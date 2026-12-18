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


def test_news_long_ids_are_hashed_and_fit_the_column():
    long_id = "CBMi" + "x" * 400
    feed = (
        '<?xml version="1.0"?><rss version="2.0"><channel><title>t</title>'
        f'<item><title>{"T" * 700}</title><link>https://news.google.com/rss/articles/{long_id}</link>'
        f"<guid>{long_id}</guid></item></channel></rss>"
    ).encode()
    [item] = news.parse_feed(feed, "meu-time")
    assert item.external_id.startswith("news:sha1:")
    assert len(item.external_id) <= 255
    assert item.external_id == news.parse_feed(feed, "meu-time")[0].external_id
    assert len(item.title) == 500
    assert news.external_id("k8s-136") == "news:k8s-136"


def test_ufc_also_comes_from_google_news(monkeypatch):
    monkeypatch.setattr(news.settings, "favorite_team", "")
    urls = news.feeds_to_collect()["ufc"]
    assert any(u.startswith("https://news.google.com/rss/search?q=UFC") for u in urls)
    assert news.FEEDS["ufc"] == ["https://www.mmafighting.com/rss/index.xml"]


def test_news_collect_survives_broken_feed(monkeypatch):
    monkeypatch.setattr(news, "FEEDS", {"devops": ["https://ok.test/feed", "https://down.test/feed"]})
    monkeypatch.setattr(news, "GOOGLE_NEWS_SEARCHES", {})
    monkeypatch.setattr(news.settings, "favorite_team", "")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "down.test":
            return httpx.Response(503)
        return httpx.Response(200, content=(FIXTURES / "feed.xml").read_bytes())

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert len(news.collect(client)) == 1


def test_team_feed_is_added_with_its_own_category(monkeypatch):
    monkeypatch.setattr(news, "FEEDS", {})
    monkeypatch.setattr(news, "GOOGLE_NEWS_SEARCHES", {})
    monkeypatch.setattr(news.settings, "favorite_team", "Grêmio")
    feeds = news.feeds_to_collect()
    assert list(feeds) == ["meu-time"]
    assert feeds["meu-time"][0].startswith("https://news.google.com/rss/search?q=%22Gr%C3%AAmio%22+futebol")

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.host)
        return httpx.Response(200, content=(FIXTURES / "feed.xml").read_bytes())

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        items = news.collect(client)
    assert seen == ["news.google.com"]
    assert [i.category for i in items] == ["meu-time"]


def test_team_feed_can_be_turned_off(monkeypatch):
    monkeypatch.setattr(news.settings, "favorite_team", " ")
    assert "meu-time" not in news.feeds_to_collect()


def test_cs_news_about_brazilian_teams_get_highlighted():
    from app.collectors import CollectedItem

    def news_item(title):
        return CollectedItem("news", "cs", title, title, "u")

    items = news.highlight_cs(
        [
            news_item("FURIA win the Major in a historic run"),
            news_item("paiN sign new AWPer"),
            news_item("Painful loss for Vitality"),
            news_item("NAVI announce roster change"),
        ],
        ["FURIA", "paiN"],
    )
    assert [i.category for i in items] == ["cs-br", "cs-br", "cs", "cs"]
