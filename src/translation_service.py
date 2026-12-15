"""Engine-independent translation orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TranslationResult:
    success: bool
    translated: str = ""
    engine: str = "none"
    error: str | None = None


class TranslationService:
    def __init__(self, engines: dict[str, Any], current_engine: str = "google", fallback_order=None):
        self.engines = dict(engines)
        self.current_engine = current_engine
        self.fallback_order = list(fallback_order or [])
        self.cache: dict[tuple[str, str, str, str], TranslationResult] = {}

    def available_engines(self) -> list[str]:
        return list(self.engines)

    def switch_engine(self, engine: str) -> bool:
        if engine not in self.engines:
            return False
        self.current_engine = engine
        return True

    def translate(self, text: str, engine: str | None = None, from_lang: str = "auto", to_lang: str = "zh", cancel_event=None) -> TranslationResult:
        if cancel_event and cancel_event.is_set():
            return TranslationResult(False, engine="none", error="cancelled")

        requested = engine or self.current_engine
        cache_key = (text, requested, from_lang, to_lang)
        if cache_key in self.cache:
            return self.cache[cache_key]

        candidates = []
        for name in [requested, *self.fallback_order]:
            if name in self.engines and name not in candidates:
                candidates.append(name)

        last = TranslationResult(False, engine="none", error="no translation engine available")
        for name in candidates:
            if cancel_event and cancel_event.is_set():
                return TranslationResult(False, engine="none", error="cancelled")
            raw = self.engines[name].translate(text, from_lang, to_lang, cancel_event)
            result = TranslationResult(
                success=bool(raw.get("success")),
                translated=raw.get("translated", ""),
                engine=raw.get("engine", name),
                error=raw.get("error"),
            )
            if result.success:
                self.cache[cache_key] = result
                if len(self.cache) > 100:
                    self.cache.pop(next(iter(self.cache)))
                return result
            if result.error == "cancelled":
                return result
            last = result
        return last
