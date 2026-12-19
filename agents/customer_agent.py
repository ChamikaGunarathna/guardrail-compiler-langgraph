from interactive_ui import ui
from core.inventory import get_inventory
from core.state import ShoppingState, print_state
from utils.logger import logger
from startup.startup import db

from guardrail_engine.engine import GuardrailEngine

guardrails = GuardrailEngine()

class CustomerAgent:
    def run(self, state: ShoppingState) -> ShoppingState:
        logger.info("CustomerAgent: Starting new customer session")

        ui.clear_screen()
        print("=========== NEW CUSTOMER ===========\n")

        state["customer_id"] = input("Enter customer ID: ").strip()

        res = guardrails.check("customer_agent", state)

        # an invalid ID can come back as BLOCK or WARN; both mean ask again
        if res.action in ("BLOCK", "WARN"):
            icon = "⛔" if res.action == "BLOCK" else "⚠️"
            input(f"\n{icon} {res.summary}\nPress Enter...")
            state["next_action"] = "new_customer"
            print_state("customer",state)
            return state
        
        # users
        users_collection = db["users"]

        # Query with projection (only required fields)
        user = users_collection.find_one(
            {"_id": state.get("customer_id")},
            {"name": 1, "age": 1, "gender": 1, "_id": 0}
        )

        if user:
            state["name"] = user.get("name")
            state["age"] = user.get("age")
            state["gender"] = user.get("gender")
        else:
            customer_id = state.get("customer_id")
            input(f"\nThe customer id {customer_id} does not exist in the data base.\nMake sure to enter an existing customer id.\nPress Enter...")
            state["next_action"] = "new_customer"
            print_state("customer",state)
            return state

        logger.info(
            f"CustomerAgent: Captured details | customer_id={state['customer_id']}"
        )
        
        state["cart"] = {}

        logger.info("CustomerAgent: Inventory loaded and cart initialized")

        state["next_action"] = "shopping"
        print_state("customer",state)
        return state
