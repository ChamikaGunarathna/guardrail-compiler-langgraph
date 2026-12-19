"""
The agents and the whole LangGraph workflow, driven through scripted keyboard input,
with the real guardrails and a real MongoDB behind them.
"""
import pytest

import agents.checkout_agent as checkout
import agents.shopping_agent as shopping
from graph_builder.builder import ConfigGraphBuilder
from tests.agent_helpers import script_input

pytestmark = pytest.mark.integration


def stock_of(db, code):
    return db.items.find_one({"_id": code})["stock"]


def test_adding_to_the_cart_does_not_touch_stock(db, make_state, quiet_ui, monkeypatch):
    script_input(monkeypatch, "a101", "3", "")

    state = shopping.ShoppingAgent().run(make_state("u001"))

    assert state["cart"] == {"A101": 3}
    assert stock_of(db, "A101") == 5


def test_a_restricted_item_is_refused_and_the_cart_is_unchanged(make_state, quiet_ui, monkeypatch):
    script_input(monkeypatch, "b201", "1", "")  # a handbag, for a male customer

    state = shopping.ShoppingAgent().run(make_state("u001", {"A101": 1}))

    assert state["cart"] == {"A101": 1}


def test_confirming_a_purchase_takes_the_stock(db, make_state, quiet_ui, monkeypatch):
    script_input(monkeypatch, "y", "")

    state = checkout.CheckoutAgent().run(make_state("u001", {"A101": 3}, "checkout"))

    assert state["next_action"] == "cleanup"
    assert stock_of(db, "A101") == 2


def test_cancelling_a_purchase_leaves_stock_alone(db, make_state, quiet_ui, monkeypatch):
    script_input(monkeypatch, "n", "")

    state = checkout.CheckoutAgent().run(make_state("u001", {"A101": 3}, "checkout"))

    assert state["next_action"] == "cleanup"
    assert stock_of(db, "A101") == 5


def test_stock_sold_elsewhere_meanwhile_stops_the_purchase(db, make_state, quiet_ui, monkeypatch):
    state = make_state("u001", {"A101": 3}, "checkout")
    db.items.update_one({"_id": "A101"}, {"$set": {"stock": 1}})  # someone else bought it
    script_input(monkeypatch, "y", "")

    state = checkout.CheckoutAgent().run(state)

    assert state["next_action"] == "view_cart"
    assert state["cart"] == {"A101": 3}
    assert stock_of(db, "A101") == 1


class EndOfInput(Exception):
    """Raised when the scripted keyboard input runs out, which ends the endless workflow loop."""


def test_full_session_through_the_langgraph_workflow(db, quiet_ui, monkeypatch, capsys):
    answers = iter([
        "", "",                      # empty customer id, Enter
        "u999", "",                  # unknown customer, Enter
        "u001",                      # Alex Morgan
        "a101", "abc", "",           # quantity is not a number
        "a101", "3", "",             # added
        "a101", "4", "",             # more than is in stock
        "a102", "6", "n",            # more than 5: asked to confirm, declined
        "b201", "1", "",             # restricted to female customers
        "zzz", "1", "",              # no such item
        "v", "p", "y", "",           # view cart, pay, confirm, next customer
        "u002",                      # Emma Reed
        "d401", "2", "",             # a doll
        "v", "p", "n", "",           # view cart, pay, cancel, next customer
    ])

    def scripted_input(prompt=""):
        print(prompt, end="")  # a real terminal shows the prompt, and the warnings live in the prompts
        try:
            return next(answers)
        except StopIteration:
            raise EndOfInput

    monkeypatch.setattr("builtins.input", scripted_input)
    app = ConfigGraphBuilder("graph_builder/config.json").build()

    with pytest.raises(EndOfInput):
        app.invoke({})

    out = capsys.readouterr().out
    for message in [
        "Customer ID is empty or only whitespace",
        "Customer ID u999 does not exist in the database",
        "Quantity must be a positive whole number",
        "Added 3 x A101-Classic Watch",
        "Quantity for A101 exceeds available stock (5)",
        "Quantity for A102 exceeds 5 units",
        "Item B201 is restricted to female customers",
        "Item ZZZ does not exist",
        "Purchase successful",
        "Order cancelled",
    ]:
        assert message in out, message

    assert stock_of(db, "A101") == 2    # Alex bought 3
    assert stock_of(db, "A102") == 8    # declined, never bought
    assert stock_of(db, "D401") == 10   # Emma cancelled
