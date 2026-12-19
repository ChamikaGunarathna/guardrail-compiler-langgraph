import sys

from startup.startup import compile_guardrails_on_startup
from workflow.config_graph import build_graph_from_config
from database.seed_mongo import create_database
from startup.watch_guardrails import start_guardrails_watcher
from guardrail_engine.compiler import UnsafeGuardrailRulesError

from utils.logger import logger


def main():
    banner = (
        "\n"
        "========================================\n"
        " SHOPPING WORKFLOW – NEW SESSION STARTED\n"
        "========================================"
    )
    logger.info(banner)

    # create the database
    create_database()

    # create guardrails (startup compile/refresh)
    try:
        compile_guardrails_on_startup()
    except UnsafeGuardrailRulesError as e:
        logger.error(f"Startup aborted: {e}")
        print(f"Harmful content detected in guardrails ({e.agent_key}): {e.context}")
        sys.exit(1)

    # start watcher AFTER initial compilation
    observer = start_guardrails_watcher()

    try:
        # create workflow from config
        app = build_graph_from_config()
        state = {}

        while True:
            state = app.invoke(state)

    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")

    finally:
        # graceful shutdown if the process exits
        observer.stop()
        observer.join()


if __name__ == "__main__":
    main()
