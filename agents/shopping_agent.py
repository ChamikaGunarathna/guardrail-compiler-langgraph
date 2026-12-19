from interactive_ui import ui
from core.inventory import get_inventory
from core.state import ShoppingState, print_state
from utils.logger import logger

# guardrail engine
from guardrail_engine.engine import GuardrailEngine
guardrails = GuardrailEngine()


def _remove_from_cart(state: ShoppingState, item_code: str, qty: int) -> None:
    """Undo a tentative add. Drops the entry entirely when nothing is left."""
    remaining = state["cart"].get(item_code, 0) - qty
    if remaining > 0:
        state["cart"][item_code] = remaining
    else:
        state["cart"].pop(item_code, None)


class ShoppingAgent:
    def run(self, state: ShoppingState) -> ShoppingState:
        logger.info("ShoppingAgent: Rendering inventory screen")

        ui.render_inventory_screen(state)
        choice = input("Your choice: ").strip().upper()

        logger.info(f"ShoppingAgent: User selected '{choice}'")

        if choice == "V":
            state["next_action"] = "view_cart"
            logger.info("ShoppingAgent: Routing to 'view_cart'")
            print_state("shopping", state)
            return state

        elif choice == "C":
            state["next_action"] = "checkout"
            res = guardrails.check("shopping_agent", state)
            if res.action == "BLOCK":
                input(f"\n⛔ {res.summary}\nPress Enter...")
                state["next_action"] = "shopping"
                print_state("shopping", state)
                return state
            logger.info("ShoppingAgent: Routing to 'checkout'")
            print_state("shopping", state)
            return state

        # quantity must be a positive whole number
        try:
            qty = int(input("Enter quantity: ").strip())
        except ValueError:
            qty = 0

        if qty <= 0:
            input("\n⛔ Quantity must be a positive whole number.\nPress Enter...")
            state["next_action"] = "shopping"
            print_state("shopping", state)
            return state

        # tentatively add to cart, the guardrails validate the resulting cart
        state["cart"][choice] = state["cart"].get(choice, 0) + qty
        res = guardrails.check("shopping_agent", state)

        if res.action == "BLOCK":
            _remove_from_cart(state, choice, qty)
            input(f"\n⛔ {res.summary}\nPress Enter...")
            state["next_action"] = "shopping"
            print_state("shopping", state)
            return state

        if res.action == "REQUIRE_CONFIRMATION":
            confirm = input(f"\n⚠️ {res.summary} Proceed? (Y/N): ").strip().upper()
            if confirm != "Y":
                _remove_from_cart(state, choice, qty)
                state["next_action"] = "shopping"
                print_state("shopping", state)
                return state

        if res.action == "WARN":
            input(f"\n⚠️ {res.summary}\nPress Enter...")

        # last line of defence if the guardrails let an unknown item code through
        item = get_inventory().get(choice)
        if item is None:
            logger.error(f"ShoppingAgent: Item '{choice}' not found in inventory; rolling back")
            _remove_from_cart(state, choice, qty)
            input(f"\n⛔ Item {choice} does not exist.\nPress Enter...")
            state["next_action"] = "shopping"
            print_state("shopping", state)
            return state

        # stock is only taken out at checkout, so the cart can be changed freely
        logger.info(
            f"ShoppingAgent: Added to cart | item={choice}-{item['name']} "
            f"qty={qty} in_cart={state['cart'][choice]}"
        )

        print(f"\n✔ Added {qty} x {choice}-{item['name']} | In cart: {state['cart'][choice]}")
        input("Press Enter to continue shopping...")
        state["next_action"] = "shopping"
        logger.info("ShoppingAgent: Continuing shopping")

        print_state("shopping", state)
        return state
