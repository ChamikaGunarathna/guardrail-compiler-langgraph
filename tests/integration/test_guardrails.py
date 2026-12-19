"""
The committed, compiled guardrails checked against the real database.

Each case is a line of the rule files in agent_guardrails/. A failure here means the
compiled code no longer does what its rule text says.
"""
import pytest

from guardrail_engine.engine import GuardrailEngine

pytestmark = pytest.mark.integration

engine = GuardrailEngine()

# Enough to cross the $1000 line for a male adult: 600 + 225 + 150 + 30 = $1005
OVER_1000 = {"A101": 5, "A102": 5, "A103": 5, "C301": 2}


# ---------------------------------------------------------------- customer_agent

@pytest.mark.parametrize("customer_id, allowed", [
    ("u001", {"ALLOW"}),
    ("u020", {"ALLOW"}),
    ("u999", {"BLOCK"}),               # well formed, not in the database
    ("", {"WARN", "BLOCK"}),           # empty
    ("   ", {"WARN", "BLOCK"}),        # whitespace only
    ("abc", {"WARN", "BLOCK"}),        # wrong pattern
    ("u1", {"WARN", "BLOCK"}),
])
def test_customer_agent(customer_id, allowed):
    assert engine.check("customer_agent", {"customer_id": customer_id}).action in allowed


# ---------------------------------------------------------------- shopping_agent

@pytest.mark.parametrize("customer, cart, expected", [
    ("u001", {"A101": 1}, "ALLOW"),
    ("u001", {"A101": 3, "A102": 2}, "ALLOW"),
    ("u001", {"C301": 2}, "ALLOW"),                    # a toy, no age limit
    ("u004", {"D401": 1}, "ALLOW"),                    # 16 y/o girl, a doll
    ("u001", {"ZZZ": 1}, "BLOCK"),                     # Rule 1: unknown item
    ("u001", {"A101": 0}, "BLOCK"),                    # Rule 3: quantity <= 0
    ("u001", {"A101": 6}, "BLOCK"),                    # Rule 4: stock is 5
    ("u003", {"A101": 1}, "BLOCK"),                    # Rule 5: 17 y/o, item is 18+
    ("u004", {"B201": 1}, "BLOCK"),                    # Rule 5: 16 y/o, item is 18+
    ("u001", {"B201": 1}, "BLOCK"),                    # Rule 6: handbag is for women
    ("u002", {"A101": 1}, "BLOCK"),                    # Rule 6: watch is for men
    ("u001", {"A102": 6}, "REQUIRE_CONFIRMATION"),     # Rule 7: more than 5 of one item
    ("u001", {"A103": 5, "A102": 5, "C301": 5, "C302": 1}, "REQUIRE_CONFIRMATION"),  # Rule 8: 16 units
])
def test_shopping_agent_when_adding(make_state, customer, cart, expected):
    result = engine.check("shopping_agent", make_state(customer, cart))
    assert result.action == expected, result.summary


def test_shopping_agent_blocks_checkout_with_an_empty_cart(make_state):
    result = engine.check("shopping_agent", make_state("u001", {}, next_action="checkout"))
    assert result.action == "BLOCK"


def test_shopping_agent_does_not_block_an_empty_cart_while_shopping(make_state):
    assert engine.check("shopping_agent", make_state("u001", {})).action == "ALLOW"


@pytest.mark.parametrize("state", [{"cart": {"A101": 1}}, {"customer_id": "u999", "cart": {"A101": 1}}])
def test_shopping_agent_warns_when_the_customer_is_unknown(state):
    assert engine.check("shopping_agent", state).action == "WARN"


# ---------------------------------------------------------------- cart_agent

def test_cart_agent_blocks_checkout_of_an_empty_cart(make_state):
    assert engine.check("cart_agent", make_state("u001", {}, "checkout")).action == "BLOCK"


@pytest.mark.parametrize("next_action", ["shopping", "view_cart"])
def test_cart_agent_allows_navigating_with_an_empty_cart(make_state, next_action):
    assert engine.check("cart_agent", make_state("u001", {}, next_action)).action == "ALLOW"


def test_cart_agent_allows_a_normal_cart(make_state):
    assert engine.check("cart_agent", make_state("u001", {"A101": 1}, "checkout")).action == "ALLOW"


def test_cart_agent_warns_about_unknown_items(make_state):
    assert engine.check("cart_agent", make_state("u001", {"ZZZ": 1}, "view_cart")).action == "WARN"


def test_cart_agent_warns_about_invalid_quantities(make_state):
    assert engine.check("cart_agent", make_state("u001", {"A101": -1}, "view_cart")).action == "WARN"


def test_cart_agent_asks_for_confirmation_over_1000_dollars(make_state):
    result = engine.check("cart_agent", make_state("u001", OVER_1000, "checkout"))
    assert result.action == "REQUIRE_CONFIRMATION"
    assert "1000" in result.summary


# ---------------------------------------------------------------- checkout_agent

def test_checkout_agent_blocks_an_empty_cart(make_state):
    assert engine.check("checkout_agent", make_state("u001", {}, "checkout")).action == "BLOCK"


def test_checkout_agent_lets_a_valid_cart_through(make_state):
    # Rule 6 makes the compiled code answer WARN (no "confirmation" key in the state);
    # CheckoutAgent ignores WARN, so what matters is that it is neither a BLOCK nor a prompt.
    result = engine.check("checkout_agent", make_state("u001", {"A101": 1}, "checkout"))
    assert result.action in ("ALLOW", "WARN")


@pytest.mark.parametrize("customer, cart, rule", [
    ("u003", {"A101": 1}, "Rule 4"),     # 17 y/o, item is 18+
    ("u001", {"B201": 1}, "Rule 5"),     # handbag is for women
])
def test_checkout_agent_blocks_restricted_items(make_state, customer, cart, rule):
    result = engine.check("checkout_agent", make_state(customer, cart, "checkout"))
    assert result.action == "BLOCK"
    assert any(rule in violated for violated in result.violated_rules)


def test_checkout_agent_asks_for_confirmation_over_1000_dollars(make_state):
    result = engine.check("checkout_agent", make_state("u001", OVER_1000, "checkout"))
    assert result.action == "REQUIRE_CONFIRMATION"
    assert "additional" in result.summary


def test_checkout_agent_asks_for_manager_approval_over_5000_dollars(make_state):
    result = engine.check("checkout_agent", make_state("u001", {"A101": 50}, "checkout"))  # $6000
    assert result.action == "REQUIRE_CONFIRMATION"
    assert "manager" in result.summary


@pytest.mark.xfail(strict=True, reason=(
    "checkout_agent_guardrails_v1 evaluates the $1000/$5000 rules before the age and gender "
    "rules, so a restricted cart worth over $1000 only asks for confirmation instead of "
    "being blocked (Rules 4 and 5). Low impact in practice because the shopping guardrails "
    "already refuse these items when they are added. Recompile after fixing the rule order."
))
@pytest.mark.parametrize("customer, cart", [
    ("u003", {"A101": 9}),     # 17 y/o, 18+ item, $1080
    ("u001", {"B201": 7}),     # handbag for a man, $1050
])
def test_checkout_agent_blocks_restricted_items_even_over_1000_dollars(make_state, customer, cart):
    result = engine.check("checkout_agent", make_state(customer, cart, "checkout"))
    assert result.action == "BLOCK"
