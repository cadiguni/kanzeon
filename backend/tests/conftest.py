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
