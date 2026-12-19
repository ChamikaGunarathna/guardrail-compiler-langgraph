import json
import sys
import textwrap

import pytest

from guardrail_engine.engine import GuardrailEngine
from guardrail_engine.result import GuardrailResult


@pytest.fixture
def fake_pkg(tmp_path, monkeypatch):
    """An importable package standing in for guardrail_engine.compiled."""
    pkg = tmp_path / "fake_compiled"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    monkeypatch.syspath_prepend(str(tmp_path))
    yield pkg
    # Python caches modules by name; drop them so the next test can reuse the same names
    for name in [m for m in sys.modules if m == "fake_compiled" or m.startswith("fake_compiled.")]:
        del sys.modules[name]


def write_module(pkg, name, body):
    (pkg / f"{name}.py").write_text(textwrap.dedent(body))


def write_registry(tmp_path, mapping):
    path = tmp_path / "registry.json"
    path.write_text(json.dumps({k: {"active_version": v} for k, v in mapping.items()}))
    return path


def make_engine(tmp_path, registry):
    return GuardrailEngine(compiled_pkg="fake_compiled", registry_path=str(registry))


def test_dict_result_becomes_guardrail_result(tmp_path, fake_pkg):
    write_module(fake_pkg, "a_v1", """
        def check(state):
            return {"action": "WARN", "summary": "careful", "violated_rules": ["Rule 1"]}
    """)
    engine = make_engine(tmp_path, write_registry(tmp_path, {"a": "a_v1"}))

    result = engine.check("a", {})

    assert isinstance(result, GuardrailResult)
    assert (result.action, result.summary, result.violated_rules) == ("WARN", "careful", ["Rule 1"])


def test_state_is_passed_to_the_compiled_check(tmp_path, fake_pkg):
    write_module(fake_pkg, "a_v1", """
        def check(state):
            n = sum(state.get("cart", {}).values())
            return {"action": "BLOCK" if n > 2 else "ALLOW", "summary": str(n)}
    """)
    engine = make_engine(tmp_path, write_registry(tmp_path, {"a": "a_v1"}))

    assert engine.check("a", {"cart": {"X": 1}}).action == "ALLOW"
    assert engine.check("a", {"cart": {"X": 3}}).action == "BLOCK"


def test_switching_the_registry_hot_swaps_the_version(tmp_path, fake_pkg):
    write_module(fake_pkg, "a_v1", 'def check(state): return {"action": "ALLOW", "summary": "v1"}')
    write_module(fake_pkg, "a_v2", 'def check(state): return {"action": "BLOCK", "summary": "v2"}')
    registry = write_registry(tmp_path, {"a": "a_v1"})
    engine = make_engine(tmp_path, registry)

    assert engine.check("a", {}).summary == "v1"

    write_registry(tmp_path, {"a": "a_v2"})

    assert engine.check("a", {}).summary == "v2"


def test_missing_registry_file(tmp_path, fake_pkg):
    engine = make_engine(tmp_path, tmp_path / "nope.json")
    with pytest.raises(FileNotFoundError):
        engine.check("a", {})


def test_agent_without_an_active_version(tmp_path, fake_pkg):
    engine = make_engine(tmp_path, write_registry(tmp_path, {"other": "x_v1"}))
    with pytest.raises(KeyError):
        engine.check("a", {})


def test_check_returning_something_else_is_rejected(tmp_path, fake_pkg):
    write_module(fake_pkg, "a_v1", 'def check(state): return "ALLOW"')
    engine = make_engine(tmp_path, write_registry(tmp_path, {"a": "a_v1"}))
    with pytest.raises(TypeError):
        engine.check("a", {})


def test_committed_customer_guardrails_reject_bad_ids():
    """Smoke test of the compiled artifact in the repo (these paths never reach the database)."""
    engine = GuardrailEngine()

    for bad_id in ("", "   ", "abc", "u12"):
        result = engine.check("customer_agent", {"customer_id": bad_id})
        assert result.action in ("WARN", "BLOCK"), bad_id
