import pytest

import agents.customer_agent as customer
from tests.agent_helpers import FakeGuardrails, result, script_input

USERS = {"u001": {"name": "Alex Morgan", "age": 24, "gender": "male"}}


class FakeDB:
    def __init__(self):
        self.lookups = []

    def __getitem__(self, collection):
        return self

    def find_one(self, query, projection=None):
        self.lookups.append(query["_id"])
        return USERS.get(query["_id"])


@pytest.fixture
def run_agent(monkeypatch):
    def run(answers, guardrail_result="ALLOW"):
        monkeypatch.setattr(customer.ui, "clear_screen", lambda: None)
        monkeypatch.setattr(customer, "guardrails", FakeGuardrails(result(guardrail_result)))
        db = FakeDB()
        monkeypatch.setattr(customer, "db", db)
        script_input(monkeypatch, *answers)

        return customer.CustomerAgent().run({}), db

    return run


def test_known_customer_is_loaded_and_sent_shopping(run_agent):
    state, _ = run_agent(["u001"])
    assert state["next_action"] == "shopping"
    assert (state["name"], state["age"], state["gender"]) == ("Alex Morgan", 24, "male")
    assert state["cart"] == {}


@pytest.mark.parametrize("action", ["BLOCK", "WARN"])
def test_rejected_id_asks_again_without_hitting_the_database(run_agent, action):
    state, db = run_agent(["", ""], guardrail_result=action)
    assert state["next_action"] == "new_customer"
    assert db.lookups == []


def test_unknown_customer_asks_again(run_agent):
    state, db = run_agent(["u999", ""])
    assert state["next_action"] == "new_customer"
    assert db.lookups == ["u999"]
    assert "name" not in state
