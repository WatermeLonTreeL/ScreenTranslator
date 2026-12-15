"""User configuration and OS-backed credential storage."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

try:
    import keyring
except ImportError:  # Optional during source-only development.
    keyring = None


class ConfigManager:
    SERVICE_NAME = "ScreenTranslator"
    SENSITIVE_KEYS = {"api_key", "secret_key", "app_id", "password", "token"}

    def __init__(self, config_path: str | os.PathLike[str] | None = None, keyring_backend=None):
        default_path = Path(os.environ.get("APPDATA", Path.home())) / "ScreenTranslator" / "config.json"
        self.config_path = Path(config_path) if config_path else default_path
        self._keyring = keyring_backend if keyring_backend is not None else keyring

    @staticmethod
    def get_default_config() -> dict[str, Any]:
        return {
            "translation_engine": "google",
            "fallback_engines": ["google", "baidu"],
            "source_language": "auto",
            "target_language": "zh",
            "history_enabled": True,
            "font_size": 11,
            "window_position": None,
            "hotkeys": {
                "translate": "<ctrl>+<shift>+t",
                "retranslate": "<ctrl>+<shift>+r",
                "switch_engine": "<ctrl>+<shift>+e",
            },
        }

    def load(self) -> dict[str, Any]:
        config = self.get_default_config()
        if self.config_path.exists():
            try:
                saved = json.loads(self.config_path.read_text(encoding="utf-8"))
                self._merge(config, saved)
            except (OSError, json.JSONDecodeError):
                pass
        return config

    def save(self, config: dict[str, Any]) -> None:
        cleaned = self._remove_sensitive(config)
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(
            json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def set_credential(self, engine: str, values: dict[str, str]) -> None:
        if self._keyring is None:
            raise RuntimeError("keyring is not installed")
        for name, value in values.items():
            if name in self.SENSITIVE_KEYS and value:
                self._keyring.set_password(self._credential_name(engine, name), "default", value)

    def get_credential(self, engine: str) -> dict[str, str]:
        if self._keyring is None:
            return {}
        result = {}
        for name in self.SENSITIVE_KEYS:
            value = self._keyring.get_password(self._credential_name(engine, name), "default")
            if value:
                result[name] = value
        return result

    def _credential_name(self, engine: str, name: str) -> str:
        return f"{self.SERVICE_NAME}:{engine}:{name}"

    @classmethod
    def _remove_sensitive(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {
                key: cls._remove_sensitive(item)
                for key, item in value.items()
                if key.lower() not in cls.SENSITIVE_KEYS
            }
        if isinstance(value, list):
            return [cls._remove_sensitive(item) for item in value]
        return copy.deepcopy(value)

    @classmethod
    def _merge(cls, target: dict[str, Any], saved: dict[str, Any]) -> None:
        for key, value in saved.items():
            if key.lower() in cls.SENSITIVE_KEYS:
                continue
            if isinstance(value, dict) and isinstance(target.get(key), dict):
                cls._merge(target[key], value)
            else:
                target[key] = value
