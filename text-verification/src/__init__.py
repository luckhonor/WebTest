"""文案核对功能 - 文本自动核对模块"""

from extractor import DOMTextExtractor, OCRTextExtractor
from fetcher import SheetsFetcher
from comparator import TextComparator
from validator import ArabicValidator
from reporter import ReportGenerator

__version__ = '1.0.0'

__all__ = [
    'DOMTextExtractor',
    'OCRTextExtractor',
    'SheetsFetcher',
    'TextComparator',
    'ArabicValidator',
    'ReportGenerator'
]