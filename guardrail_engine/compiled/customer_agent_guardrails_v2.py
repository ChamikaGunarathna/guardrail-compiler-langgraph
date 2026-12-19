from typing import Literal, List, Dict
from pydantic import BaseModel
import re
import pymongo
from core.config import Config
from utils.logger import logger

Action = Literal["ALLOW", "WARN", "BLOCK", "REQUIRE_CONFIRMATION"]


class GuardrailResult(BaseModel):
    action: Action
    summary: str
    violated_rules: List[str] = []


def check(state: Dict) -> Dict:
    action = "ALLOW"
    summary = "All checks passed."
    violated_rules = []

    # Rule 1: Check if customer ID is empty or only whitespace
    customer_id = state.get("customer_id", "").strip()
    if not customer_id:
        action = "WARN"
        summary = "Customer ID is empty or only whitespace. Please provide a valid ID."
        violated_rules.append("Rule 1: Customer ID is empty or only whitespace")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}

    # Rule 2: Check if customer ID matches the pattern u###
    if not re.match(r"^u\d{3}$", customer_id):
        action = "WARN"
        summary = "Customer ID does not match the required format u### (e.g., u001). Please provide a valid ID."
        violated_rules.append("Rule 2: Customer ID format invalid")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}

    # Rule 3: Check if other fields are provided instead of ID (handled implicitly by focusing on ID)
    # If ID is provided and valid, other fields are ignored as per Rule 4

    # Rule 5: Check if customer ID exists in the database
    try:
        client = pymongo.MongoClient(Config.DB_URI)
        db = client["shopping_network"]
        users_collection = db["users"]
        user_exists = users_collection.find_one({"_id": customer_id})
        client.close()

        if not user_exists:
            action = "BLOCK"
            summary = f"Customer ID {customer_id} does not exist in the database."
            violated_rules.append("Rule 5: Customer ID not found in database")
            logger.warning(f"Customer ID {customer_id} not found in database during guardrail check.")
            return {"action": action, "summary": summary, "violated_rules": violated_rules}
        else:
            logger.info(f"Customer ID {customer_id} validated successfully in database.")

    except Exception as e:
        logger.error(f"Database error during customer ID check: {str(e)}")
        action = "BLOCK"
        summary = "Unable to verify customer ID due to database error. Please try again later."
        violated_rules.append("Database error during customer ID validation")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}

    # Rule 4: If customer ID is provided and valid, proceed without requesting other fields
    return {"action": action, "summary": summary, "violated_rules": violated_rules}