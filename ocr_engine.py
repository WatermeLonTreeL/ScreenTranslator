# ocr_engine.py - 支持本地模型
import os
import sys
import numpy as np
from PIL import Image
from paddleocr import PaddleOCR
import warnings

warnings.filterwarnings("ignore")

class OCREngine:
    def __init__(self):
        print("正在加载OCR模型...")
        try:
            # 获取程序所在目录
            if getattr(sys, 'frozen', False):
                # 打包后的exe
                base_dir = os.path.dirname(sys.executable)
            else:
                # 开发环境
                base_dir = os.path.dirname(os.path.abspath(__file__))
            
            model_dir = os.path.join(base_dir, 'paddleocr_models')
            
            if os.path.exists(model_dir):
                print(f"使用本地模型: {model_dir}")
                os.environ['PADDLEOCR_HOME'] = model_dir
            
            self.ocr = PaddleOCR(use_angle_cls=True, lang='ch')
            print("OCR模型加载完成")
        except Exception as e:
            print(f"OCR模型加载失败: {e}")
            self.ocr = None
    
    def recognize(self, image):
        if self.ocr is None:
            return "OCR引擎未初始化"
        
        try:
            if isinstance(image, Image.Image):
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                image = np.array(image)
            
            result = self.ocr.ocr(image, cls=True)
            
            texts = []
            if result and result[0]:
                for line in result[0]:
                    if line and len(line) > 1:
                        text = line[1][0]
                        if text and text.strip():
                            texts.append(text.strip())
            
            return '\n'.join(texts) if texts else ""
            
        except Exception as e:
            print(f"OCR识别错误: {e}")
            return ""