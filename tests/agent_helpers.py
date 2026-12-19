"""Helpers for driving the console agents without a terminal, a database or guardrails."""
from guardrail_engine.result import GuardrailResult


def result(action, summary="summary"):
    return GuardrailResult(action=action, summary=summary)


class FakeGuardrails:
    """Returns the queued results in order; fails loudly if checked more often than expected."""

    def __init__(self, *results):
        self.results = list(results)
        self.checked = []

    def check(self, agent_key, state):
        self.checked.append(agent_key)
        return self.results.pop(0)


def script_input(monkeypatch, *answers):
    """Make input() return the answers in order; running out raises StopIteration."""
    queue = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(queue))
