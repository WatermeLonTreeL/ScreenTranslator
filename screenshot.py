# screenshot.py - 支持高 DPI 与多显示器
import ctypes
import sys
import time
import tkinter as tk
from PIL import ImageGrab

MIN_SELECTION_SIZE = 4


def enable_dpi_awareness():
    """在创建任何 Tk 窗口前调用，让 Tk 坐标等于物理像素"""
    if sys.platform != 'win32':
        return
    try:
        if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def apply_tk_dpi_scaling(root):
    """按系统 DPI 调整 Tk 字体缩放，避免高 DPI 下文字过小"""
    if sys.platform != 'win32':
        return
    try:
        dpi = ctypes.windll.user32.GetDpiForSystem()
        if dpi:
            root.tk.call('tk', 'scaling', dpi / 72.0)
    except Exception:
        pass


def get_virtual_screen_bounds():
    """返回整个虚拟桌面的 (left, top, width, height)，失败时返回 None"""
    if sys.platform != 'win32':
        return None
    try:
        user32 = ctypes.windll.user32
        left = user32.GetSystemMetrics(76)
        top = user32.GetSystemMetrics(77)
        width = user32.GetSystemMetrics(78)
        height = user32.GetSystemMetrics(79)
        if width > 0 and height > 0:
            return left, top, width, height
    except Exception:
        pass
    return None


class EnhancedScreenSelector:
    def __init__(self):
        self.start_x = None
        self.start_y = None
        self.rect = None
        self.selection_made = False
        self.final_region = None
        self.root = None
        self.hint = None
        self.origin = (0, 0)

    def start_selection(self):
        """启动选区界面"""
        print("创建选区窗口...")

        # 如果之前有残留的root，先销毁
        if self.root:
            try:
                self.root.destroy()
            except Exception:
                pass

        self.selection_made = False
        self.final_region = None

        self.root = tk.Toplevel()
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.configure(bg='black')

        # 覆盖整个虚拟桌面，而不是只覆盖主显示器
        bounds = get_virtual_screen_bounds()
        if bounds:
            vx, vy, vw, vh = bounds
        else:
            vx, vy = 0, 0
            vw = self.root.winfo_screenwidth()
            vh = self.root.winfo_screenheight()
        self.origin = (vx, vy)
        self.root.geometry(f"{vw}x{vh}+{vx}+{vy}")

        # 创建画布
        self.canvas = tk.Canvas(
            self.root,
            highlightthickness=0,
            bg='black',
            cursor='cross'
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # 绑定事件
        self.canvas.bind('<ButtonPress-1>', self.on_press)
        self.canvas.bind('<B1-Motion>', self.on_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_release)

        # 键盘快捷键
        self.root.bind('<Escape>', self.on_escape)
        self.root.bind('<Return>', self.on_confirm)

        # 提示信息显示在鼠标附近，多屏时不会跑到别的显示器
        self.hint = tk.Label(
            self.root,
            text="拖拽框选区域 | Enter确认 | Esc取消",
            font=("Microsoft YaHei", 12),
            bg='#2d2d2d',
            fg='white',
            padx=20,
            pady=10
        )
        px, py = self.root.winfo_pointerxy()
        hx = min(max(px - vx - 220, 10), max(10, vw - 460))
        hy = min(max(py - vy + 24, 10), max(10, vh - 60))
        self.hint.place(x=hx, y=hy)

        self.root.attributes('-alpha', 0.3)
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

        print("选区窗口已显示，请框选区域...")

        # 等待窗口关闭
        self.root.wait_window()

        # 等待遮罩从桌面重绘中消失，避免截到半透明黑色遮罩
        time.sleep(0.12)

        print(f"选区完成，selection_made={self.selection_made}")

        if self.selection_made and self.final_region:
            return self.capture_region()
        return None

    def on_press(self, event):
        """鼠标按下"""
        self.start_x = event.x
        self.start_y = event.y
        self.final_region = None

        # 删除旧矩形
        if self.rect:
            self.canvas.delete(self.rect)

        # 创建新矩形
        self.rect = self.canvas.create_rectangle(
            self.start_x, self.start_y,
            event.x, event.y,
            outline='#ff4444',
            width=2,
            fill='#ff4444',
            stipple='gray12'
        )

    def on_drag(self, event):
        """鼠标拖拽"""
        if self.rect:
            self.canvas.coords(
                self.rect,
                self.start_x, self.start_y,
                event.x, event.y
            )

    def on_release(self, event):
        """鼠标释放"""
        x1, x2 = sorted((self.start_x, event.x))
        y1, y2 = sorted((self.start_y, event.y))

        # 忽略误触产生的零尺寸选区
        if (x2 - x1) < MIN_SELECTION_SIZE or (y2 - y1) < MIN_SELECTION_SIZE:
            self.final_region = None
            if self.rect:
                self.canvas.delete(self.rect)
                self.rect = None
            self._set_hint("选区太小，请重新拖拽 | Enter确认 | Esc取消")
            return

        # 画布坐标转换为屏幕物理坐标
        ox, oy = self.origin
        self.final_region = [x1 + ox, y1 + oy, x2 + ox, y2 + oy]

        # 更新外观
        if self.rect:
            self.canvas.itemconfig(self.rect, outline='#00ff00', width=2)

    def _set_hint(self, text):
        if self.hint:
            self.hint.config(text=text)

    def on_escape(self, event):
        """取消操作"""
        print("选区已取消")
        self.selection_made = False
        self.root.destroy()

    def on_confirm(self, event):
        """确认选区"""
        if self.final_region:
            print(f"确认选区: {self.final_region}")
            self.selection_made = True
            self.root.destroy()
        else:
            self._set_hint("请先拖拽框选一个区域")

    def capture_region(self):
        """截取选区图像"""
        if self.final_region:
            print(f"正在截图: {self.final_region}")
            try:
                screenshot = ImageGrab.grab(
                    bbox=tuple(self.final_region),
                    all_screens=True
                )
                print(f"截图成功，尺寸: {screenshot.size}")
                return screenshot
            except Exception as e:
                print(f"截图错误: {e}")
                return None
        return None

    def load_config(self):
        return {'last_region': None, 'screen_size': None}

    def save_config(self):
        pass
