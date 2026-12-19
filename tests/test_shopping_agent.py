import pytest

import agents.shopping_agent as shopping
from tests.agent_helpers import FakeGuardrails, result, script_input

INVENTORY = {
    "A101": {"name": "Classic Watch", "price": 120.0, "stock": 5, "min_age": 18, "gender": "male"},
    "C301": {"name": "Toy Car", "price": 15.0, "stock": 12, "min_age": 0, "gender": "male"},
}


@pytest.fixture
def run_agent(monkeypatch):
    def run(answers, results=(), cart=None):
        monkeypatch.setattr(shopping.ui, "render_inventory_screen", lambda state: None)
        monkeypatch.setattr(shopping, "get_inventory", lambda: INVENTORY)
        guardrails = FakeGuardrails(*results)
        monkeypatch.setattr(shopping, "guardrails", guardrails)
        script_input(monkeypatch, *answers)

        state = {"customer_id": "u001", "cart": dict(cart or {})}
        return shopping.ShoppingAgent().run(state), guardrails

    return run


def test_view_cart_routes_without_checking_guardrails(run_agent):
    state, guardrails = run_agent(["v"])
    assert state["next_action"] == "view_cart"
    assert guardrails.checked == []


def test_checkout_blocked_by_guardrails_stays_in_shopping(run_agent):
    state, _ = run_agent(["c", ""], results=[result("BLOCK")])
    assert state["next_action"] == "shopping"


def test_checkout_allowed_routes_to_checkout(run_agent):
    state, _ = run_agent(["c"], results=[result("ALLOW")])
    assert state["next_action"] == "checkout"


@pytest.mark.parametrize("bad_quantity", ["abc", "", "1.5", "0", "-3"])
def test_bad_quantities_are_rejected_before_touching_the_cart(run_agent, bad_quantity):
    state, guardrails = run_agent(["a101", bad_quantity, ""], cart={"A101": 1})

    assert state["cart"] == {"A101": 1}
    assert state["next_action"] == "shopping"
    assert guardrails.checked == []  # the guardrails were never asked


def test_allowed_add_puts_the_item_in_the_cart(run_agent):
    state, _ = run_agent(["a101", "3", ""], results=[result("ALLOW")])
    assert state["cart"] == {"A101": 3}
    assert state["next_action"] == "shopping"


def test_adding_again_accumulates(run_agent):
    state, _ = run_agent(["a101", "2", ""], results=[result("ALLOW")], cart={"A101": 1})
    assert state["cart"] == {"A101": 3}


def test_blocked_add_is_rolled_back(run_agent):
    state, _ = run_agent(["a101", "4", ""], results=[result("BLOCK")], cart={"A101": 2})
    assert state["cart"] == {"A101": 2}


def test_blocked_first_add_leaves_no_zero_quantity_entry(run_agent):
    state, _ = run_agent(["a101", "4", ""], results=[result("BLOCK")])
    assert state["cart"] == {}


def test_declined_confirmation_removes_the_quantity(run_agent):
    # regression: declining used to add the quantity a second time
    state, _ = run_agent(["a101", "6", "n"], results=[result("REQUIRE_CONFIRMATION")], cart={"A101": 1})
    assert state["cart"] == {"A101": 1}


def test_accepted_confirmation_keeps_the_quantity(run_agent):
    state, _ = run_agent(["a101", "6", "y", ""], results=[result("REQUIRE_CONFIRMATION")], cart={"A101": 1})
    assert state["cart"] == {"A101": 7}


def test_warn_does_not_undo_the_add(run_agent):
    state, _ = run_agent(["a101", "1", "", ""], results=[result("WARN")])
    assert state["cart"] == {"A101": 1}


def test_unknown_item_the_guardrails_let_through_is_rolled_back(run_agent):
    state, _ = run_agent(["zzz", "1", ""], results=[result("ALLOW")], cart={"A101": 1})
    assert state["cart"] == {"A101": 1}
