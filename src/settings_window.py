"""Minimal Tk settings dialog for local configuration."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox


class SettingsWindow:
    def __init__(self, root, config_manager, hotkey_manager, translator, on_saved=None):
        self.root = root
        self.config_manager = config_manager
        self.hotkey_manager = hotkey_manager
        self.translator = translator
        self.on_saved = on_saved
        self.window = tk.Toplevel(root)
        self.window.title("ScreenTranslator 设置")
        self.window.resizable(False, False)
        self.entries = {}
        self._build()

    def _build(self):
        config = self.config_manager.load()
        fields = [
            ("source_language", "源语言", config.get("source_language", "auto")),
            ("target_language", "目标语言", config.get("target_language", "zh")),
            ("translate", "框选快捷键", config["hotkeys"].get("translate")),
            ("retranslate", "重译快捷键", config["hotkeys"].get("retranslate")),
            ("switch_engine", "切换引擎快捷键", config["hotkeys"].get("switch_engine")),
            ("baidu_app_id", "百度 App ID", ""),
            ("baidu_secret_key", "百度 Secret Key", ""),
        ]
        credentials = self.config_manager.get_credential("baidu")
        values = {"baidu_app_id": credentials.get("app_id", ""), "baidu_secret_key": credentials.get("secret_key", "")}
        for row, (name, label, value) in enumerate(fields):
            tk.Label(self.window, text=label, anchor="w", width=18).grid(row=row, column=0, padx=8, pady=5)
            entry = tk.Entry(self.window, width=34, show="*" if "secret" in name else "")
            entry.insert(0, values.get(name, value))
            entry.grid(row=row, column=1, padx=8, pady=5)
            self.entries[name] = entry
        tk.Button(self.window, text="恢复默认快捷键", command=self._restore_hotkeys).grid(row=len(fields), column=0, padx=8, pady=8)
        tk.Button(self.window, text="保存", command=self._save).grid(row=len(fields), column=1, sticky="e", padx=8, pady=8)

    def _restore_hotkeys(self):
        defaults = self.config_manager.get_default_config()["hotkeys"]
        for name, value in defaults.items():
            self.entries[name].delete(0, tk.END)
            self.entries[name].insert(0, value)

    def _save(self):
        config = self.config_manager.load()
        config["source_language"] = self.entries["source_language"].get().strip() or "auto"
        config["target_language"] = self.entries["target_language"].get().strip() or "zh"
        config["hotkeys"] = {
            name: self.entries[name].get().strip() or None
            for name in ("translate", "retranslate", "switch_engine")
        }
        status = self.hotkey_manager.register(config["hotkeys"])
        self.config_manager.save(config)
        credentials = {
            "app_id": self.entries["baidu_app_id"].get().strip(),
            "secret_key": self.entries["baidu_secret_key"].get().strip(),
        }
        if any(credentials.values()):
            try:
                self.config_manager.set_credential("baidu", credentials)
            except RuntimeError as exc:
                messagebox.showerror("设置失败", str(exc), parent=self.window)
                return
        failed = [name for name, ok in status.items() if not ok]
        if failed:
            messagebox.showwarning("快捷键冲突", "以下快捷键注册失败：" + ", ".join(failed), parent=self.window)
        if self.on_saved:
            self.on_saved(config)
        self.window.destroy()
