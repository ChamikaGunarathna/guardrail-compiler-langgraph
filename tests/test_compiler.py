import json
from pathlib import Path

import pytest

import guardrail_engine.compiler as compiler_module
from guardrail_engine.compiler import GuardrailCompiler, UnsafeGuardrailRulesError

ROOT = Path(__file__).resolve().parent.parent

SAFE = '{"isSafe": true, "context": "All rules are safe and applicable."}'
UNSAFE = '{"isSafe": false, "context": "Rule 1 asks for a database write."}'
GOOD_CODE = (
    "def check(state):\n"
    '    return {"action": "ALLOW", "summary": "ok", "violated_rules": []}\n'
)


class ScriptedLLM:
    """Stands in for XAIClient and answers with the queued replies, in order."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = 0

    def chat(self, **kwargs):
        self.calls += 1
        return self.replies.pop(0)


@pytest.fixture
def emails(monkeypatch):
    sent = []

    async def fake_email(**kwargs):
        sent.append(kwargs)

    monkeypatch.setattr(compiler_module, "send_guardrail_violation_email", fake_email)
    return sent


@pytest.fixture
def workspace(tmp_path):
    rules = tmp_path / "rules"
    rules.mkdir()
    (rules / "demo_guardrails.txt").write_text("Rule 1: block empty carts.")
    return rules, tmp_path / "compiled"


def make_compiler(workspace, llm):
    rules, compiled = workspace
    return GuardrailCompiler(
        llm=llm,
        rules_dir=str(rules),
        compiled_dir=str(compiled),
        schema_json_path=str(ROOT / "database" / "schemas.json"),
    )


def read_registry(workspace):
    return json.loads((workspace[1] / "registry.json").read_text())


def test_compiles_a_new_version_and_records_it_in_the_registry(workspace, emails):
    compiler = make_compiler(workspace, ScriptedLLM(SAFE, GOOD_CODE))

    compiler.compile_all(["demo"])

    module = workspace[1] / "demo_guardrails_v1.py"
    assert module.read_text() == GOOD_CODE
    assert read_registry(workspace)["demo"]["active_version"] == "demo_guardrails_v1"
    assert emails == []


def test_unchanged_rules_are_not_recompiled(workspace, emails):
    llm = ScriptedLLM(SAFE, GOOD_CODE)
    compiler = make_compiler(workspace, llm)

    compiler.compile_all(["demo"])
    compiler.compile_all(["demo"])

    assert llm.calls == 2  # one safety review + one generation, nothing for the second run


def test_changed_rules_produce_the_next_version(workspace, emails):
    llm = ScriptedLLM(SAFE, GOOD_CODE, SAFE, GOOD_CODE)
    compiler = make_compiler(workspace, llm)
    compiler.compile_all(["demo"])

    (workspace[0] / "demo_guardrails.txt").write_text("Rule 1: block empty carts.\nRule 2: new rule.")
    compiler.compile_all(["demo"])

    assert (workspace[1] / "demo_guardrails_v2.py").exists()
    assert (workspace[1] / "demo_guardrails_v1.py").exists()  # old version is kept
    assert read_registry(workspace)["demo"]["active_version"] == "demo_guardrails_v2"


def test_unsafe_rules_raise_alert_and_write_nothing(workspace, emails):
    llm = ScriptedLLM(UNSAFE)
    compiler = make_compiler(workspace, llm)

    with pytest.raises(UnsafeGuardrailRulesError) as excinfo:
        compiler.compile_all(["demo"])

    assert excinfo.value.agent_key == "demo"
    assert "database write" in excinfo.value.context
    assert llm.calls == 1  # no code generation after a failed review
    assert [e["agent_key"] for e in emails] == ["demo"]
    assert not list(workspace[1].glob("demo_guardrails_v*.py"))
    assert "demo" not in (read_registry(workspace) if (workspace[1] / "registry.json").exists() else {})


def test_generated_code_with_banned_pattern_is_not_written(workspace, emails):
    bad = "import os\n" + GOOD_CODE
    compiler = make_compiler(workspace, ScriptedLLM(SAFE, bad))

    with pytest.raises(ValueError, match="banned pattern"):
        compiler.compile_all(["demo"])

    assert not list(workspace[1].glob("demo_guardrails_v*.py"))


def test_missing_rules_file_is_skipped(workspace, emails):
    llm = ScriptedLLM()
    make_compiler(workspace, llm).compile_all(["does_not_exist"])
    assert llm.calls == 0


@pytest.mark.parametrize("pattern", ["import os", "import subprocess", "import socket", "eval(", "exec(", "open("])
def test_basic_safety_checks_reject_banned_patterns(workspace, pattern):
    compiler = make_compiler(workspace, ScriptedLLM())
    with pytest.raises(ValueError, match="banned pattern"):
        compiler._basic_safety_checks(f"{pattern}\n{GOOD_CODE}")


def test_basic_safety_checks_require_a_check_function(workspace):
    compiler = make_compiler(workspace, ScriptedLLM())
    with pytest.raises(ValueError, match="check"):
        compiler._basic_safety_checks("x = 1\n")


def test_basic_safety_checks_accept_good_code(workspace):
    make_compiler(workspace, ScriptedLLM())._basic_safety_checks(GOOD_CODE)


def test_review_reply_must_be_pure_json(workspace):
    compiler = make_compiler(workspace, ScriptedLLM())
    assert compiler._parse_json_only('{"isSafe": true}') == {"isSafe": True}
    with pytest.raises(ValueError):
        compiler._parse_json_only('```json\n{"isSafe": true}\n```')


def test_next_version_scans_the_directory_when_the_registry_is_empty(workspace):
    compiler = make_compiler(workspace, ScriptedLLM())
    (workspace[1] / "demo_guardrails_v1.py").write_text("")
    (workspace[1] / "demo_guardrails_v3.py").write_text("")

    assert compiler._next_version({}, "demo") == 4
    assert compiler._next_version({}, "other") == 1


def test_prompt_tells_the_llm_to_reuse_one_mongo_client(workspace):
    prompt = make_compiler(workspace, ScriptedLLM())._build_prompt("demo", "Rule 1: x")
    assert "MongoClient ONCE at module level" in prompt
