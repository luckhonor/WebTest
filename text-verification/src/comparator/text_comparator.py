"""文本比对引擎 - 使用多种算法比对文本相似度"""

import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from difflib import SequenceMatcher

try:
    from fuzzywuzzy import fuzz
    HAS_FUZZYWUZZY = True
except ImportError:
    HAS_FUZZYWUZZY = False


@dataclass
class ComparisonResult:
    """比对结果数据结构"""
    field_id: str
    field_name: str
    expected: str
    actual: str
    similarity: float  # 相似度百分比 (0-100)
    partial_match: float  # 部分匹配度
    status: str  # PASS, FAIL, MISSING
    diff_details: str  # 差异详情
    is_exact_match: bool


class TextComparator:
    """文本比对引擎"""

    # 相似度阈值配置
    PASS_THRESHOLD = 95.0  # 相似度 >= 95% 为通过
    WARNING_THRESHOLD = 90.0  # 相似度 >= 90% 为警告

    def __init__(self, threshold: float = None):
        """
        初始化比对引擎

        Args:
            threshold: 自定义通过阈值（默认95%）
        """
        self.threshold = threshold or self.PASS_THRESHOLD
        self.use_fuzzywuzzy = HAS_FUZZYWUZZY

    def compare_texts(self, expected: str, actual: str,
                      field_id: str = '', field_name: str = '') -> ComparisonResult:
        """
        比对两个文本的相似度

        Args:
            expected: 期望文本
            actual: 实际文本
            field_id: 字段ID
            field_name: 字段名称

        Returns:
            ComparisonResult对象
        """
        # 处理空值情况 - 如果两者都为空，视为完全匹配
        if not expected and not actual:
            return ComparisonResult(
                field_id=field_id,
                field_name=field_name,
                expected=expected,
                actual=actual,
                similarity=100,
                partial_match=100,
                status="PASS",
                diff_details="两者均为空文本",
                is_exact_match=True
            )

        # 如果实际文本为空但期望不为空，标记为缺失
        if not actual or actual == "[元素未找到]":
            return ComparisonResult(
                field_id=field_id,
                field_name=field_name,
                expected=expected,
                actual=actual,
                similarity=0,
                partial_match=0,
                status="MISSING",
                diff_details="元素未找到或文本为空",
                is_exact_match=False
            )

        # 如果期望文本为空但实际不为空，标记为额外字段
        if not expected:
            return ComparisonResult(
                field_id=field_id,
                field_name=field_name,
                expected=expected,
                actual=actual,
                similarity=0,
                partial_match=0,
                status="EXTRA",
                diff_details="期望为空但实际有文本",
                is_exact_match=False
            )

        # 标准化文本（去除大小写差异、多余空白）
        expected_normalized = self._normalize_text(expected)
        actual_normalized = self._normalize_text(actual)

        # 计算相似度
        if self.use_fuzzywuzzy:
            similarity = fuzz.ratio(expected_normalized, actual_normalized)
            partial_match = fuzz.partial_ratio(expected, actual)
            token_sort = fuzz.token_sort_ratio(expected_normalized, actual_normalized)
        else:
            # 使用difflib作为备选
            similarity = self._calculate_similarity(expected_normalized, actual_normalized)
            partial_match = self._calculate_partial_match(expected, actual)
            token_sort = similarity

        # 判断状态
        is_exact_match = expected_normalized == actual_normalized
        if is_exact_match:
            status = "PASS"
        elif similarity >= self.threshold:
            status = "PASS"
        elif similarity >= self.WARNING_THRESHOLD:
            status = "WARNING"
        else:
            status = "FAIL"

        # 生成差异详情
        diff_details = self._generate_diff_details(expected, actual)

        return ComparisonResult(
            field_id=field_id,
            field_name=field_name,
            expected=expected,
            actual=actual,
            similarity=similarity,
            partial_match=partial_match,
            status=status,
            diff_details=diff_details,
            is_exact_match=is_exact_match
        )

    def compare_batch(self, expected_texts: Dict[str, str],
                      actual_texts: Dict[str, str],
                      field_names: Dict[str, str] = None) -> List[ComparisonResult]:
        """
        批量比对多个字段

        Args:
            expected_texts: {field_id: expected_text}
            actual_texts: {field_id: actual_text}
            field_names: {field_id: field_name}

        Returns:
            ComparisonResult列表
        """
        results = []
        field_names = field_names or {}

        for field_id, expected in expected_texts.items():
            actual = actual_texts.get(field_id, "[未匹配]")
            field_name = field_names.get(field_id, field_id)

            result = self.compare_texts(expected, actual, field_id, field_name)
            results.append(result)

        # 检查是否有遗漏的字段（实际存在但期望中没有）
        for field_id in actual_texts:
            if field_id not in expected_texts:
                results.append(ComparisonResult(
                    field_id=field_id,
                    field_name=field_names.get(field_id, field_id),
                    expected="[期望中无此字段]",
                    actual=actual_texts[field_id],
                    similarity=0,
                    partial_match=0,
                    status="EXTRA",
                    diff_details="实际页面存在期望中没有的字段",
                    is_exact_match=False
                ))

        return results

    def compare_with_dynamic_fields(self, expected: str, actual: str,
                                     dynamic_patterns: List[Dict] = None) -> ComparisonResult:
        """
        比对包含动态插值的文本

        Args:
            expected: 期望文本（包含动态占位符如{username}）
            actual: 实际文本
            dynamic_patterns: 动态字段规则列表
                [{'pattern': r'\\{username\\}', 'replacement': 'USERNAME'}]

        Returns:
            ComparisonResult对象
        """
        # 替换动态部分为通用占位符
        expected_processed = expected
        actual_processed = actual

        if dynamic_patterns:
            for pattern_rule in dynamic_patterns:
                pattern = pattern_rule.get('pattern')
                replacement = pattern_rule.get('replacement', '')

                if pattern:
                    expected_processed = re.sub(pattern, replacement, expected_processed)
                    actual_processed = re.sub(pattern, replacement, actual_processed)

        return self.compare_texts(expected_processed, actual_processed)

    def _normalize_text(self, text: str) -> str:
        """
        标准化文本（用于比对）

        Args:
            text: 原始文本

        Returns:
            标准化后的文本
        """
        if not text:
            return ""

        # 小写化（注意：阿语无大小写，不影响）
        text = text.lower()

        # 去除多余空白
        text = re.sub(r'\s+', ' ', text).strip()

        # 去除常见标点差异（可选）
        # text = re.sub(r'[，。！？；：]', '', text)

        return text

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        使用difflib计算相似度

        Args:
            text1: 文本1
            text2: 文本2

        Returns:
            相似度百分比 (0-100)
        """
        if not text1 and not text2:
            return 100.0
        if not text1 or not text2:
            return 0.0

        matcher = SequenceMatcher(None, text1, text2)
        return matcher.ratio() * 100

    def _calculate_partial_match(self, expected: str, actual: str) -> float:
        """
        计算部分匹配度（较短文本是否是较长文本的子串）

        Args:
            expected: 期望文本
            actual: 实际文本

        Returns:
            部分匹配度百分比
        """
        if not expected or not actual:
            return 0.0

        shorter = min(len(expected), len(actual))
        longer = max(len(expected), len(actual))

        # 检查较短文本是否包含在较长文本中
        shorter_text = expected if len(expected) <= len(actual) else actual
        longer_text = actual if len(expected) <= len(actual) else expected

        if shorter_text in longer_text:
            return (shorter / longer) * 100

        return self._calculate_similarity(shorter_text, longer_text)

    def _generate_diff_details(self, expected: str, actual: str) -> str:
        """
        生成差异详情描述

        Args:
            expected: 期望文本
            actual: 实际文本

        Returns:
            差异描述字符串
        """
        if expected == actual:
            return "完全一致"

        # 使用difflib生成差异
        diff = SequenceMatcher(None, expected, actual)

        details = []
        for tag, i1, i2, j1, j2 in diff.get_opcodes():
            if tag == 'replace':
                details.append(f"替换: '{expected[i1:i2]}' -> '{actual[j1:j2]}'")
            elif tag == 'delete':
                details.append(f"删除: '{expected[i1:i2]}'")
            elif tag == 'insert':
                details.append(f"插入: '{actual[j1:j2]}'")

        if not details:
            return "无差异"

        return "; ".join(details[:5])  # 最多显示5个差异点

    def get_pass_rate(self, results: List[ComparisonResult]) -> Dict[str, float]:
        """
        计算通过率统计

        Args:
            results: 比对结果列表

        Returns:
            统计数据字典
        """
        total = len(results)
        if total == 0:
            return {'pass_rate': 0, 'total': 0}

        passed = sum(1 for r in results if r.status == "PASS")
        failed = sum(1 for r in results if r.status == "FAIL")
        warning = sum(1 for r in results if r.status == "WARNING")
        missing = sum(1 for r in results if r.status == "MISSING")

        return {
            'pass_rate': (passed / total) * 100,
            'total': total,
            'passed': passed,
            'failed': failed,
            'warning': warning,
            'missing': missing
        }


# 使用示例
if __name__ == '__main__':
    comparator = TextComparator(threshold=95)

    # 单文本比对
    result = comparator.compare_texts("Welcome!", "Welcome", "banner-title", "Banner标题")
    print(f"状态: {result.status}, 相似度: {result.similarity}%")
    print(f"差异: {result.diff_details}")

    # 批量比对
    expected_texts = {'banner-title': 'Welcome!', 'cta-btn': 'Join Now'}
    actual_texts = {'banner-title': 'Welcome', 'cta-btn': 'Join Now'}
    results = comparator.compare_batch(expected_texts, actual_texts)
    for r in results:
        print(f"{r.field_name}: {r.status} ({r.similarity}%)")

    # 统计通过率
    stats = comparator.get_pass_rate(results)
    print(f"通过率: {stats['pass_rate']}%")