from agents.customer_agent import CustomerAgent
from agents.shopping_agent import ShoppingAgent
from agents.cart_agent import CartAgent
from agents.checkout_agent import CheckoutAgent
from agents.cleanup_agent import CleanupAgent
from utils.logger import logger


class AgentRegistry:
    _registry = {
        "CustomerAgent": CustomerAgent,
        "ShoppingAgent": ShoppingAgent,
        "CartAgent": CartAgent,
        "CheckoutAgent": CheckoutAgent,
        "CleanupAgent": CleanupAgent
    }

    @classmethod
    def get_agent(cls, name: str):
        logger.info(f"AgentRegistry: Requesting agent '{name}'")

        if name not in cls._registry:
            logger.error(f"AgentRegistry: Agent '{name}' not registered")
            raise ValueError(f"Agent '{name}' not registered.")

        logger.info(f"AgentRegistry: Creating instance of '{name}'")
        return cls._registry[name]()
