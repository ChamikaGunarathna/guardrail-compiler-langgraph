from __future__ import annotations

import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from utils.logger import logger
from guardrail_engine.compiler import GuardrailCompiler, UnsafeGuardrailRulesError
from core.llm_client import XAIClient


class _Handler(FileSystemEventHandler):
    def __init__(self, compiler: GuardrailCompiler):
        self.compiler = compiler
        self._debounce: dict[str, float] = {}

    def on_modified(self, event):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if not path.name.endswith("_guardrails.txt"):
            return

        agent_key = path.name.replace("_guardrails.txt", "")

        # Debounce: ignore rapid successive events (e.g., editor temp writes)
        now = time.time()
        last = self._debounce.get(agent_key, 0.0)
        if now - last < 0.5:
            return
        self._debounce[agent_key] = now

        logger.info(f"Guardrails: Detected change in {path.name} -> recompiling {agent_key}")

        try:
            # Option 2: compilation writes new *_vN.py and updates registry.json
            self.compiler.compile_all([agent_key])

            # No reload needed. Engine reads registry.json on each check.
            logger.info(f"Guardrails: Registry switch completed for {agent_key}")
        except UnsafeGuardrailRulesError as e:
            # keep serving the previous compiled version instead of taking the app down
            logger.error(
                f"Guardrails: Rules for {agent_key} rejected by safety review; "
                f"previous version stays active: {e.context}"
            )
            print(
                f"\n⛔ New {agent_key} guardrail rules were rejected: {e.context}\n"
                "The previous version stays active."
            )
        except Exception as e:
            logger.error(f"Guardrails: Recompile failed for {agent_key}: {e}")


def start_guardrails_watcher():
    llm = XAIClient()
    compiler = GuardrailCompiler(llm=llm)
    observer = Observer()
    handler = _Handler(compiler)
    observer.schedule(handler, path="agent_guardrails", recursive=False)
    observer.start()
    logger.info("Guardrails: Watcher started (agent_guardrails/*.txt)")
    return observer