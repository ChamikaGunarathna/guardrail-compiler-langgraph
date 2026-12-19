from guardrail_engine.change_tracker import GuardrailChangeTracker


def make_tracker(tmp_path):
    rules = tmp_path / "rules"
    rules.mkdir(exist_ok=True)
    return rules, GuardrailChangeTracker(rules_dir=str(rules), cache_file=str(tmp_path / "cache" / "c.json"))


def test_new_file_needs_compile_until_marked(tmp_path):
    rules, tracker = make_tracker(tmp_path)
    (rules / "a_guardrails.txt").write_text("Rule 1")

    assert tracker.needs_compile("a") is True
    tracker.mark_compiled("a")
    assert tracker.needs_compile("a") is False


def test_editing_the_file_needs_compile_again(tmp_path):
    rules, tracker = make_tracker(tmp_path)
    path = rules / "a_guardrails.txt"
    path.write_text("Rule 1")
    tracker.mark_compiled("a")

    path.write_text("Rule 1\nRule 2")

    assert tracker.needs_compile("a") is True


def test_missing_rules_file_does_not_need_compile(tmp_path):
    _, tracker = make_tracker(tmp_path)
    assert tracker.needs_compile("ghost") is False


def test_hashes_survive_a_restart(tmp_path):
    rules, tracker = make_tracker(tmp_path)
    (rules / "a_guardrails.txt").write_text("Rule 1")
    tracker.mark_compiled("a")

    _, restarted = make_tracker(tmp_path)

    assert restarted.needs_compile("a") is False
