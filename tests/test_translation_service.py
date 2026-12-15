import threading

from src.translation_service import TranslationService


class FakeEngine:
    def __init__(self, name, results):
        self.name = name
        self.results = list(results)
        self.calls = 0

    def get_name(self):
        return self.name

    def translate(self, text, from_lang="auto", to_lang="zh", cancel_flag=None):
        self.calls += 1
        return self.results.pop(0)


def test_service_falls_back_and_caches_success():
    primary = FakeEngine("primary", [{"success": False, "error": "offline", "engine": "primary"}])
    fallback = FakeEngine("fallback", [{"success": True, "translated": "你好", "engine": "fallback"}])
    service = TranslationService({"primary": primary, "fallback": fallback}, current_engine="primary", fallback_order=["fallback"])

    first = service.translate("hello")
    second = service.translate("hello")

    assert first.success is True
    assert first.translated == "你好"
    assert second.translated == "你好"
    assert fallback.calls == 1


def test_service_returns_cancelled_without_calling_engine():
    event = threading.Event()
    event.set()
    engine = FakeEngine("primary", [{"success": True, "translated": "ignored", "engine": "primary"}])
    service = TranslationService({"primary": engine}, current_engine="primary")

    result = service.translate("hello", cancel_event=event)

    assert result.success is False
    assert result.error == "cancelled"
    assert engine.calls == 0
