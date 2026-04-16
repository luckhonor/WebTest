"""文案核对功能 - 单元测试"""

import pytest
import sys
import os

# 添加src路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from comparator.text_comparator import TextComparator, ComparisonResult
from validator.arabic_validator import ArabicValidator, ValidationResult


class TestTextComparator:
    """文本比对引擎测试"""

    def setup_method(self):
        self.comparator = TextComparator(threshold=95)

    def test_exact_match(self):
        """测试完全匹配"""
        result = self.comparator.compare_texts("Hello", "Hello", "test-1", "测试字段")
        assert result.is_exact_match is True
        assert result.similarity == 100.0
        assert result.status == "PASS"

    def test_case_difference(self):
        """测试大小写差异"""
        result = self.comparator.compare_texts("Hello", "hello", "test-2", "大小写测试")
        assert result.similarity >= 95.0
        assert result.status == "PASS"  # 标准化后应该通过

    def test_partial_match(self):
        """测试部分匹配"""
        result = self.comparator.compare_texts("Hello World", "Hello", "test-3", "部分匹配")
        assert result.similarity < 100.0
        assert result.status == "FAIL"

    def test_missing_element(self):
        """测试元素缺失"""
        result = self.comparator.compare_texts("Expected", "[元素未找到]", "test-4", "缺失元素")
        assert result.status == "MISSING"
        assert result.similarity == 0

    def test_empty_texts(self):
        """测试空文本"""
        result = self.comparator.compare_texts("", "", "test-5", "空文本")
        assert result.is_exact_match is True

    def test_arabic_text(self):
        """测试阿语文本"""
        ar_text1 = "مرحبا"  # Hello
        ar_text2 = "مرحبا"
        result = self.comparator.compare_texts(ar_text1, ar_text2, "test-6", "阿语文本")
        assert result.is_exact_match is True

    def test_batch_comparison(self):
        """测试批量比对"""
        expected = {"field1": "Text1", "field2": "Text2"}
        actual = {"field1": "Text1", "field2": "Text2"}
        results = self.comparator.compare_batch(expected, actual)
        assert len(results) == 2
        assert all(r.status == "PASS" for r in results)

    def test_pass_rate_calculation(self):
        """测试通过率计算"""
        expected = {"f1": "A", "f2": "B", "f3": "C"}
        actual = {"f1": "A", "f2": "X", "f3": "C"}
        results = self.comparator.compare_batch(expected, actual)
        stats = self.comparator.get_pass_rate(results)
        assert stats['passed'] == 2
        assert stats['failed'] == 1
        assert abs(stats['pass_rate'] - 66.67) < 0.01  # 允许精度误差


class TestArabicValidator:
    """阿语校验器测试"""

    def setup_method(self):
        self.validator = ArabicValidator()

    def test_detect_arabic_text(self):
        """测试阿语检测"""
        ar_text = "مرحبا بالعالم"  # Hello World in Arabic
        en_text = "Hello World"

        assert self.validator.is_arabic_text(ar_text) is True
        assert self.validator.is_arabic_text(en_text) is False

    def test_detect_direction(self):
        """测试方向检测"""
        ar_text = "مرحبا"
        en_text = "Hello"

        ar_direction = self.validator.detect_direction(ar_text)
        en_direction = self.validator.detect_direction(en_text)

        assert ar_direction == "RTL"
        assert en_direction == "LTR"

    def test_mixed_direction(self):
        """测试混合方向"""
        mixed_text = "Hello مرحبا"
        direction = self.validator.detect_direction(mixed_text)
        assert direction in ["MIXED", "LTR", "RTL"]  # 取决于字符比例

    def test_arabic_ratio(self):
        """测试阿语占比"""
        pure_arabic = "مرحبا"
        mixed = "Hello مرحبا"

        pure_ratio = self.validator.get_arabic_ratio(pure_arabic)
        mixed_ratio = self.validator.get_arabic_ratio(mixed)

        assert pure_ratio > 0.9
        assert 0 < mixed_ratio < 0.9

    def test_connected_characters_check(self):
        """测试连字符检查"""
        # 正常阿语单词应该通过
        normal_arabic = "مرحبا"
        is_ok, issues = self.validator.check_connected_characters(normal_arabic)
        assert is_ok is True
        assert len(issues) == 0

    def test_validate_field(self):
        """测试综合校验"""
        ar_text = "مرحبا"
        result = self.validator.validate_field(ar_text, ar_text, "test-1", "测试字段")

        assert result.is_arabic is True
        assert result.direction == "RTL"
        assert result.rtl_correct is True

    def test_english_field_validation(self):
        """测试英语字段校验"""
        en_text = "Hello"
        result = self.validator.validate_field(en_text, en_text, "test-2", "英语字段")

        assert result.is_arabic is False


class TestReportGenerator:
    """报告生成器测试"""

    def setup_method(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
        from reporter.report_generator import ReportGenerator
        self.reporter = ReportGenerator(output_dir='test_reports')

    def test_markdown_report_generation(self):
        """测试Markdown报告生成"""
        from comparator.text_comparator import ComparisonResult

        results = [
            ComparisonResult(
                field_id="test-1",
                field_name="测试字段1",
                expected="Expected1",
                actual="Expected1",
                similarity=100.0,
                partial_match=100.0,
                status="PASS",
                diff_details="完全一致",
                is_exact_match=True
            ),
            ComparisonResult(
                field_id="test-2",
                field_name="测试字段2",
                expected="Expected2",
                actual="Actual2",
                similarity=50.0,
                partial_match=50.0,
                status="FAIL",
                diff_details="不一致",
                is_exact_match=False
            )
        ]

        report = self.reporter.generate_markdown_report(
            results, page_url="https://test.com", language="en"
        )

        assert "# 文案核对报告" in report
        assert "测试字段1" in report
        assert "PASS" in report or "✅" in report
        assert "FAIL" in report or "❌" in report


if __name__ == '__main__':
    pytest.main([__file__, '-v'])