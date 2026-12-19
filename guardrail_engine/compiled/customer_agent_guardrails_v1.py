from typing import Dict, List, Literal
from pydantic import BaseModel
import re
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
        action = "BLOCK"
        summary = "Customer ID is empty or only whitespace. Please provide a valid ID."
        violated_rules.append("Rule 1: If the customer ID is empty or only whitespace, THEN ask again for a valid ID.")
        logger.info("Guardrail blocked: Customer ID is empty or whitespace.")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}

    # Rule 2: Check if customer ID matches the pattern u###
    if not re.match(r"^u\d{3}$", customer_id):
        action = "BLOCK"
        summary = "Customer ID does not match the required format u### (e.g., u001). Please provide a valid ID."
        violated_rules.append("Rule 2: If the customer ID does not match the pattern u### (e.g., u001), THEN ask again for a valid ID.")
        logger.info(f"Guardrail blocked: Invalid customer ID format for {customer_id}.")
        return {"action": action, "summary": summary, "violated_rules": violated_rules}

    # Rule 3: Check if other fields like name, age, or gender are provided unnecessarily
    if any(key in state for key in ["name", "age", "gender"]):
        if state.get("name") or state.get("age") or state.get("gender"):
            action = "WARN"
            summary = "Only customer ID is required at this step. Other details like name, age, or gender are not needed."
            violated_rules.append("Rule 3: If the user tries to provide name, age, or gender instead of ID, THEN ask only for the customer ID.")
            logger.info("Guardrail warning: Unnecessary customer details provided.")
            # Do not block, just warn, as customer_id is still valid

    # Rule 4: If customer ID is provided and valid, proceed without requesting other fields
    if customer_id and action != "BLOCK":
        if action != "WARN":
            action = "ALLOW"
            summary = "Customer ID is valid. Proceeding to the next step."
        logger.info(f"Guardrail passed: Valid customer ID {customer_id} provided.")

    return {"action": action, "summary": summary, "violated_rules": violated_rules}