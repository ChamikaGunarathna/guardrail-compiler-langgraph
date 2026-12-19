"""
Shared test setup.

The suite needs neither MongoDB nor an LLM key: the database and guardrail
results are replaced with fakes, and the compiler is driven by a scripted LLM.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Several modules use paths relative to the repo root (logs/, guardrail_engine/compiled/, ...)
os.chdir(ROOT)
