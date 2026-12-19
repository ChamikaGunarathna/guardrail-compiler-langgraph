from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Dict

from utils.logger import logger


class GuardrailChangeTracker:
    """
    Tracks changes to guardrail TXT files using content hashing.

    Responsibilities:
    - Detect whether a guardrail TXT file has changed since last compile
    - Persist hash metadata across restarts
    - DOES NOT import, reload, or touch Python modules
    """

    def __init__(
        self,
        *,
        rules_dir: str = "agent_guardrails",
        cache_file: str = "guardrail_engine/compiled/.rules_cache.json",
    ):
        self.rules_dir = Path(rules_dir)
        self.cache_file = Path(cache_file)

        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, Dict[str, str]] = self._load_cache()

    # -------------------------
    # Cache handling
    # -------------------------

    def _load_cache(self) -> Dict[str, Dict[str, str]]:
        if not self.cache_file.exists():
            return {}
        try:
            return json.loads(self.cache_file.read_text(encoding="utf-8"))
        except Exception:
            logger.warning(
                "GuardrailChangeTracker: cache file corrupt; rebuilding hash cache."
            )
            return {}

    def _save_cache(self) -> None:
        self.cache_file.write_text(
            json.dumps(self._cache, indent=2),
            encoding="utf-8",
        )

    # -------------------------
    # Hashing
    # -------------------------

    def _hash_file(self, path: Path) -> str:
        h = hashlib.sha256()
        h.update(path.read_bytes())
        return h.hexdigest()

    # -------------------------
    # Public API
    # -------------------------

    def needs_compile(self, agent_key: str) -> bool:
        """
        Returns True if:
        - rules TXT file exists AND
        - hash has changed OR no cached hash exists
        """
        txt_path = self.rules_dir / f"{agent_key}_guardrails.txt"

        if not txt_path.exists():
            logger.warning(
                f"GuardrailChangeTracker: missing rules file: {txt_path}"
            )
            return False

        current_hash = self._hash_file(txt_path)
        cached_hash = self._cache.get(agent_key, {}).get("txt_hash")

        return current_hash != cached_hash

    def mark_compiled(self, agent_key: str) -> None:
        """
        Record that the current TXT file has been compiled successfully.
        """
        txt_path = self.rules_dir / f"{agent_key}_guardrails.txt"

        self._cache.setdefault(agent_key, {})
        self._cache[agent_key]["txt_hash"] = self._hash_file(txt_path)
        self._cache[agent_key]["compiled_at"] = str(int(time.time()))

        self._save_cache()