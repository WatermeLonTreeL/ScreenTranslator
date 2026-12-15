# overlay.py - 添加加载动画
import ctypes
import tkinter as tk

class SmartOverlay:
    def __init__(self):
        self._close_callback = None
        self.window = None
        self.is_visible = False
        self.selection_region = None
        self._wheel_bound = False
        
        self.WIN_WIDTH = 360
        self.TITLE_HEIGHT = 30
        self.BTN_HEIGHT = 35
        self.MAX_CONTENT_H = 400
        self.PAD = 10
        
        self.BG = '#2d2d2d'
        self.FG = '#ffffff'
        self.ACCENT = '#4a9eff'
        self.TITLE_BG = '#1e1e1e'
        self.SCROLL_BG = '#1e1e1e'
        self.SCROLL_FG = '#555555'
        self.BTN_BG = '#3d3d3d'
        self.SUBTLE = '#888888'
        self.LABEL = '#aaaaaa'
        
        self._loading = False
        self._dot_count = 0
        self._load_anim_id = None
        self._original_text = ""
        self._translated_text = ""
        
        self.create_window()
    
    def create_window(self):
        self.window = tk.Toplevel()
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.attributes('-topmost', True)
        self.window.attributes('-alpha', 0.95)
        self.window.configure(bg=self.BG)
        
        # 标题栏
        self.title_bar = tk.Frame(self.window, bg=self.TITLE_BG, height=self.TITLE_HEIGHT)
        self.title_bar.pack(fill=tk.X, side=tk.TOP)
        self.title_bar.pack_propagate(False)
        
        self.engine_label = tk.Label(
            self.title_bar, text="",
            font=("Microsoft YaHei", 9),
            bg=self.TITLE_BG, fg=self.ACCENT, padx=10
        )
        self.engine_label.pack(side=tk.LEFT)
        
        close_btn = tk.Label(
            self.title_bar, text="✕",
            font=("Arial", 12),
            bg=self.TITLE_BG, fg=self.FG, padx=12, cursor='hand2'
        )
        close_btn.pack(side=tk.RIGHT)
        close_btn.bind('<Button-1>', lambda e: self._on_close())
        
        self.title_bar.bind('<Button-1>', self._start_drag)
        self.title_bar.bind('<B1-Motion>', self._do_drag)
        
        # 内容区
        self.outer_content = tk.Frame(self.window, bg=self.BG)
        self.outer_content.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
        
        self.canvas = tk.Canvas(self.outer_content, bg=self.BG, highlightthickness=0, bd=0)
        self.text_container = tk.Frame(self.canvas, bg=self.BG)
        self.canvas.create_window((0, 0), window=self.text_container, anchor='nw', tags='text_frame')
        
        # 状态标签
        self.status_label = tk.Label(
            self.text_container, text="",
            font=("Microsoft YaHei", 12),
            bg=self.BG, fg=self.ACCENT,
            wraplength=310, justify=tk.CENTER
        )
        
        self.source_label = tk.Label(
            self.text_container, text="",
            font=("Microsoft YaHei", 10),
            bg=self.BG, fg=self.SUBTLE,
            wraplength=310, justify=tk.LEFT, anchor='w'
        )
        
        self.sep = tk.Frame(self.text_container, bg='#444444', height=1)
        
        self.trans_label = tk.Label(
            self.text_container, text="",
            font=("Microsoft YaHei", 11),
            bg=self.BG, fg=self.FG,
            wraplength=310, justify=tk.LEFT, anchor='w'
        )
        
        self.trans_label.bind('<Double-Button-1>', lambda e: self._retranslate())
        
        # 滚动条
        self.scrollbar = tk.Canvas(self.outer_content, width=8, bg=self.SCROLL_BG, highlightthickness=0, bd=0)
        self.scrollbar.bind('<Button-1>', self._scrollbar_click)
        self.scrollbar.bind('<B1-Motion>', self._scrollbar_drag)
        
        # 按钮
        self.btn_bar = tk.Frame(self.window, bg=self.BG, height=self.BTN_HEIGHT)
        self.btn_bar.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=(0, 10))
        self.btn_bar.pack_propagate(False)
        
        self.copy_btn = self._make_btn("📋 复制", self._copy)
        self.copy_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.retrans_btn = self._make_btn("🔄 重译", None)
        self.retrans_btn.pack(side=tk.LEFT, padx=5)
        
        self.switch_btn = self._make_btn("🔀 换引擎", None)
        self.switch_btn.pack(side=tk.LEFT, padx=5)
        self.settings_btn = self._make_btn("设置", None)
        self.settings_btn.pack(side=tk.LEFT, padx=5)
        
        self._bind_wheel_once()
    
    def _can_scroll(self):
        bbox = self.canvas.bbox('all')
        if not bbox:
            return False
        total_h = bbox[3] - bbox[1]
        canvas_h = self.canvas.winfo_height()
        return total_h > canvas_h + 1
    
    def _on_close(self):
        """关闭按钮点击"""
        if self._close_callback:
            self._close_callback()
        self.hide()

    def set_close_callback(self, cb):
        """设置关闭回调"""
        self._close_callback = cb
    
    def _bind_wheel_once(self):
        if self._wheel_bound:
            return
        
        def on_wheel(event):
            if not self._can_scroll():
                return
            if hasattr(event, 'delta'):
                self.canvas.yview_scroll(int(-event.delta / 120), "units")
            elif event.num == 4:
                self.canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                self.canvas.yview_scroll(1, "units")
            else:
                return
            self._draw_scrollbar()
            return 'break'
        
        self.window.bind('<MouseWheel>', on_wheel, add='+')
        self.window.bind('<Button-4>', on_wheel, add='+')
        self.window.bind('<Button-5>', on_wheel, add='+')
        self._wheel_bound = True
    
    def _scrollbar_click(self, event):
        if not self._can_scroll():
            return
        scrollbar_h = self.scrollbar.winfo_height()
        if scrollbar_h <= 0:
            return
        self.canvas.yview_moveto(event.y / scrollbar_h)
        self._draw_scrollbar()
    
    def _scrollbar_drag(self, event):
        if not self._can_scroll():
            return
        scrollbar_h = self.scrollbar.winfo_height()
        if scrollbar_h <= 0:
            return
        self.canvas.yview_moveto(max(0, min(1, event.y / scrollbar_h)))
        self._draw_scrollbar()
    
    def _draw_scrollbar(self):
        self.scrollbar.delete('all')
        if not self._can_scroll():
            return
        scrollbar_h = self.scrollbar.winfo_height()
        if scrollbar_h < 10:
            return
        view_start, view_end = self.canvas.yview()
        slider_h = max(30, (view_end - view_start) * scrollbar_h)
        slider_y = max(0, min(view_start * scrollbar_h, scrollbar_h - slider_h))
        self.scrollbar.create_rectangle(1, slider_y, 7, slider_y + slider_h, fill=self.SCROLL_FG, outline='')
    
    def _make_btn(self, text, cmd):
        btn = tk.Label(
            self.btn_bar, text=text,
            font=("Microsoft YaHei", 9),
            bg=self.BTN_BG, fg=self.FG,
            padx=10, pady=3, cursor='hand2'
        )
        if cmd:
            btn.bind('<Button-1>', lambda e: cmd())
        btn.bind('<Enter>', lambda e: btn.configure(bg='#4d4d4d'))
        btn.bind('<Leave>', lambda e: btn.configure(bg=self.BTN_BG))
        return btn
    
    def show_loading(self, engine, region):
        """显示加载状态"""
        self.selection_region = region
        self._loading = True
        self._original_text = ""
        self._translated_text = ""
        
        # 隐藏内容标签
        self.source_label.pack_forget()
        self.sep.pack_forget()
        self.trans_label.pack_forget()
        
        # 显示加载动画
        self.status_label.pack(fill=tk.X, padx=10, pady=30)
        self._dot_count = 0
        self._animate_loading()
        
        self.engine_label.config(text=f" {engine}")
        
        # 计算窗口大小（加载时较小）
        show_h = 100
        total_h = self.TITLE_HEIGHT + show_h + self.BTN_HEIGHT + 10
        
        self.window.geometry(f"{self.WIN_WIDTH}x{total_h}")
        self.scrollbar.place_forget()
        self.canvas.place(x=self.PAD, y=0, width=self.WIN_WIDTH - self.PAD * 2, height=show_h)
        
        x, y = self._calc_pos(region, self.WIN_WIDTH, total_h)
        self.window.geometry(f"{self.WIN_WIDTH}x{total_h}+{x}+{y}")
        
        self.window.deiconify()
        self.window.lift()
        self.is_visible = True
    
    def _animate_loading(self):
        """加载动画"""
        if not self._loading:
            return
        
        dots = "." * (self._dot_count + 1)
        spaces = " " * (3 - self._dot_count)
        self.status_label.config(text=f"🔍 识别中{dots}{spaces}")
        self._dot_count = (self._dot_count + 1) % 3
        self._load_anim_id = self.window.after(400, self._animate_loading)
    
    def update_ocr_done(self, text):
        """OCR完成，更新为翻译中"""
        if self._load_anim_id:
            self.window.after_cancel(self._load_anim_id)
        
        # 显示原文
        self._original_text = text
        self._translated_text = ""
        self.status_label.pack_forget()
        self.source_label.config(text=f"📄 {text}")
        self.source_label.pack(fill=tk.X, padx=10, pady=(10, 0))
        self.sep.pack(fill=tk.X, padx=10, pady=8)
        
        # 翻译中动画
        self.trans_label.config(text="", fg=self.ACCENT)
        self.trans_label.pack(fill=tk.X, padx=10, pady=(0, 10))
        self._dot_count = 0
        self._animate_translating()
        
        # 调整窗口
        self._resize_window()
    
    def _animate_translating(self):
        """翻译中动画"""
        if not self._loading:
            return
        
        dots = "." * (self._dot_count + 1)
        spaces = " " * (3 - self._dot_count)
        self.trans_label.config(text=f"🌐 翻译中{dots}{spaces}")
        self._dot_count = (self._dot_count + 1) % 3
        self._load_anim_id = self.window.after(400, self._animate_translating)
    
    def show_translation(self, original, translated, engine, region):
        """显示完整翻译结果"""
        self._loading = False
        if self._load_anim_id:
            self.window.after_cancel(self._load_anim_id)
        
        self.selection_region = region
        self.engine_label.config(text=f" {engine}")
        self._original_text = original
        self._translated_text = translated

        # 从加载态直接跳到结果时，内容标签可能还没被 pack
        self.status_label.pack_forget()
        if not self.source_label.winfo_manager():
            self.source_label.pack(fill=tk.X, padx=10, pady=(10, 0))
        if not self.sep.winfo_manager():
            self.sep.pack(fill=tk.X, padx=10, pady=8)
        if not self.trans_label.winfo_manager():
            self.trans_label.pack(fill=tk.X, padx=10, pady=(0, 10))

        self.source_label.config(text=f"📄 {original}", fg=self.SUBTLE)
        self.trans_label.config(text=f"🌐 {translated}", fg=self.FG)
        
        self._resize_window()
        self._draw_scrollbar()
    
    def _resize_window(self):
        """根据内容调整窗口大小"""
        self.text_container.update_idletasks()
        content_w = self.text_container.winfo_reqwidth()
        content_h = self.text_container.winfo_reqheight()
        
        show_h = min(content_h, self.MAX_CONTENT_H)
        need_scroll = content_h > self.MAX_CONTENT_H
        total_h = self.TITLE_HEIGHT + show_h + self.BTN_HEIGHT + 10
        
        if need_scroll:
            canvas_width = self.WIN_WIDTH - self.PAD * 2 - 12
            scrollbar_x = self.WIN_WIDTH - self.PAD - 8
            self.scrollbar.place(x=scrollbar_x, y=0, width=8, height=show_h)
        else:
            canvas_width = self.WIN_WIDTH - self.PAD * 2
            self.scrollbar.place_forget()
        
        self.canvas.place(x=self.PAD, y=0, width=canvas_width, height=show_h)
        self.canvas.configure(scrollregion=(0, 0, canvas_width, content_h))
        self.canvas.itemconfig('text_frame', width=canvas_width)
        self.canvas.yview_moveto(0)
        
        x, y = self._calc_pos(self.selection_region, self.WIN_WIDTH, total_h)
        self.window.geometry(f"{self.WIN_WIDTH}x{total_h}+{x}+{y}")
    
    def _calc_pos(self, region, w, h):
        if not region:
            return 100, 100
        x1, y1, x2, y2 = region
        left, top, right, bottom = self._screen_bounds()
        if x2 + w + 10 <= right:
            return (x2 + 10, max(top, min(y1, bottom - h)))
        if y2 + h + 10 <= bottom:
            return (x1, y2 + 10)
        if x1 - w - 10 >= left:
            return (x1 - w - 10, max(top, min(y1, bottom - h)))
        if y1 - h - 10 >= top:
            return (x1, y1 - h - 10)
        return (max(left, right - w - 10), max(top, bottom - h - 10))

    def _screen_bounds(self):
        """返回虚拟桌面（所有显示器）的 (left, top, right, bottom)"""
        try:
            user32 = ctypes.windll.user32
            left = user32.GetSystemMetrics(76)
            top = user32.GetSystemMetrics(77)
            width = user32.GetSystemMetrics(78)
            height = user32.GetSystemMetrics(79)
            if width > 0 and height > 0:
                return left, top, left + width, top + height
        except Exception:
            pass
        return 0, 0, self.window.winfo_screenwidth(), self.window.winfo_screenheight()
    
    def _start_drag(self, event):
        self._dx = event.x
        self._dy = event.y
    
    def _do_drag(self, event):
        x = self.window.winfo_x() + event.x - self._dx
        y = self.window.winfo_y() + event.y - self._dy
        self.window.geometry(f"+{x}+{y}")
    
    def hide(self):
        self._loading = False
        if self._load_anim_id:
            self.window.after_cancel(self._load_anim_id)
        self.window.withdraw()
        self.is_visible = False
    
    def _copy(self):
        text = self._translated_text
        if not text:
            return
        self.window.clipboard_clear()
        self.window.clipboard_append(text)
        self.copy_btn.config(text='✅ 已复制', fg='#00ff00')
        self.window.after(1500, lambda: self.copy_btn.config(text='📋 复制', fg=self.FG))
    
    def _retranslate(self):
        pass
    
    def set_retranslate_callback(self, cb):
        self.retrans_btn.bind('<Button-1>', lambda e: cb())
        self._retranslate = cb
    
    def set_switch_engine_callback(self, cb):
        self.switch_btn.bind('<Button-1>', lambda e: cb())

    def set_settings_callback(self, cb):
        self.settings_btn.bind('<Button-1>', lambda e: cb())
