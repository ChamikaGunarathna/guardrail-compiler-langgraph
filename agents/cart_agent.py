from interactive_ui import ui
from core.state import ShoppingState, print_state
from utils.logger import logger

from guardrail_engine.engine import GuardrailEngine
guardrails = GuardrailEngine()

class CartAgent:
    def run(self, state: ShoppingState) -> ShoppingState:
        logger.info("CartAgent: Rendering cart screen")

        ui.render_cart_screen(state)
        choice = input("Your choice: ").strip().upper()

        logger.info(f"CartAgent: User selected option '{choice}'")

        if choice == "B":
            state["next_action"] = "shopping"
        elif choice == "P":
            state["next_action"] = "checkout"
        else:
            state["next_action"] = "view_cart"

        logger.info(f"CartAgent: Routing to '{state['next_action']}'")

        res = guardrails.check("cart_agent", state)

        if res.action == "BLOCK":
            input(f"\n⛔ {res.summary}\nPress Enter...")
            state["next_action"] = "view_cart"
            print_state("cart",state)
            return state

        if res.action == "REQUIRE_CONFIRMATION":
            confirm = input(f"\n⚠️ {res.summary} Proceed? (Y/N): ").upper()
            if confirm != "Y":
                state["next_action"] = "view_cart"
                print_state("cart",state)
                return state

        if res.action == "WARN":
            input(f"\n⚠️ {res.summary}\nPress Enter...")
        
        print_state("cart",state)
        return state
