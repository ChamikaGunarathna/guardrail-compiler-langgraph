import core.state as state_module


class Capture:
    def __init__(self):
        self.messages = []

    def info(self, message):
        self.messages.append(message)


def test_snapshot_includes_flow_control(monkeypatch):
    capture = Capture()
    monkeypatch.setattr(state_module, "logger", capture)

    state_module.print_state("shopping", {"cart": {"A101": 2}, "next_action": "checkout"})

    snapshot = capture.messages[0]
    assert "Flow Control:" in snapshot
    assert "next_action: checkout" in snapshot
    assert "A101: 2" in snapshot


def test_snapshot_without_flow_control_omits_the_section(monkeypatch):
    capture = Capture()
    monkeypatch.setattr(state_module, "logger", capture)

    state_module.print_state("customer", {"customer_id": "u001"})

    assert "Flow Control:" not in capture.messages[0]
