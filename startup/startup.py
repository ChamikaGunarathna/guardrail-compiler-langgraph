from utils.logger import logger
from guardrail_engine.compiler import GuardrailCompiler
from guardrail_engine.change_tracker import GuardrailChangeTracker  # OK to keep for hashing only

from core.config import Config
from pymongo import MongoClient
from core.llm_client import XAIClient

# inititalize clients
mongo_client = MongoClient(Config.DB_URI)
db = mongo_client["shopping_network"]


def compile_guardrails_on_startup():
    agent_keys = ["customer_agent", "shopping_agent", "cart_agent", "checkout_agent"]

    llm = XAIClient()
    compiler = GuardrailCompiler(llm=llm)

    # Use HotReloader as change tracker (hashing), NOT reloader
    tracker = GuardrailChangeTracker()

    to_compile = [k for k in agent_keys if tracker.needs_compile(k)]
    if not to_compile:
        logger.info("Guardrails: No changes detected; compilation skipped.")
        return

    # Option 2: compile writes *_vN.py + updates registry.json
    compiler.compile_all(to_compile)

    # update hashes so next startup knows nothing changed
    for k in to_compile:
        tracker.mark_compiled(k)

    logger.info(f"Guardrails: Compilation complete for: {to_compile}")