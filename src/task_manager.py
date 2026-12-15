"""Cancellation and stale-result protection for background work."""

from __future__ import annotations

import threading
from collections.abc import Callable


class TaskManager:
    def __init__(self, join_timeout: float = 1.0):
        self.join_timeout = join_timeout
        self._lock = threading.RLock()
        self._counter = 0
        self._current_id: int | None = None
        self._current_event: threading.Event | None = None
        self._current_thread: threading.Thread | None = None
        self._closed = False

    def start(self, target: Callable, *args, on_success=None, on_error=None) -> int:
        self.cancel_current()
        with self._lock:
            if self._closed:
                raise RuntimeError("task manager is shut down")
            self._counter += 1
            task_id = self._counter
            cancel_event = threading.Event()
            self._current_id = task_id
            self._current_event = cancel_event

        def run():
            try:
                result = target(cancel_event, *args)
                if self.is_current(task_id) and not cancel_event.is_set() and on_success:
                    on_success(result)
            except Exception as exc:
                if self.is_current(task_id) and not cancel_event.is_set() and on_error:
                    on_error(exc)

        thread = threading.Thread(target=run, name=f"ScreenTranslatorTask-{task_id}", daemon=True)
        with self._lock:
            self._current_thread = thread
        thread.start()
        return task_id

    def cancel_current(self) -> None:
        with self._lock:
            event = self._current_event
            thread = self._current_thread
            self._current_id = None
        if event:
            event.set()
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=self.join_timeout)

    def is_current(self, task_id: int) -> bool:
        with self._lock:
            return not self._closed and self._current_id == task_id

    def shutdown(self) -> None:
        self.cancel_current()
        with self._lock:
            self._closed = True
