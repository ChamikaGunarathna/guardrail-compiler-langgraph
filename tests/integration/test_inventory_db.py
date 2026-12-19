import pytest

from core.inventory import get_inventory, purchase_cart, update_item_stock
from database.seed_mongo import create_database

pytestmark = pytest.mark.integration


def stock_of(db, code):
    return db.items.find_one({"_id": code})["stock"]


def test_inventory_matches_the_seed_data():
    inventory = get_inventory()

    assert len(inventory) == 12
    assert inventory["A101"] == {
        "name": "Classic Watch", "price": 120.0, "stock": 5, "min_age": 18, "gender": "male",
    }


def test_update_item_stock_takes_stock_and_returns_the_new_document(db):
    updated = update_item_stock("A101", 2)

    assert updated["stock"] == 3
    assert stock_of(db, "A101") == 3


def test_update_item_stock_refuses_to_go_negative(db):
    assert update_item_stock("A101", 6) is None
    assert stock_of(db, "A101") == 5


def test_update_item_stock_can_sell_the_last_unit(db):
    assert update_item_stock("A101", 5)["stock"] == 0
    assert update_item_stock("A101", 1) is None


def test_update_item_stock_with_unknown_item():
    assert update_item_stock("NOPE", 1) is None


def test_negative_quantity_puts_stock_back(db):
    update_item_stock("A101", 3)
    assert update_item_stock("A101", -3)["stock"] == 5


def test_purchase_cart_takes_everything(db):
    assert purchase_cart({"A101": 2, "D401": 3}) == (True, None)
    assert (stock_of(db, "A101"), stock_of(db, "D401")) == (3, 7)


def test_purchase_cart_is_all_or_nothing(db):
    ok, failed = purchase_cart({"A101": 2, "B201": 5})  # B201 only has 4

    assert (ok, failed) == (False, "B201")
    assert (stock_of(db, "A101"), stock_of(db, "B201")) == (5, 4)  # A101 was put back


def test_seeding_again_resets_the_data(db):
    update_item_stock("A101", 5)
    db.users.delete_one({"_id": "u001"})

    create_database()

    assert stock_of(db, "A101") == 5
    assert db.users.count_documents({}) == 20
