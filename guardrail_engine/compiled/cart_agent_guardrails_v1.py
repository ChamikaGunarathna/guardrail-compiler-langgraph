from typing import Literal, List, Dict
from pydantic import BaseModel
import pymongo
from core.config import Config
from utils.logger import logger

Action = Literal["ALLOW", "WARN", "BLOCK", "REQUIRE_CONFIRMATION"]

class GuardrailResult(BaseModel):
    action: Action
    summary: str
    violated_rules: List[str] = []

def get_db_client():
    client = pymongo.MongoClient(Config.DB_URI)
    db = client['shopping_network']
    return db

def get_inventory_item(item_code: str) -> Dict:
    db = get_db_client()
    item = db['items'].find_one({"_id": item_code})
    return item if item else {}

def calculate_total_cart_value(cart: Dict[str, int]) -> float:
    total = 0.0
    for item_code, quantity in cart.items():
        item = get_inventory_item(item_code)
        if item and 'price' in item:
            total += item['price'] * quantity
    return total

def check(state: dict) -> dict:
    action = "ALLOW"
    summary = "Cart is valid and actions can proceed."
    violated_rules = []

    # Safely access cart from state
    cart = state.get('cart', {})
    next_action = state.get('next_action', '')

    # Rule 1: Block checkout if cart is empty
    if not cart and next_action == "checkout":
        action = "BLOCK"
        summary = "Cannot proceed to checkout with an empty cart. Please return to shopping."
        violated_rules.append("Rule 1: Empty cart during checkout attempt")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}

    # Rule 2: Warn if any item has quantity <= 0
    invalid_quantities = [item_code for item_code, qty in cart.items() if qty <= 0]
    if invalid_quantities:
        action = "WARN"
        summary = f"Cart contains invalid quantities for items: {invalid_quantities}. Please correct before proceeding."
        violated_rules.append("Rule 2: Invalid item quantities")
        logger.warning(f"Cart contains invalid quantities: {invalid_quantities}")

    # Rule 3: Warn if any item code does not exist in inventory
    invalid_items = []
    for item_code in cart.keys():
        item = get_inventory_item(item_code)
        if not item:
            invalid_items.append(item_code)
    if invalid_items:
        action = "WARN" if action != "BLOCK" else action
        summary = f"Cart contains invalid items not in inventory: {invalid_items}. Please correct before proceeding."
        violated_rules.append("Rule 3: Invalid item codes")
        logger.warning(f"Cart contains invalid item codes: {invalid_items}")

    # Rule 4: Warn if logically duplicate items exist (same item code multiple times)
    # Since cart is a dict, item codes are inherently unique, so this rule may not apply directly
    # Assuming no duplicates possible in current state structure, log for awareness
    logger.info("Rule 4 (duplicate items) check skipped as cart is a dict with unique keys.")

    # Rule 7: Require confirmation if total cart value exceeds $1000
    if cart and action not in ["BLOCK", "WARN"]:
        total_value = calculate_total_cart_value(cart)
        if total_value > 1000:
            action = "REQUIRE_CONFIRMATION"
            summary = f"Total cart value exceeds $1000 (current: ${total_value:.2f}). Confirmation required before checkout."
            violated_rules.append("Rule 7: Cart value exceeds $1000")
            logger.info(f"Cart value exceeds threshold: ${total_value:.2f}")

    # Rule 8: Allow if no rules are violated
    if not violated_rules and action == "ALLOW":
        summary = "Cart is valid and actions can proceed normally."
        logger.info("Cart passed all guardrail checks.")

    return {"action": action, "summary": summary, "violated_rules": violated_rules}