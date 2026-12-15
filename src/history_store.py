"""Small local-only translation history store."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path


class HistoryStore:
    def __init__(self, path: str | os.PathLike[str] | None = None, limit: int = 50, enabled: bool = True):
        default = Path(os.environ.get("APPDATA", Path.home())) / "ScreenTranslator" / "history.json"
        self.path = Path(path) if path else default
        self.limit = max(1, limit)
        self.enabled = enabled

    def list(self, limit: int | None = None) -> list[dict]:
        if not self.enabled or not self.path.exists():
            return []
        try:
            records = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(records, list):
                return []
        except (OSError, json.JSONDecodeError):
            return []
        return records[: limit or self.limit]

    def add(self, original: str, translated: str, engine: str) -> None:
        if not self.enabled:
            return
        records = self.list()
        records.insert(0, {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "original": original,
            "translated": translated,
            "engine": engine,
        })
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(records[: self.limit], ensure_ascii=False, indent=2), encoding="utf-8")

    def clear(self) -> None:
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        if not enabled:
            self.clear()
