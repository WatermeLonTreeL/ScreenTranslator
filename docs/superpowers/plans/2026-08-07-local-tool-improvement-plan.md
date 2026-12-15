# ScreenTranslator Local Tool Improvement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将现有屏幕翻译器整理为稳定、可配置、适合长期本地使用的 Windows 工具，同时保留现有快捷键和框选翻译习惯。

**Architecture:** 保留 Tkinter、PaddleOCR 和现有翻译引擎，把配置、凭据、日志和任务生命周期抽成可测试服务。主线程只负责 UI，OCR/网络工作在线程中运行，并用任务 ID 防止过期结果覆盖新结果。

**Tech Stack:** Python 3.12、Tkinter、PaddleOCR、Pillow、requests、pynput、keyring、pytest、PyInstaller。

## Global Constraints

- 不重写为 PySide6，不引入服务端或数据库服务。
- API 密钥不写入 JSON、日志或导出配置；使用 Windows Credential Manager，通过 `keyring` 访问。
- 保留现有 Ctrl+Shift+T/R/E 默认快捷键，并允许用户修改或禁用。
- 自动化测试不得依赖真实网络、真实 API 密钥或 OCR 模型。
- 后台线程不得直接操作 Tkinter 控件；UI 更新必须回到主线程。
- 当前目录不是 Git 仓库，实施过程中不执行 Git 提交。

---

### Task 1: 建立可测试的项目基础与配置模型

**Files:**
- Create: `src/__init__.py`
- Create: `src/config_manager.py`
- Create: `src/logger.py`
- Create: `tests/conftest.py`
- Create: `tests/test_config_manager.py`
- Modify: `requirements.txt`

**Interfaces:**
- `ConfigManager.load() -> dict`
- `ConfigManager.save(config: dict) -> None`
- `ConfigManager.get_default_config() -> dict`
- `ConfigManager.set_credential(engine: str, values: dict) -> None`
- `ConfigManager.get_credential(engine: str) -> dict | None`
- `get_app_logger() -> logging.Logger`

- [ ] **Step 1: Write failing tests for default config and non-sensitive persistence**

```python
def test_default_config_has_hotkeys_and_language_defaults(tmp_path):
    manager = ConfigManager(config_path=tmp_path / "config.json")
    config = manager.load()
    assert config["source_language"] == "auto"
    assert config["target_language"] == "zh"
    assert config["hotkeys"]["translate"] == "<ctrl>+<shift>+t"

def test_save_does_not_write_credentials_to_json(tmp_path):
    manager = ConfigManager(config_path=tmp_path / "config.json")
    manager.save({"translation_engine": "baidu", "api_key": "secret"})
    assert "secret" not in (tmp_path / "config.json").read_text(encoding="utf-8")
```

- [ ] **Step 2: Run `pytest tests/test_config_manager.py -q` and confirm the tests fail because the module is missing.**
- [ ] **Step 3: Implement `ConfigManager` with `%APPDATA%\\ScreenTranslator\\config.json` as the packaged default and injectable paths for tests. Strip sensitive keys before JSON persistence. Use `keyring.set_password` and `keyring.get_password` for engine credentials.**
- [ ] **Step 4: Add rotating file logging at `%LOCALAPPDATA%\\ScreenTranslator\\logs\\app.log`, with bounded size and no text payload logging.**
- [ ] **Step 5: Add `keyring` and `pytest` to `requirements.txt`, run the focused tests, then run `python -m py_compile` on all source modules.**

### Task 2: Add translation service boundaries and reliable fallback

**Files:**
- Create: `src/translation_service.py`
- Create: `tests/test_translation_service.py`
- Modify: `translator.py`

**Interfaces:**
- `TranslationResult(success: bool, translated: str, engine: str, error: str | None)`
- `TranslationService.translate(text: str, engine: str | None = None, cancel_event=None) -> TranslationResult`
- `TranslationService.available_engines() -> list[str]`
- `TranslationService.switch_engine(engine: str) -> bool`

- [ ] **Step 1: Write failing tests for cache hits, fallback, cancellation, and credential errors.**
- [ ] **Step 2: Run `pytest tests/test_translation_service.py -q` and verify the new tests fail for missing service behavior.**
- [ ] **Step 3: Implement a service around the existing Google and Baidu engine classes, preserving the current engine names and result compatibility.**
- [ ] **Step 4: Implement bounded retry only for timeout/connection errors, no retry for invalid credentials, and fallback to the configured backup engine.**
- [ ] **Step 5: Make cache keys include text, source language, target language, and engine; cap the cache at 100 entries.**
- [ ] **Step 6: Run focused tests and then the full test suite.**

### Task 3: Add task lifecycle protection

**Files:**
- Create: `src/task_manager.py`
- Create: `tests/test_task_manager.py`
- Modify: `main.py`

