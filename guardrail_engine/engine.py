import importlib
import json
from pathlib import Path

from utils.logger import logger
from guardrail_engine.result import GuardrailResult


class GuardrailEngine:
    def __init__(
        self,
        compiled_pkg: str = "guardrail_engine.compiled",
        registry_path: str = "guardrail_engine/compiled/registry.json",
    ):
        self.compiled_pkg = compiled_pkg
        self.registry_path = Path(registry_path)

    def check(self, agent_key: str, state: dict) -> GuardrailResult:
        active_version = self._get_active_module(agent_key)
        module_name = f"{self.compiled_pkg}.{active_version}"
        logger.info(f"GuardrailEngine: Loading compiled guardrails: {module_name}")

        importlib.invalidate_caches()
        mod = importlib.import_module(module_name)
        raw = mod.check(state)

        # ✅ Accept either dict or GuardrailResult (or pydantic model with model_dump)
        if isinstance(raw, GuardrailResult):
            result = raw
        elif isinstance(raw, dict):
            result = GuardrailResult(**raw)
        elif hasattr(raw, "model_dump"):  # other pydantic model
            result = GuardrailResult(**raw.model_dump())
        else:
            raise TypeError(
                f"{module_name}.check(state) must return dict or GuardrailResult, got {type(raw)}"
            )

        logger.info(f"GuardrailEngine: {agent_key} -> {result.action} | {result.summary}")
        return result
    
    def _get_active_module(self, agent_key: str) -> str:
        if not self.registry_path.exists():
            raise FileNotFoundError(f"Guardrail registry missing: {self.registry_path}")

        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        agent_rec = registry.get(agent_key)
        if not agent_rec or "active_version" not in agent_rec:
            raise KeyError(f"No active_version for agent '{agent_key}' in registry.json")

        return agent_rec["active_version"]
