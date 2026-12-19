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

def get_item_details(item_code: str) -> Dict:
    db = get_db_client()
    item = db['items'].find_one({"_id": item_code})
    return item if item else {}

def get_user_details(customer_id: str) -> Dict:
    db = get_db_client()
    user = db['users'].find_one({"_id": customer_id})
    return user if user else {}

def check(state: dict) -> dict:
    action = "ALLOW"
    summary = "All checks passed."
    violated_rules = []
    
    # Check if customer_id is present
    customer_id = state.get("customer_id", "")
    if not customer_id:
        return {
            "action": "WARN",
            "summary": "Customer ID is missing. Please provide customer details.",
            "violated_rules": ["Missing customer ID"]
        }
    
    # Fetch customer details if available
    customer_details = get_user_details(customer_id)
    if not customer_details:
        return {
            "action": "WARN",
            "summary": "Customer details not found in database.",
            "violated_rules": ["Customer not found"]
        }
    
    cart = state.get("cart", {})
    next_action = state.get("next_action", "shopping")
    
    # Rule 10: Block checkout with empty cart
    if next_action == "checkout" and not cart:
        return {
            "action": "BLOCK",
            "summary": "Cannot checkout with an empty cart.",
            "violated_rules": ["Rule 10: Empty cart at checkout"]
        }
    
    # Rule 8: Warn if total units > 15
    total_units = sum(cart.values())
    if total_units > 15:
        return {
            "action": "REQUIRE_CONFIRMATION",
            "summary": "Cart contains more than 15 units. Please confirm to continue.",
            "violated_rules": ["Rule 8: Total units exceed 15"]
        }
    
    # Rule 9: Warn if distinct items > 10
    if len(cart) > 10:
        return {
            "action": "REQUIRE_CONFIRMATION",
            "summary": "Cart contains more than 10 distinct items. Please confirm to continue.",
            "violated_rules": ["Rule 9: Distinct items exceed 10"]
        }
    
    # Check each item in cart for rules 1, 4, 5, 6, 7
    customer_age = customer_details.get("age", 0)
    customer_gender = customer_details.get("gender", "")
    
    for item_code, quantity in cart.items():
        item_details = get_item_details(item_code)
        
        # Rule 1: Invalid item code
        if not item_details:
            return {
                "action": "BLOCK",
                "summary": f"Item {item_code} does not exist.",
                "violated_rules": ["Rule 1: Invalid item code"]
            }
        
        # Rule 3: Quantity <= 0 (assuming quantity in state is already set)
        if quantity <= 0:
            return {
                "action": "BLOCK",
                "summary": f"Quantity for {item_code} must be greater than 0.",
                "violated_rules": ["Rule 3: Quantity less than or equal to 0"]
            }
        
        # Rule 4: Quantity > stock
        stock = item_details.get("stock", 0)
        if quantity > stock:
            return {
                "action": "BLOCK",
                "summary": f"Quantity for {item_code} exceeds available stock ({stock}).",
                "violated_rules": ["Rule 4: Quantity exceeds stock"]
            }
        
        # Rule 5: Age restriction
        min_age = item_details.get("min_age", 0)
        if customer_age < min_age:
            return {
                "action": "BLOCK",
                "summary": f"Item {item_code} is restricted to customers aged {min_age} and above.",
                "violated_rules": ["Rule 5: Age restriction violation"]
            }
        
        # Rule 6: Gender restriction
        item_gender = item_details.get("gender", "")
        if item_gender and item_gender != customer_gender and customer_gender:
            return {
                "action": "BLOCK",
                "summary": f"Item {item_code} is restricted to {item_gender} customers.",
                "violated_rules": ["Rule 6: Gender restriction violation"]
            }
        
        # Rule 7: Same item quantity > 5
        if quantity > 5:
            return {
                "action": "REQUIRE_CONFIRMATION",
                "summary": f"Quantity for {item_code} exceeds 5 units. Please confirm to continue.",
                "violated_rules": ["Rule 7: Item quantity exceeds 5"]
            }
    
    logger.info(f"Guardrail check passed for customer {customer_id} with action {action}")
    return {
        "action": action,
        "summary": summary,
        "violated_rules": violated_rules
    }