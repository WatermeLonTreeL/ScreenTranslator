from src.history_store import HistoryStore


def test_history_is_bounded_and_can_be_cleared(tmp_path):
    store = HistoryStore(path=tmp_path / "history.json", limit=2)
    store.add("one", "一", "google")
    store.add("two", "二", "google")
    store.add("three", "三", "baidu")

    records = store.list()

    assert [item["original"] for item in records] == ["three", "two"]
    store.clear()
    assert store.list() == []


def test_disabled_history_does_not_persist(tmp_path):
    store = HistoryStore(path=tmp_path / "history.json", enabled=False)

    store.add("one", "一", "google")

    assert store.list() == []
    assert not (tmp_path / "history.json").exists()
