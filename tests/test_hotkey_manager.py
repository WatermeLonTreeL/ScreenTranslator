from src.hotkey_manager import HotkeyManager


class FakeHotkeys:
    def __init__(self, bindings):
        self.bindings = bindings
        self.started = False

    def start(self):
        if any(binding == "bad" for binding in self.bindings):
            raise RuntimeError("occupied")
        self.started = True

    def stop(self):
        self.started = False


def test_disabled_and_duplicate_bindings_are_rejected():
    manager = HotkeyManager(hotkeys_factory=FakeHotkeys)

    result = manager.register({"translate": "same", "retranslate": "same", "switch_engine": None})

    assert result == {"translate": False, "retranslate": False, "switch_engine": True}


def test_registration_failure_is_reported_per_binding_group():
    manager = HotkeyManager(hotkeys_factory=FakeHotkeys)

    result = manager.register({"translate": "bad"})

    assert result == {"translate": False}
