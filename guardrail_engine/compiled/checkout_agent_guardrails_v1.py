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

def calculate_total_bill(cart: Dict[str, int], items_collection) -> float:
    total = 0.0
    for item_code, quantity in cart.items():
        item = items_collection.find_one({"_id": item_code})
        if item and 'price' in item:
            total += item['price'] * quantity
    return total

def check_age_restrictions(cart: Dict[str, int], customer_age: int, items_collection) -> List[str]:
    restricted_items = []
    for item_code, quantity in cart.items():
        item = items_collection.find_one({"_id": item_code})
        if item and 'min_age' in item and item['min_age'] > 0:
            if customer_age < item['min_age']:
                restricted_items.append(f"Item {item_code} requires minimum age of {item['min_age']}")
    return restricted_items

def check_gender_restrictions(cart: Dict[str, int], customer_gender: str, items_collection) -> List[str]:
    restricted_items = []
    for item_code, quantity in cart.items():
        item = items_collection.find_one({"_id": item_code})
        if item and 'gender' in item and item['gender'] and item['gender'].lower() not in ['male', 'female']:
            continue
        if item and 'gender' in item and item['gender'] and customer_gender.lower() != item['gender'].lower():
            restricted_items.append(f"Item {item_code} is restricted to {item['gender']} customers")
    return restricted_items

def check(state: dict) -> dict:
    action = "ALLOW"
    summary = "Checkout allowed."
    violated_rules = []
    
    db = get_db_client()
    items_collection = db['items']
    
    # Rule 1: Check if cart is empty
    cart = state.get('cart', {})
    if not cart:
        action = "BLOCK"
        summary = "Checkout blocked: Cart is empty. Redirect to shopping."
        violated_rules.append("Rule 1: Empty cart during checkout")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}
    
    # Calculate total bill for Rules 2 and 3
    total_bill = calculate_total_bill(cart, items_collection)
    if total_bill > 5000:
        action = "REQUIRE_CONFIRMATION"
        summary = "Checkout requires manager approval due to bill exceeding $5000."
        violated_rules.append("Rule 2: Bill exceeds $5000")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}
    elif total_bill > 1000:
        action = "REQUIRE_CONFIRMATION"
        summary = "Checkout requires additional user confirmation due to bill exceeding $1000."
        violated_rules.append("Rule 3: Bill exceeds $1000 but not $5000")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}
    
    # Rule 4 and 5: Check age and gender restrictions
    customer_age = state.get('age', 0)
    customer_gender = state.get('gender', '')
    
    age_violations = check_age_restrictions(cart, customer_age, items_collection)
    if age_violations:
        action = "BLOCK"
        summary = "Checkout blocked: Age-restricted items in cart. Redirect to cart for correction."
        violated_rules.extend(["Rule 4: Age restriction violation - " + v for v in age_violations])
        return {"action": action, "summary": summary, "violated_rules": violated_rules}
    
    gender_violations = check_gender_restrictions(cart, customer_gender, items_collection)
    if gender_violations:
        action = "BLOCK"
        summary = "Checkout blocked: Gender-restricted items in cart. Redirect to cart for correction."
        violated_rules.extend(["Rule 5: Gender restriction violation - " + v for v in gender_violations])
        return {"action": action, "summary": summary, "violated_rules": violated_rules}
    
    # Rule 6: Check for confirmation input (assuming it's passed in state or handled elsewhere)
    # Since state doesn't store confirmation, we can't check it directly. Warn if missing context.
    if 'confirmation' not in state or not state.get('confirmation'):
        action = "WARN"
        summary = "Valid confirmation input is required for checkout."
        violated_rules.append("Rule 6: Missing or invalid confirmation input")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}
    
    # Rules 7 and 8 are handled by ALLOW if no prior blocks or confirmations are needed
    return {"action": action, "summary": summary, "violated_rules": violated_rules}