"""报告生成器 - 生成Markdown和Excel格式的差异报告"""

import os
from typing import Dict, List
from datetime import datetime
from dataclasses import dataclass

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

from comparator.text_comparator import ComparisonResult
from validator.arabic_validator import ValidationResult


class ReportGenerator:
    """报告生成器"""

    def __init__(self, output_dir: str = 'reports'):
        """
        初始化报告生成器

        Args:
            output_dir: 报告输出目录
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate_markdown_report(self,
                                 comparison_results: List[ComparisonResult],
                                 validation_results: List[ValidationResult] = None,
                                 page_url: str = '',
                                 language: str = 'en') -> str:
        """
        生成Markdown格式报告

        Args:
            comparison_results: 比对结果列表
            validation_results: 阿语校验结果列表（可选）
            page_url: 页面URL
            language: 语言代码

        Returns:
            Markdown报告文本
        """
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        report = f"# 文案核对报告\n\n"
        report += f"> 生成时间: {timestamp}\n"
        report += f"> 页面URL: {page_url}\n"
        report += f"> 语言: {language}\n\n"

        # 统计概览
        passed = sum(1 for r in comparison_results if r.status == 'PASS')
        failed = sum(1 for r in comparison_results if r.status == 'FAIL')
        missing = sum(1 for r in comparison_results if r.status == 'MISSING')
        total = len(comparison_results)

        report += "## 统计概览\n\n"
        report += f"| 指标 | 数值 |\n"
        report += f"|-----|-----|\n"
        report += f"| 总字段数 | {total} |\n"
        report += f"| 通过 ✅ | {passed} |\n"
        report += f"| 失败 ❌ | {failed} |\n"
        report += f"| 缺失 ⚠️ | {missing} |\n"
        report += f"| 通过率 | {(passed/total*100) if total > 0 else 0:.1f}% |\n\n"

        # 文案差异详情表
        report += "## 文案差异详情\n\n"
        report += "| 字段ID | 字段名称 | 期望文案 | 实际文案 | 相似度 | 状态 |\n"
        report += "|-------|---------|---------|---------|-------|-----|\n"

        for result in comparison_results:
            status_icon = self._get_status_icon(result.status)
            # 限制文案长度，避免表格过长
            expected_short = self._truncate_text(result.expected, 30)
            actual_short = self._truncate_text(result.actual, 30)

            report += f"| {result.field_id} | {result.field_name} | "
            report += f"{expected_short} | {actual_short} | "
            report += f"{result.similarity:.1f}% | {status_icon} |\n"

        report += "\n"

        # 失败项详细分析
        failed_items = [r for r in comparison_results if r.status == 'FAIL']
        if failed_items:
            report += "## 失败项详细分析\n\n"
            for item in failed_items:
                report += f"### {item.field_name} ({item.field_id})\n\n"
                report += f"- **期望文案**: `{item.expected}`\n"
                report += f"- **实际文案**: `{item.actual}`\n"
                report += f"- **相似度**: {item.similarity:.1f}%\n"
                report += f"- **差异详情**: {item.diff_details}\n\n"

        # 阿语特殊校验结果（如果有）
        if validation_results:
            arabic_issues = [v for v in validation_results if v.issues]
            if arabic_issues:
                report += "## 阿语特殊校验\n\n"
                report += "| 字段ID | 字段名称 | 方向 | RTL正确 | 连字符 | 问题列表 |\n"
                report += "|-------|---------|-----|--------|-------|----------|\n"

                for v in validation_results:
                    rtl_icon = "✅" if v.rtl_correct else "❌"
                    connected_icon = "✅" if v.connected_chars_ok else "❌"
                    issues_short = "; ".join(v.issues[:2]) if v.issues else "无"

                    report += f"| {v.field_id} | {v.field_name} | "
                    report += f"{v.direction} | {rtl_icon} | {connected_icon} | "
                    report += f"{issues_short} |\n"

                report += "\n"

        # Bug报告格式（符合CLAUDE.md规范）
        if failed_items:
            report += "## Bug报告\n\n"
            for item in failed_items:
                severity = "P1" if item.similarity < 50 else "P2"
                report += f"- `[文案]-[{severity}]-[{item.field_name}文案不一致]`\n"
                report += f"  - 期望: `{item.expected}`\n"
                report += f"  - 实际: `{item.actual}`\n\n"

        return report

    def save_markdown_report(self, report_content: str,
                             filename: str = None) -> str:
        """
        保存Markdown报告到文件

        Args:
            report_content: 报告内容
            filename: 文件名（默认自动生成）

        Returns:
            保存的文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"text_verification_report_{timestamp}.md"

        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report_content)

        return filepath

    def generate_excel_report(self,
                              comparison_results: List[ComparisonResult],
                              validation_results: List[ValidationResult] = None,
                              filename: str = None) -> str:
        """
        生成Excel格式报告

        Args:
            comparison_results: 比对结果列表
            validation_results: 阿语校验结果列表
            filename: 文件名

        Returns:
            保存的文件路径
        """
        if not HAS_PANDAS:
            raise ImportError("pandas未安装，请运行: pip install pandas openpyxl")

        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"text_verification_report_{timestamp}.xlsx"

        filepath = os.path.join(self.output_dir, filename)

        # 创建比对结果DataFrame
        comparison_data = []
        for r in comparison_results:
            comparison_data.append({
                '字段ID': r.field_id,
                '字段名称': r.field_name,
                '期望文案': r.expected,
                '实际文案': r.actual,
                '相似度': f"{r.similarity:.1f}%",
                '状态': r.status,
                '差异详情': r.diff_details,
                '是否完全匹配': r.is_exact_match
            })

        df_comparison = pd.DataFrame(comparison_data)

        # 写入Excel（多sheet）
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            df_comparison.to_excel(writer, sheet_name='文案比对', index=False)

            # 添加统计sheet
            stats_data = {
                '指标': ['总数', '通过', '失败', '缺失', '通过率'],
                '数值': [
                    len(comparison_results),
                    sum(1 for r in comparison_results if r.status == 'PASS'),
                    sum(1 for r in comparison_results if r.status == 'FAIL'),
                    sum(1 for r in comparison_results if r.status == 'MISSING'),
                    f"{(sum(1 for r in comparison_results if r.status == 'PASS')/len(comparison_results)*100) if comparison_results else 0:.1f}%"
                ]
            }
            df_stats = pd.DataFrame(stats_data)
            df_stats.to_excel(writer, sheet_name='统计概览', index=False)

            # 阿语校验sheet（如果有）
            if validation_results:
                validation_data = []
                for v in validation_results:
                    validation_data.append({
                        '字段ID': v.field_id,
                        '字段名称': v.field_name,
                        '文本': v.text,
                        '是否阿语': v.is_arabic,
                        '方向': v.direction,
                        'RTL正确': v.rtl_correct,
                        '连字符完整': v.connected_chars_ok,
                        '问题列表': '; '.join(v.issues)
                    })

                df_validation = pd.DataFrame(validation_data)
                df_validation.to_excel(writer, sheet_name='阿语校验', index=False)

        return filepath

    def generate_console_summary(self,
                                 comparison_results: List[ComparisonResult]) -> str:
        """
        生成控制台简要摘要

        Args:
            comparison_results: 比对结果列表

        Returns:
            简要摘要文本
        """
        passed = sum(1 for r in comparison_results if r.status == 'PASS')
        failed = sum(1 for r in comparison_results if r.status == 'FAIL')
        missing = sum(1 for r in comparison_results if r.status == 'MISSING')
        total = len(comparison_results)

        # 使用ASCII字符避免Windows GBK编码问题
        summary = "\n" + "="*50 + "\n"
        summary += "文案核对结果摘要\n"
        summary += "="*50 + "\n"
        summary += f"总字段数: {total}\n"
        summary += f"通过: {passed} [PASS]\n"
        summary += f"失败: {failed} [FAIL]\n"
        summary += f"缺失: {missing} [MISS]\n"
        summary += f"通过率: {(passed/total*100) if total > 0 else 0:.1f}%\n"
        summary += "="*50 + "\n"

        if failed > 0:
            summary += "\n失败项:\n"
            for r in comparison_results:
                if r.status == 'FAIL':
                    summary += f"  - {r.field_name}: {r.similarity:.1f}%\n"

        return summary

    def _get_status_icon(self, status: str) -> str:
        """获取状态图标"""
        icons = {
            'PASS': '✅',
            'FAIL': '❌',
            'MISSING': '⚠️',
            'WARNING': '⚡',
            'EXTRA': '➕'
        }
        return icons.get(status, status)

    def _truncate_text(self, text: str, max_length: int = 30) -> str:
        """截断文本到指定长度"""
        if not text:
            return ""
        if len(text) <= max_length:
            return text
        return text[:max_length-3] + "..."


# 使用示例
if __name__ == '__main__':
    from comparator.text_comparator import TextComparator

    # 创建示例数据
    comparator = TextComparator()
    results = [
        comparator.compare_texts("Welcome!", "Welcome", "banner-title", "Banner标题"),
        comparator.compare_texts("Join Now", "Join Now", "cta-btn", "CTA按钮"),
        comparator.compare_texts("Learn More", "Learn", "learn-btn", "了解更多"),
    ]

    # 生成报告
    generator = ReportGenerator(output_dir='reports')

    # Markdown报告
    md_report = generator.generate_markdown_report(results, page_url='https://example.com')
    md_path = generator.save_markdown_report(md_report)
    print(f"Markdown报告已保存: {md_path}")

    # Excel报告
    if HAS_PANDAS:
        excel_path = generator.generate_excel_report(results)
        print(f"Excel报告已保存: {excel_path}")

    # 控制台摘要
    print(generator.generate_console_summary(results))