import os

import pytest

# Testes marcados com "db" precisam de um Postgres (TEST_DATABASE_URL)
TEST_DB = os.environ.get("TEST_DATABASE_URL")
if TEST_DB:
    os.environ["DATABASE_URL"] = TEST_DB


def pytest_collection_modifyitems(config, items):
    if TEST_DB:
        return
    skip = pytest.mark.skip(reason="defina TEST_DATABASE_URL para rodar testes com banco")
    for item in items:
        if "db" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from sqlalchemy import text

    from app.db import engine
    from app.main import app

    with TestClient(app) as c:
        with engine.begin() as conn:
            conn.execute(text("TRUNCATE items, price_history, events, alerts, alert_hits, sent_notifications RESTART IDENTITY CASCADE"))
        yield c
