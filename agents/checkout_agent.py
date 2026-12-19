from interactive_ui import ui
from core.inventory import purchase_cart
from core.state import ShoppingState, print_state
from utils.logger import logger

from guardrail_engine.engine import GuardrailEngine
guardrails = GuardrailEngine()

class CheckoutAgent:
    def run(self, state: ShoppingState) -> ShoppingState:
        logger.info("CheckoutAgent: Rendering checkout screen")

        ui.render_checkout_screen(state)

        # Guardrails: pre-confirmation (Rules 1–5)
        res = guardrails.check("checkout_agent", state)
        if res.action == "BLOCK":
            input(f"\n⛔ {res.summary}\nPress Enter...")
            state["next_action"] = "view_cart"
            print_state("checkout",state)
            return state

        if res.action == "REQUIRE_CONFIRMATION":
            confirm = input(f"\n⚠️ {res.summary}\nProceed to confirm purchase? (Y/N): ").strip().upper()
            if confirm != "Y":
                state["next_action"] = "view_cart"
                print_state("checkout",state)
                return state
    
        choice = input("Confirm purchase? ").strip().upper()

        logger.info(f"CheckoutAgent: User confirmation input '{choice}'")

        if choice == "Y":
            # stock is only taken out now that the purchase is confirmed
            purchased, failed_item = purchase_cart(state["cart"])
            if not purchased:
                logger.warning(f"CheckoutAgent: Not enough stock for '{failed_item}'")
                input(f"\n⛔ Not enough stock for {failed_item}. Please adjust your cart.\nPress Enter...")
                state["next_action"] = "view_cart"
                print_state("checkout",state)
                return state

            logger.info("CheckoutAgent: Purchase confirmed")
            print("\n🎉 Purchase successful! Thank you for shopping.\n")
        else:
            logger.info("CheckoutAgent: Purchase cancelled")
            print("\n❌ Order cancelled.\n")

        input("Press Enter for next customer...")

        state["next_action"] = "cleanup"
        logger.info("CheckoutAgent: Routing to 'cleanup'")

        print_state("checkout",state)
        return state
