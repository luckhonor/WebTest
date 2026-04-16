"""文本提取模块 - 从H5页面提取实际渲染文案"""

from .dom_extractor import DOMTextExtractor
from .ocr_extractor import OCRTextExtractor

__all__ = ['DOMTextExtractor', 'OCRTextExtractor']