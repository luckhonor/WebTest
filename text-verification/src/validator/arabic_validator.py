"""阿语特殊校验器 - RTL方向检测、连字符验证"""

import re
import unicodedata
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

try:
    from bidi.algorithm import get_display
    HAS_BIDI = True
except ImportError:
    HAS_BIDI = False


@dataclass
class ValidationResult:
    """校验结果数据结构"""
    field_id: str
    field_name: str
    text: str
    is_arabic: bool
    direction: str  # RTL, LTR, MIXED
    rtl_correct: bool  # RTL方向是否正确
    connected_chars_ok: bool  # 连字符是否完整
    issues: List[str]  # 问题列表


class ArabicValidator:
    """阿语特殊校验器"""

    # 阿语Unicode范围
    ARABIC_UNICODE_RANGES = [
        (0x0600, 0x06FF),    # Arabic
        (0x0750, 0x077F),    # Arabic Supplement
        (0x08A0, 0x08FF),    # Arabic Extended-A
        (0xFB50, 0xFDFF),    # Arabic Presentation Forms-A
        (0xFE70, 0xFEFF),    # Arabic Presentation Forms-B
    ]

    # 阿语字母（用于连字符检测）
    ARABIC_LETTERS = set(range(0x0621, 0x063A)) | set(range(0x0641, 0x064A))

    # 阿语连接字母（这些字母不能与后续字母连接）
    NON_CONNECTING_LETTERS = {
        0x0621,  # ا (Alif)
        0x0622,  # أ
        0x0623,  # إ
        0x0624,  # ؤ
        0x0625,  # ئ
        0x0626,  # ئ
        0x0627,  # ا
        0x0628,  # ب
        0x0629,  # ة
        0x0630,  # ث
        0x0631,  # ر
        0x0632,  # ز
        0x0648,  # و
        0x0649,  # ى
        0x064A,  # ي
    }

    def __init__(self):
        """初始化阿语校验器"""
        self.has_bidi = HAS_BIDI

    def is_arabic_text(self, text: str) -> bool:
        """
        检测文本是否包含阿语字符

        Args:
            text: 文本内容

        Returns:
            是否包含阿语
        """
        for char in text:
            code = ord(char)
            for start, end in self.ARABIC_UNICODE_RANGES:
                if start <= code <= end:
                    return True
        return False

    def get_arabic_ratio(self, text: str) -> float:
        """
        计算阿语字符占比

        Args:
            text: 文本内容

        Returns:
            阿语字符占比 (0-1)
        """
        if not text:
            return 0.0

        arabic_count = 0
        for char in text:
            code = ord(char)
            for start, end in self.ARABIC_UNICODE_RANGES:
                if start <= code <= end:
                    arabic_count += 1
                    break

        return arabic_count / len(text)

    def detect_direction(self, text: str) -> str:
        """
        检测文本书写方向

        Args:
            text: 文本内容

        Returns:
            'RTL', 'LTR', 或 'MIXED'
        """
        if not text:
            return 'LTR'

        rtl_count = 0
        ltr_count = 0

        for char in text:
            bidi_type = unicodedata.bidirectional(char)

            if bidi_type in ['R', 'AL']:  # Right-to-left, Arabic Letter
                rtl_count += 1
            elif bidi_type in ['L', 'EN']:  # Left-to-right, European Number
                ltr_count += 1

        # 根据主要方向判断
        total = rtl_count + ltr_count
        if total == 0:
            return 'LTR'

        rtl_ratio = rtl_count / total

        if rtl_ratio > 0.7:
            return 'RTL'
        elif rtl_ratio < 0.3:
            return 'LTR'
        else:
            return 'MIXED'

    def validate_rtl_direction(self, expected: str, actual: str) -> Tuple[bool, str]:
        """
        验证RTL方向是否正确

        Args:
            expected: 期望文本
            actual: 实际文本

        Returns:
            (是否正确, 错误描述)
        """
        # 如果期望是阿语，实际也应该显示为RTL
        if self.is_arabic_text(expected):
            expected_direction = self.detect_direction(expected)
            actual_direction = self.detect_direction(actual)

            if expected_direction == 'RTL' and actual_direction != 'RTL':
                return False, f"期望RTL方向，实际为{actual_direction}"

            # 使用python-bidi进行更精确的检测
            if self.has_bidi:
                try:
                    # 检查实际文本是否正确显示
                    display_text = get_display(actual)
                    # 如果显示处理有问题，可能方向不正确
                except Exception as e:
                    return False, f"BIDI处理异常: {str(e)}"

        return True, "RTL方向正确"

    def check_connected_characters(self, text: str) -> Tuple[bool, List[str]]:
        """
        检查阿语连字符完整性

        阿语字母通常会连接形成连续字形。如果出现大量孤立字母，
        可能表示渲染问题或字体不支持。

        Args:
            text: 文本内容

        Returns:
            (是否正常, 问题列表)
        """
        if not self.is_arabic_text(text):
            return True, []

        issues = []

        # 检查是否有明显的连字符问题
        # 阿语中，每个字母有四种形式：独立、初始、中间、末尾
        # 正常情况下，连续的阿语字母应该连接

        # 简化检测：检查是否有异常的空白分隔
        words = text.split()
        for word in words:
            if self.is_arabic_text(word):
                # 检查是否有不正确的分隔符
                # 阿语单词内部不应该有空格
                internal_spaces = word.count(' ') + word.count('\u200B')  # 零宽空格
                if internal_spaces > 0:
                    issues.append(f"单词'{word}'内部有空格分隔")

        # 检查是否有Unicode表示形式错误
        # 阿语Presentation Forms范围通常不应该直接出现在文本中
        # 它们是渲染后的字形，不应手动输入
        for char in text:
            code = ord(char)
            if 0xFB50 <= code <= 0xFEFF:
                issues.append(f"发现直接使用的Presentation Form字符: U+{code:04X}")

        is_ok = len(issues) == 0
        return is_ok, issues

    def check_special_characters(self, text: str) -> List[str]:
        """
        检查阿语特殊字符渲染

        Args:
            text: 文本内容

        Returns:
            问题列表
        """
        issues = []

        # 检查阿语标点符号
        arabic_punctuation = {
            0x060C: '،',  # 阿语逗号
            0x061B: '؛',  # 阿语分号
            0x061F: '؟',  # 阿语问号
        }

        # 检查是否使用了错误的标点（拉丁标点在阿语中）
        if self.is_arabic_text(text):
            latin_punctuation_in_arabic = re.findall(r'[,.?!]', text)
            if latin_punctuation_in_arabic:
                issues.append(f"阿语文本中使用了拉丁标点: {latin_punctuation_in_arabic}")

        # 检查阿语数字 vs 欧洲数字
        arabic_indic_digits = set(range(0x0660, 0x0669))  # ٠١٢٣٤٥٦٧٨٩
        eastern_arabic_digits = set(range(0x06F0, 0x06F9))  # ۰۱۲۳۴۵۶۷۸۹

        for char in text:
            code = ord(char)
            if self.is_arabic_text(text) and 0x0030 <= code <= 0x0039:
                # 阿语文本中使用欧洲数字
                issues.append(f"阿语文本中使用了欧洲数字而非阿语数字")

        return issues

    def validate_field(self, expected: str, actual: str,
                       field_id: str = '', field_name: str = '') -> ValidationResult:
        """
        综合校验单个字段

        Args:
            expected: 期望文本
            actual: 实际文本
            field_id: 字段ID
            field_name: 字段名称

        Returns:
            ValidationResult对象
        """
        is_arabic = self.is_arabic_text(expected)
        direction = self.detect_direction(actual)

        # RTL方向校验
        rtl_correct, rtl_msg = self.validate_rtl_direction(expected, actual)

        # 连字符校验
        connected_ok, connected_issues = self.check_connected_characters(actual)

        # 特殊字符校验
        special_issues = self.check_special_characters(actual)

        # 合并所有问题
        all_issues = []
        if not rtl_correct:
            all_issues.append(rtl_msg)
        all_issues.extend(connected_issues)
        all_issues.extend(special_issues)

        return ValidationResult(
            field_id=field_id,
            field_name=field_name,
            text=actual,
            is_arabic=is_arabic,
            direction=direction,
            rtl_correct=rtl_correct,
            connected_chars_ok=connected_ok,
            issues=all_issues
        )

    def validate_batch(self, expected_texts: Dict[str, str],
                       actual_texts: Dict[str, str],
                       field_names: Dict[str, str] = None) -> List[ValidationResult]:
        """
        批量校验多个字段

        Args:
            expected_texts: {field_id: expected_text}
            actual_texts: {field_id: actual_text}
            field_names: {field_id: field_name}

        Returns:
            ValidationResult列表
        """
        results = []
        field_names = field_names or {}

        for field_id, expected in expected_texts.items():
            actual = actual_texts.get(field_id, '')
            field_name = field_names.get(field_id, field_id)

            # 只校验阿语文本
            if self.is_arabic_text(expected):
                result = self.validate_field(expected, actual, field_id, field_name)
                results.append(result)

        return results

    def get_display_text(self, text: str) -> str:
        """
        获取正确的RTL显示文本（使用python-bidi）

        Args:
            text: 原始文本

        Returns:
            正确显示顺序的文本
        """
        if not self.has_bidi:
            return text

        try:
            return get_display(text)
        except:
            return text


# 使用示例
if __name__ == '__main__':
    validator = ArabicValidator()

    # 检测阿语
    ar_text = "مرحبا بالعالم"  # "Hello World" in Arabic
    en_text = "Hello World"

    print(f"'{ar_text}' 是阿语: {validator.is_arabic_text(ar_text)}")
    print(f"'{en_text}' 是阿语: {validator.is_arabic_text(en_text)}")

    # 方向检测
    print(f"阿语方向: {validator.detect_direction(ar_text)}")
    print(f"英语方向: {validator.detect_direction(en_text)}")

    # 综合校验
    result = validator.validate_field(ar_text, ar_text, 'banner-title', 'Banner')
    print(f"校验结果: RTL正确={result.rtl_correct}, 问题={result.issues}")