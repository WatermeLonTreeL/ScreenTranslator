# ocr_engine.py - 使用项目内置模型
import os
import shutil
import sys
import tempfile
import numpy as np
from PIL import Image
from paddleocr import PaddleOCR
import warnings

warnings.filterwarnings("ignore")


def _resolve_model_dirs(base_dir):
    """返回 (模型目录字典, 模型根目录)；没有完整模型时返回 ({}, "")"""
    bundled_root = os.path.join(base_dir, 'paddleocr_models', 'whl')
    subdirs = {
        'det_model_dir': os.path.join('det', 'ch', 'ch_PP-OCRv4_det_infer'),
        'rec_model_dir': os.path.join('rec', 'ch', 'ch_PP-OCRv4_rec_infer'),
        'cls_model_dir': os.path.join('cls', 'ch_ppocr_mobile_v2.0_cls_infer'),
    }

    if not all(os.path.isdir(os.path.join(bundled_root, p)) for p in subdirs.values()):
        return {}, ""

    model_root = bundled_root
    if not bundled_root.isascii():
        # Paddle Inference 打不开含中文等非 ASCII 字符的模型路径，复制到英文缓存目录
        candidates = []
        for env_name in ('LOCALAPPDATA', 'PUBLIC'):
            env_root = os.environ.get(env_name)
            if env_root:
                candidates.append(os.path.join(env_root, 'ScreenTranslator', 'models', 'whl'))
        candidates.append(os.path.join(tempfile.gettempdir(), 'ScreenTranslator', 'models', 'whl'))

        for cache_root in candidates:
            if os.path.abspath(cache_root).isascii():
                model_root = cache_root
                break
        else:
            print("警告: 找不到纯英文缓存目录，OCR 模型可能无法加载")

        if model_root != bundled_root and not all(
            os.path.isdir(os.path.join(model_root, p)) for p in subdirs.values()
        ):
            print(f"模型路径包含非 ASCII 字符，复制到缓存目录: {model_root}")
            shutil.copytree(bundled_root, model_root, dirs_exist_ok=True)

    return {key: os.path.join(model_root, p) for key, p in subdirs.items()}, model_root


class OCREngineError(Exception):
    """OCR 引擎不可用或识别失败"""


class OCREngine:
    def __init__(self):
        print("正在加载OCR模型...")
        self.ocr = None
        self.error = ""
        try:
            base_dir = self._get_base_dir()
            model_dirs, model_root = _resolve_model_dirs(base_dir)

            if model_dirs:
                print(f"使用本地模型: {model_root}")
            else:
                print("未找到完整本地模型，改用 PaddleOCR 默认模型")

            self.ocr = PaddleOCR(use_angle_cls=True, lang='ch', **model_dirs)
            print("OCR模型加载完成")
        except Exception as e:
            self.error = str(e)
            print(f"OCR模型加载失败: {e}")

    @staticmethod
    def _get_base_dir():
        if getattr(sys, 'frozen', False):
            # 打包后的程序，数据文件在 _MEIPASS 目录
            return getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
        # 开发环境
        return os.path.dirname(os.path.abspath(__file__))

    def recognize(self, image):
        if self.ocr is None:
            raise OCREngineError(self.error or "OCR 引擎未初始化")

        try:
            if isinstance(image, Image.Image):
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                image = np.array(image)

            result = self.ocr.ocr(image, cls=True)
        except Exception as e:
            raise OCREngineError(f"识别过程出错: {e}") from e

        texts = []
        if result and result[0]:
            for line in result[0]:
                if line and len(line) > 1:
                    text = line[1][0]
                    if text and text.strip():
                        texts.append(text.strip())

        return '\n'.join(texts) if texts else ""
