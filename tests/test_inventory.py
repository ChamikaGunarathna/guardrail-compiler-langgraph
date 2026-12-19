import pytest

import core.inventory as inventory


@pytest.fixture
def stock(monkeypatch):
    """Replace the database-backed update_item_stock with an in-memory one."""
    levels = {"A": 5, "B": 3}

    def fake_update(item_code, quantity):
        if item_code not in levels or levels[item_code] < quantity:
            return None
        levels[item_code] -= quantity
        return {"_id": item_code, "stock": levels[item_code]}

    monkeypatch.setattr(inventory, "update_item_stock", fake_update)
    return levels


def test_purchase_takes_every_item_out_of_stock(stock):
    assert inventory.purchase_cart({"A": 2, "B": 3}) == (True, None)
    assert stock == {"A": 3, "B": 0}


def test_purchase_is_all_or_nothing(stock):
    ok, failed = inventory.purchase_cart({"A": 2, "B": 4})  # B is short

    assert (ok, failed) == (False, "B")
    assert stock == {"A": 5, "B": 3}  # A was put back


def test_unknown_item_fails_the_purchase_and_restores_stock(stock):
    assert inventory.purchase_cart({"A": 1, "NOPE": 1}) == (False, "NOPE")
    assert stock["A"] == 5


def test_non_positive_quantities_never_add_stock(stock):
    assert inventory.purchase_cart({"A": 0, "B": -2}) == (True, None)
    assert stock == {"A": 5, "B": 3}


def test_empty_cart_is_a_successful_no_op(stock):
    assert inventory.purchase_cart({}) == (True, None)
