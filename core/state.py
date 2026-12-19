from typing import TypedDict, Dict
from utils.logger import logger


class ShoppingState(TypedDict, total=False):
    # Customer
    customer_id: str
    name: str
    age: int
    gender: str

    # Cart
    cart: Dict[str, int]

    # Flow control
    next_action: str


def print_state(agent: str, state: ShoppingState) -> None:
    lines: list[str] = []

    header = f"[STATE SNAPSHOT] Agent = {agent}"
    separator = "-" * len(header)

    lines.append(separator)
    lines.append(header)
    lines.append(separator)

    # ---- Customer ----
    customer_fields = ("customer_id", "name", "age", "gender")
    if any(k in state for k in customer_fields):
        lines.append("Customer:")
        for k in customer_fields:
            if k in state:
                lines.append(f"  - {k}: {state[k]}")

    # ---- Cart ----
    if "cart" in state:
        lines.append("Cart:")
        if state["cart"]:
            for item_code, qty in state["cart"].items():
                lines.append(f"  - {item_code}: {qty}")
        else:
            lines.append("  - (empty)")

    # ---- Flow Control ----
    flow_fields = ("next_action",)
    if any(k in state for k in flow_fields):
        lines.append("Flow Control:")
        for k in flow_fields:
            if k in state:
                lines.append(f"  - {k}: {state[k]}")

    lines.append(separator)

    logger.info("\n" + "\n".join(lines))
