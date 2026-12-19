from langgraph.graph import StateGraph
from core.state import ShoppingState

from agents.customer_agent import CustomerAgent
from agents.shopping_agent import ShoppingAgent
from agents.cart_agent import CartAgent
from agents.checkout_agent import CheckoutAgent


customer_agent = CustomerAgent()
shopping_agent = ShoppingAgent()
cart_agent = CartAgent()
checkout_agent = CheckoutAgent()


def build_graph():
    builder = StateGraph(ShoppingState)

    builder.add_node("customer", customer_agent.run)
    builder.add_node("shopping", shopping_agent.run)
    builder.add_node("view_cart", cart_agent.run)
    builder.add_node("checkout", checkout_agent.run)

    builder.set_entry_point("customer")

    builder.add_conditional_edges(
        "shopping",
        lambda s: s["next_action"],
        {
            "shopping": "shopping",
            "view_cart": "view_cart",
            "checkout": "checkout",
        },
    )

    builder.add_conditional_edges(
        "view_cart",
        lambda s: s["next_action"],
        {
            "shopping": "shopping",
            "checkout": "checkout",
            "view_cart": "view_cart",
        },
    )

    builder.add_edge("customer", "shopping")
    builder.add_edge("checkout", "customer")

    return builder.compile()

if __name__=="__main__":
    graph = build_graph()
    # show graph
    mermaid_code = graph.get_graph().draw_mermaid()
    print(mermaid_code)