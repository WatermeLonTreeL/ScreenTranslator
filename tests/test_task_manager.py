import threading
import time

from src.task_manager import TaskManager


def test_new_task_cancels_old_and_only_current_task_publishes():
    manager = TaskManager()
    started = threading.Event()
    results = []

    def old_task(cancel_event):
        started.set()
        while not cancel_event.is_set():
            time.sleep(0.001)
        return "old"

    manager.start(old_task, on_success=results.append)
    assert started.wait(1)
    manager.start(lambda cancel_event: "new", on_success=results.append)
    time.sleep(0.05)
    manager.shutdown()

    assert results == ["new"]
