from startup.startup import db
from pymongo import ReturnDocument

def get_inventory():
    inventory = {}

    for item in db.items.find({}):
        inventory[item["_id"]] = {
            "name": item.get("name"),
            "price": item.get("price", 0),
            "stock": item.get("stock", 0),
            "min_age": item.get("min_age", 0),
            "gender": item.get("gender"),
        }

    return inventory

def update_item_stock(item_code: str, quantity: int):
    """
    Decreases stock by `quantity`.
    Use negative quantity to increase stock.

    Returns the updated item document, or None if the item does not exist or
    there is not enough stock.
    """

    return db.items.find_one_and_update(
        {
            "_id": item_code,
            "stock": {"$gte": quantity}  # prevent negative stock
        },
        {
            "$inc": {"stock": -quantity}
        },
        return_document=ReturnDocument.AFTER
    )


def purchase_cart(cart: dict[str, int]) -> tuple[bool, str | None]:
    """
    Take every item in the cart out of stock, all or nothing.

    Returns (True, None) on success. If any item is missing or short on stock,
    the items already taken are put back and (False, failed_item_code) is returned.
    """
    taken: list[tuple[str, int]] = []

    for item_code, quantity in cart.items():
        if quantity <= 0:
            continue

        if update_item_stock(item_code, quantity) is None:
            for taken_code, taken_qty in taken:
                update_item_stock(taken_code, -taken_qty)
            return False, item_code

        taken.append((item_code, quantity))

    return True, None