**Interfaces:**
- `TaskManager.start(target: Callable, *args, on_success=None, on_error=None) -> int`
- `TaskManager.cancel_current() -> None`
- `TaskManager.is_current(task_id: int) -> bool`
- `TaskManager.shutdown() -> None`

- [ ] **Step 1: Write a failing test proving a cancelled task cannot publish a result and a later task remains current.**
- [ ] **Step 2: Run `pytest tests/test_task_manager.py -q` and confirm the expected failure.**
- [ ] **Step 3: Implement task IDs, a per-task `threading.Event`, cancellation, bounded join, and stale-result rejection.**
- [ ] **Step 4: Replace `main.py`'s shared thread and cancellation fields with `TaskManager`; route all UI callbacks through `root.after`.**
- [ ] **Step 5: Ensure overlay close and application shutdown call `TaskManager.shutdown()` without touching Tkinter from worker threads.**
- [ ] **Step 6: Run task tests and `python -m py_compile main.py src/task_manager.py`.**

### Task 4: Configurable global hotkeys and settings window

**Files:**
- Create: `src/hotkey_manager.py`
- Create: `src/settings_window.py`
- Create: `tests/test_hotkey_manager.py`
- Modify: `main.py`

**Interfaces:**
- `HotkeyManager.register(bindings: dict[str, str]) -> dict[str, bool]`
- `HotkeyManager.unregister_all() -> None`
- `HotkeyManager.update(name: str, binding: str | None) -> bool`
- `SettingsWindow(root, config_manager, hotkey_manager, translator, on_saved)`

- [ ] **Step 1: Write failing tests for default bindings, disabled bindings, duplicate binding rejection, and registration failure reporting.**
- [ ] **Step 2: Run `pytest tests/test_hotkey_manager.py -q` and confirm failure before implementation.**
- [ ] **Step 3: Implement `HotkeyManager` around `pynput.keyboard.GlobalHotKeys`, unregistering old bindings before applying new ones and returning per-binding status.**
- [ ] **Step 4: Implement a minimal Tkinter settings window with engine, language, credential fields, connection-test action, three hotkey fields, restore-defaults, save, and log-folder action.**
- [ ] **Step 5: Connect settings persistence to `ConfigManager`; never render or log the stored secret after save.**
- [ ] **Step 6: Replace hard-coded startup registration in `main.py`, preserve Ctrl+Shift+T/R/E defaults, and display a non-blocking conflict warning.**
- [ ] **Step 7: Run focused tests and a headless import/compile check for settings modules.**

### Task 5: Overlay and local history improvements

**Files:**
- Create: `src/history_store.py`
- Create: `tests/test_history_store.py`
- Modify: `overlay.py`
- Modify: `main.py`

**Interfaces:**
- `HistoryStore.add(original: str, translated: str, engine: str) -> None`
- `HistoryStore.list(limit: int = 50) -> list[dict]`
- `HistoryStore.clear() -> None`
- `HistoryStore.set_enabled(enabled: bool) -> None`

- [ ] **Step 1: Write failing tests for bounded history, clear, disabled persistence, and preservation of timestamps.**
- [ ] **Step 2: Run `pytest tests/test_history_store.py -q` and confirm failure.**
- [ ] **Step 3: Implement a local JSON history store under `%APPDATA%\\ScreenTranslator\\history.json`, capped at 50 records and disabled by configuration.**
- [ ] **Step 4: Add copy-original, copy-translation, font-size adjustment, remembered position, and a settings entry point to `SmartOverlay`.**
- [ ] **Step 5: Record only successful translations and keep history writes on the UI/application side, not inside worker threads.**
- [ ] **Step 6: Run history tests and manually inspect long-text scrolling and screen-edge placement.**

### Task 6: Packaging, documentation, and final verification

**Files:**
- Create: `tests/test_smoke.py`
- Create: `docs/LOCAL_SETUP.md`
- Modify: `ScreenTranslator.spec`
- Modify: `requirements.txt`
- Modify: `api_config.json`

- [ ] **Step 1: Write a failing smoke test that imports the application-facing modules without contacting OCR or translation services.**
- [ ] **Step 2: Run the smoke test and confirm it fails for any import/configuration gaps.**
- [ ] **Step 3: Implement lazy initialization for OCR and network clients so imports and settings screens work before models or credentials are configured.**
- [ ] **Step 4: Replace real credentials in `api_config.json` with an example-only placeholder and document first-run setup, credential storage, hotkey customization, logs, and privacy.**
- [ ] **Step 5: Update PyInstaller data/hidden-import configuration for `src` modules, keyring backends, and PaddleOCR assets.**
- [ ] **Step 6: Run the full verification sequence: `pytest -q`, `python -m py_compile main.py screenshot.py ocr_engine.py translator.py overlay.py src/*.py`, and the PyInstaller build command from the documented setup.**
- [ ] **Step 7: Record any environment-limited checks explicitly; do not claim the exe build passes unless the build command exits with code 0.**
