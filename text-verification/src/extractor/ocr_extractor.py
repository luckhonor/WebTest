"""OCR文本提取器 - 从页面截图提取文本（备用方案）"""

import os
from typing import Dict, List, Optional
from dataclasses import dataclass

try:
    from paddleocr import PaddleOCR
    HAS_PADDLEOCR = True
except ImportError:
    HAS_PADDLEOCR = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


@dataclass
class OCRResult:
    """OCR识别结果"""
    text: str
    confidence: float
    bbox: List[int]  # [x1, y1, x2, y2]


class OCRTextExtractor:
    """使用PaddleOCR从截图提取文本"""

    def __init__(self, lang: str = 'en'):
        """
        初始化OCR提取器

        Args:
            lang: 语言代码
                - 'en': 英语
                - 'ar': 阿拉伯语
                - 'ch': 中文
        """
        if not HAS_PADDLEOCR:
            raise ImportError("PaddleOCR未安装，请运行: pip install paddleocr paddlepaddle")

        # 语言映射到PaddleOCR支持的代码
        lang_map = {
            'en': 'en',
            'ar': 'ar',  # 阿拉伯语
            'ch': 'ch',
            'en_ar': 'en_ar'  # 英语+阿拉伯语混合
        }

        ocr_lang = lang_map.get(lang, 'en')
        self.ocr = PaddleOCR(lang=ocr_lang, show_log=False)
        self.lang = lang

    def extract_from_image(self, image_path: str) -> List[OCRResult]:
        """
        从图片提取文本

        Args:
            image_path: 图片文件路径

        Returns:
            OCR识别结果列表
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"图片文件不存在: {image_path}")

        results = self.ocr.ocr(image_path, cls=True)

        ocr_results = []
        if results and results[0]:
            for line in results[0]:
                bbox = line[0]  # 坐标框
                text_info = line[1]  # (文本, 置信度)
                text = text_info[0]
                confidence = text_info[1]

                ocr_results.append(OCRResult(
                    text=text,
                    confidence=confidence,
                    bbox=[int(bbox[0][0]), int(bbox[0][1]),
                          int(bbox[2][0]), int(bbox[2][1])]
                ))

        return ocr_results

    def extract_text_content(self, image_path: str,
                             min_confidence: float = 0.8) -> str:
        """
        提取图片中的纯文本内容（按位置排序）

        Args:
            image_path: 图片文件路径
            min_confidence: 最小置信度阈值

        Returns:
            提取的文本字符串
        """
        results = self.extract_from_image(image_path)

        # 过滤低置信度结果
        filtered = [r for r in results if r.confidence >= min_confidence]

        # 按Y坐标排序（从上到下）
        filtered.sort(key=lambda r: r.bbox[1])

        # 拼接文本
        lines = [r.text for r in filtered]
        return '\n'.join(lines)

    def extract_region_text(self, image_path: str,
                            region: tuple = None) -> str:
        """
        提取指定区域的文本

        Args:
            image_path: 图片文件路径
            region: 区域坐标 (x1, y1, x2, y2)

        Returns:
            区域内的文本
        """
        if not HAS_PIL:
            raise ImportError("PIL未安装，请运行: pip install Pillow")

        if region:
            # 截取指定区域
            img = Image.open(image_path)
            cropped = img.crop(region)
            temp_path = image_path.replace('.png', '_region.png')
            cropped.save(temp_path)
            return self.extract_text_content(temp_path)

        return self.extract_text_content(image_path)

    def extract_to_dict(self, image_path: str,
                        min_confidence: float = 0.8) -> Dict[str, str]:
        """
        提取文本并按位置索引组织

        Args:
            image_path: 图片文件路径
            min_confidence: 最小置信度阈值

        Returns:
            {位置索引: 文本} 字典
        """
        results = self.extract_from_image(image_path)
        filtered = [r for r in results if r.confidence >= min_confidence]

        text_dict = {}
        for i, r in enumerate(filtered):
            # 使用坐标作为键
            key = f"text_{r.bbox[1]}_{r.bbox[0]}"
            text_dict[key] = r.text

        return text_dict

    def detect_text_direction(self, text: str) -> str:
        """
        检测文本方向（用于阿语）

        Args:
            text: 文本内容

        Returns:
            'RTL' 或 'LTR'
        """
        # 阿语字符检测
        arabic_chars = 0
        latin_chars = 0

        for char in text:
            code = ord(char)
            # 阿语Unicode范围
            if 0x0600 <= code <= 0x06FF:
                arabic_chars += 1
            # 拉丁字母
            elif (0x0041 <= code <= 0x005A) or (0x0061 <= code <= 0x007A):
                latin_chars += 1

        if arabic_chars > latin_chars:
            return 'RTL'
        return 'LTR'


# 使用示例
if __name__ == '__main__':
    if HAS_PADDLEOCR:
        # 英语OCR
        ocr_en = OCRTextExtractor(lang='en')
        results = ocr_en.extract_from_image('screenshot.png')
        for r in results:
            print(f"{r.text} (置信度: {r.confidence:.2f})")

        # 阿拉伯语OCR
        ocr_ar = OCRTextExtractor(lang='ar')
        results = ocr_ar.extract_from_image('screenshot_ar.png')
        for r in results:
            direction = ocr_ar.detect_text_direction(r.text)
            print(f"{r.text} [方向: {direction}]")
    else:
        print("请先安装PaddleOCR: pip install paddleocr paddlepaddle")