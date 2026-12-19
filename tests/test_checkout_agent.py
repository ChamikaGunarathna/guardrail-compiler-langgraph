import pytest

import agents.checkout_agent as checkout
from tests.agent_helpers import FakeGuardrails, result, script_input


@pytest.fixture
def run_agent(monkeypatch):
    def run(answers, guardrail_result="ALLOW", purchase=(True, None), cart=None):
        monkeypatch.setattr(checkout.ui, "render_checkout_screen", lambda state: None)
        monkeypatch.setattr(checkout, "guardrails", FakeGuardrails(result(guardrail_result)))
        purchases = []

        def fake_purchase(items):
            purchases.append(dict(items))
            return purchase

        monkeypatch.setattr(checkout, "purchase_cart", fake_purchase)
        script_input(monkeypatch, *answers)

        state = {"customer_id": "u001", "cart": dict(cart if cart is not None else {"A101": 2})}
        return checkout.CheckoutAgent().run(state), purchases

    return run


def test_confirmed_purchase_takes_stock_and_moves_to_cleanup(run_agent):
    state, purchases = run_agent(["y", ""])
    assert purchases == [{"A101": 2}]
    assert state["next_action"] == "cleanup"


def test_cancelled_purchase_takes_no_stock(run_agent):
    state, purchases = run_agent(["n", ""])
    assert purchases == []
    assert state["next_action"] == "cleanup"


def test_short_stock_sends_the_customer_back_to_the_cart(run_agent):
    state, _ = run_agent(["y", ""], purchase=(False, "A101"))
    assert state["next_action"] == "view_cart"
    assert state["cart"] == {"A101": 2}  # cart is kept so it can be corrected


def test_blocked_checkout_returns_to_the_cart_without_buying(run_agent):
    state, purchases = run_agent([""], guardrail_result="BLOCK")
    assert state["next_action"] == "view_cart"
    assert purchases == []


def test_declining_the_extra_confirmation_returns_to_the_cart(run_agent):
    state, purchases = run_agent(["n"], guardrail_result="REQUIRE_CONFIRMATION")
    assert state["next_action"] == "view_cart"
    assert purchases == []
