"""
Integration tests: a real MongoDB, the real committed guardrails and the real seed data.

Only the LLM is absent: the compiled guardrails in guardrail_engine/compiled/ are
used as they are, so no API key is needed. The tests skip themselves when MongoDB
is not reachable (start it with `docker compose up -d`).

WARNING: every test re-seeds the `shopping_network` database (exactly what launching
the app does), so point DB_HOST/DB_PORT at a throwaway MongoDB.
"""
import json
from pathlib import Path

import pytest
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from core.config import Config
from database.seed_mongo import create_database

SEED_DIR = Path(__file__).resolve().parents[2] / "database"


@pytest.fixture(scope="session")
def mongo():
    client = MongoClient(Config.DB_URI, serverSelectionTimeoutMS=2000)
    try:
        client.admin.command("ping")
    except PyMongoError:
        client.close()
        pytest.skip(f"MongoDB is not reachable at {Config.DB_URI} (run `docker compose up -d`)")
    yield client
    client.close()


@pytest.fixture(autouse=True)
def db(mongo):
    """A freshly seeded shopping_network database for every test."""
    create_database()
    return mongo["shopping_network"]


@pytest.fixture(scope="session")
def users():
    """The seed customers by id, so test states can't drift from the seed data."""
    return {u["_id"]: u for u in json.loads((SEED_DIR / "users.json").read_text())}


@pytest.fixture
def make_state(users):
    """Build the shared workflow state for a seed customer."""

    def build(customer_id, cart=None, next_action="shopping"):
        state = {"customer_id": customer_id, "cart": dict(cart or {}), "next_action": next_action}
        user = users.get(customer_id)
        if user:
            state.update(name=user["name"], age=user["age"], gender=user["gender"])
        return state

    return build


@pytest.fixture
def quiet_ui(monkeypatch):
    """No terminal: skip the `clear` call the screens make."""
    monkeypatch.setattr("interactive_ui.ui.clear_screen", lambda: None)
