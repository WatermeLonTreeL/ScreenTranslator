"""Configurable global hotkey registration."""

from __future__ import annotations


class HotkeyManager:
    def __init__(self, callbacks=None, hotkeys_factory=None):
        self.callbacks = callbacks or {}
        self._factory = hotkeys_factory or self._default_factory
        self._hotkeys = None
        self.bindings = {}

    @staticmethod
    def _default_factory(bindings):
        from pynput import keyboard

        return keyboard.GlobalHotKeys(bindings)

    def register(self, bindings: dict[str, str | None]) -> dict[str, bool]:
        self.unregister_all()
        result = {name: True for name, value in bindings.items() if not value}
        active = {name: value for name, value in bindings.items() if value}
        seen = set()
        duplicate_names = set()
        owners = {}
        for name, value in active.items():
            if value in seen:
                duplicate_names.add(name)
                duplicate_names.add(owners[value])
            else:
                owners[value] = name
            seen.add(value)
        for name in duplicate_names:
            result[name] = False
        active = {name: value for name, value in active.items() if name not in duplicate_names}
        if not active:
            self.bindings = dict(bindings)
            result.update({name: False for name in bindings if name not in result})
            return result

        callback_bindings = {
            value: self.callbacks.get(name, lambda: None)
            for name, value in active.items()
        }
        try:
            self._hotkeys = self._factory(callback_bindings)
            self._hotkeys.start()
        except Exception:
            self._hotkeys = None
            result.update({name: False for name in active})
            self.bindings = dict(bindings)
            return result
        result.update({name: True for name in active})
        self.bindings = dict(bindings)
        return result

    def unregister_all(self) -> None:
        if self._hotkeys is not None:
            try:
                self._hotkeys.stop()
            finally:
                self._hotkeys = None

    def update(self, name: str, binding: str | None) -> bool:
        updated = dict(self.bindings)
        updated[name] = binding
        return self.register(updated).get(name, False)
