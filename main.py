# main.py - 关闭弹窗时取消翻译
import tkinter as tk
import sys
import warnings

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", message=".*protected namespace.*")

from screenshot import (
    EnhancedScreenSelector,
    enable_dpi_awareness,
    apply_tk_dpi_scaling,
)
from ocr_engine import OCREngine, OCREngineError
from translator import MultiEngineTranslator
from overlay import SmartOverlay
from src.task_manager import TaskManager
from src.config_manager import ConfigManager
from src.hotkey_manager import HotkeyManager
from src.settings_window import SettingsWindow
from src.history_store import HistoryStore

class ScreenTranslator:
    def __init__(self):
        print("正在初始化屏幕翻译器...")

        # 必须在创建任何 Tk 窗口前启用，否则高 DPI 下选区坐标与截图像素不一致
        enable_dpi_awareness()
        self.root = tk.Tk()
        self.root.withdraw()
        apply_tk_dpi_scaling(self.root)
        
        self.selector = EnhancedScreenSelector()
        self.ocr = OCREngine()
        self.translator = MultiEngineTranslator()
        self.overlay = SmartOverlay()
        self.config_manager = ConfigManager()
        self.history = HistoryStore(enabled=self.config_manager.load().get("history_enabled", True))
        self.hotkey_manager = HotkeyManager(callbacks={
            "translate": self.on_translate_hotkey,
            "retranslate": self.force_retranslate,
            "switch_engine": self.switch_engine_only,
        })
        
        self.current_original = ""
        self.current_selection = None
        self.current_screenshot = None
        
        self.is_selecting = False
        
        # 取消机制
        self.task_manager = TaskManager()
        
        self.overlay.set_retranslate_callback(self.retranslate_from_overlay)
        self.overlay.set_switch_engine_callback(self.switch_engine_from_overlay)
        self.overlay.set_settings_callback(self.open_settings)
        self.overlay.set_close_callback(self.on_overlay_close)  # 新增
        
        self.setup_hotkeys()
        
        print("屏幕翻译器已启动！")
        print("=" * 50)
        print("Ctrl+Shift+T - 框选翻译")
        print("Ctrl+Shift+R - 重译")
        print("Ctrl+Shift+E - 切换引擎")
        print("=" * 50)
    
    def setup_hotkeys(self):
        config = self.config_manager.load()
        self.hotkey_manager.register(config.get("hotkeys", {}))

    def open_settings(self):
        SettingsWindow(
            self.root,
            self.config_manager,
            self.hotkey_manager,
            self.translator,
            on_saved=self.on_settings_saved,
        )

    def on_settings_saved(self, config):
        self.translator.load_config()
        self.history.enabled = config.get("history_enabled", True)
    
    def _cancel_current(self):
        """取消当前任务"""
        print("[取消] 正在取消当前翻译任务...")
        self.task_manager.cancel_current()
        print("[取消] 翻译任务已取消")
    
    def _start_task(self, target, *args):
        """启动新任务，自动取消旧任务"""
        self.task_manager.start(target, *args)
    
    def on_overlay_close(self):
        """弹窗关闭时的回调"""
        print("[弹窗关闭] 取消正在进行的翻译...")
        self._cancel_current()
    
    def on_translate_hotkey(self):
        if self.is_selecting:
            return
        self.is_selecting = True
        self.root.after(0, self.start_selection)
    
    def start_selection(self):
        screenshot = self.selector.start_selection()
        self.is_selecting = False
        
        if not screenshot:
            return
        
        self.current_selection = self.selector.final_region
        self.current_screenshot = screenshot
        
        engine_name = self.translator.get_current_engine()
        self.overlay.show_loading(engine_name, self.current_selection)
        
        self._start_task(self._do_full_ocr_translate, screenshot)
    
    def _do_full_ocr_translate(self, cancel_event, screenshot):
        """完整流程：OCR + 翻译"""
        try:
            # OCR
            if cancel_event.is_set():
                print("[已取消] OCR被取消")
                return
            
            try:
                original_text = self.ocr.recognize(screenshot)
            except OCREngineError as e:
                print(f"OCR不可用: {e}")
                if cancel_event.is_set():
                    return
                self.current_original = ""
                self.root.after(0, lambda msg=str(e): self.overlay.show_translation(
                    "OCR识别失败", f"OCR引擎不可用: {msg}", "错误", self.current_selection
                ))
                return

            if cancel_event.is_set():
                print("[已取消] OCR完成后被取消")
                return

            if not original_text.strip():
                self.current_original = ""
                self.root.after(0, lambda: self.overlay.show_translation(
                    "未识别到文字", "请调整框选区域后重试", "提示", self.current_selection
                ))
                return
            
            self.current_original = original_text
            self.root.after(0, lambda: self.overlay.update_ocr_done(original_text))
            
            # 翻译
            if cancel_event.is_set():
                print("[已取消] 翻译前被取消")
                return
            
            result = self._do_translate(original_text, cancel_event)
            
            if cancel_event.is_set():
                print("[已取消] 翻译完成但被取消，不显示结果")
                return
            
            if result and result['success']:
                self.history.add(original_text, result['translated'], result['engine'])
                self.root.after(0, lambda r=result: self.overlay.show_translation(
                    original_text, r['translated'], r['engine'], self.current_selection
                ))
            elif result:
                self.root.after(0, lambda r=result: self.overlay.show_translation(
                    original_text, f"翻译失败: {r.get('error')}", "错误", self.current_selection
                ))
        
        except Exception as e:
            if not cancel_event.is_set():
                print(f"处理出错: {e}")
    
    def _do_translate(self, text, cancel_event):
        """执行翻译"""
        return self.translator.translate(text, cancel_flag=cancel_event)
    
    def switch_engine_from_overlay(self):
        """弹窗切换引擎"""
        if not self.current_original:
            return
        
        engines = self.translator.get_available_engines()
        current = self.translator.current_engine
        idx = engines.index(current) if current in engines else 0
        next_engine = engines[(idx + 1) % len(engines)]
        self.translator.switch_engine(next_engine)
        
        print(f"\n切换引擎: {self.translator.get_current_engine()}")
        self.overlay.update_ocr_done(self.current_original)
        
        original = self.current_original
        self._start_task(self._do_translate_only, original)
    
    def switch_engine_only(self):
        """快捷键切换引擎"""
        engines = self.translator.get_available_engines()
        current = self.translator.current_engine
        idx = engines.index(current) if current in engines else 0
        next_engine = engines[(idx + 1) % len(engines)]
        self.translator.switch_engine(next_engine)
        print(f"\n已切换到: {self.translator.get_current_engine()}")
        
        if self.overlay.is_visible and self.current_original:
            self.overlay.update_ocr_done(self.current_original)
            original = self.current_original
            self._start_task(self._do_translate_only, original)
    
    def _do_translate_only(self, cancel_event, text):
        """仅翻译"""
        if cancel_event.is_set():
            print("[已取消] 仅翻译被取消")
            return
        
        result = self._do_translate(text, cancel_event)
        
        if cancel_event.is_set():
            print("[已取消] 翻译完成但被取消")
            return
        
        if result and result['success']:
            self.root.after(0, lambda r=result: self.overlay.show_translation(
                text, r['translated'], r['engine'], self.current_selection
            ))
    
    def retranslate_from_overlay(self):
        if not self.current_selection:
            return
        self.overlay.show_loading(self.translator.get_current_engine(), self.current_selection)
        self.root.after(0, self._do_rescreenshot)
    
    def _do_rescreenshot(self):
        screenshot = self.selector.capture_region()
        if screenshot:
            self.current_screenshot = screenshot
            self._start_task(self._do_full_ocr_translate, screenshot)
    
    def force_retranslate(self):
        if not self.current_selection:
            return
        self.overlay.show_loading(self.translator.get_current_engine(), self.current_selection)
        self.root.after(0, self._do_rescreenshot)
    
    def run(self):
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            sys.exit(0)
        finally:
            self.task_manager.shutdown()

if __name__ == '__main__':
    app = ScreenTranslator()
    app.run()
