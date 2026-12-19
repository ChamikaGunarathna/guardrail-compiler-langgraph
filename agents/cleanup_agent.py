from interactive_ui import ui
from core.inventory import get_inventory
from core.state import ShoppingState, print_state
from utils.logger import logger
from startup.startup import db

from guardrail_engine.engine import GuardrailEngine

guardrails = GuardrailEngine()

class CleanupAgent:
    def run(self, state: ShoppingState) -> dict:
        logger.info("CleanupAgent: Clearing the agent state")

        return {
            "customer_id": None,
            "name": None,
            "age": None,
            "gender": None,
            "cart": {},
            "next_action": "new_customer"
        }
