# screenshot.py - 优化版
import tkinter as tk
from PIL import ImageGrab

class EnhancedScreenSelector:
    def __init__(self):
        self.start_x = None
        self.start_y = None
        self.rect = None
        self.selection_made = False
        self.final_region = None
        self.root = None
        
    def start_selection(self):
        """启动选区界面"""
        print("创建选区窗口...")
        
        # 如果之前有残留的root，先销毁
        if self.root:
            try:
                self.root.destroy()
            except:
                pass
        
        self.selection_made = False
        self.final_region = None
        
        self.root = tk.Toplevel()
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-alpha', 0.3)
        self.root.attributes('-topmost', True)
        self.root.configure(bg='black')
        
        # 创建画布
        self.canvas = tk.Canvas(
            self.root, 
            highlightthickness=0,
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
        
        # 提示信息
        hint = tk.Label(
            self.root,
            text="拖拽框选区域 | Enter确认 | Esc取消",
            font=("Microsoft YaHei", 12),
            bg='#2d2d2d',
            fg='white',
            padx=20,
            pady=10
        )
        hint.place(relx=0.5, rely=0.05, anchor='n')
        
        print("选区窗口已显示，请框选区域...")
        
        # 等待窗口关闭
        self.root.wait_window()
        
        print(f"选区完成，selection_made={self.selection_made}")
        
        if self.selection_made and self.final_region:
            return self.capture_region()
        return None
    
    def on_press(self, event):
        """鼠标按下"""
        self.start_x = event.x
        self.start_y = event.y
        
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
        # 保存选区
        self.final_region = [
            min(self.start_x, event.x),
            min(self.start_y, event.y),
            max(self.start_x, event.x),
            max(self.start_y, event.y)
        ]
        
        # 更新外观
        if self.rect:
            self.canvas.itemconfig(self.rect, outline='#00ff00', width=2)
    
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
    
    def capture_region(self):
        """截取选区图像"""
        if self.final_region:
            print(f"正在截图: {self.final_region}")
            try:
                screenshot = ImageGrab.grab(bbox=self.final_region)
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