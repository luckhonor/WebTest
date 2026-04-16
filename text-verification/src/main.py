"""文案核对功能 - 主程序入口"""

import argparse
import os
import sys
import yaml
from typing import Dict, List, Optional

# 添加src目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extractor.dom_extractor import DOMTextExtractor, ExtractedText
from fetcher.sheets_fetcher import SheetsFetcher, ExpectedText, MockSheetsFetcher
from comparator.text_comparator import TextComparator, ComparisonResult
from validator.arabic_validator import ArabicValidator, ValidationResult
from reporter.report_generator import ReportGenerator


class TextVerificationRunner:
    """文案核对运行器"""

    def __init__(self, credentials_path: str = None,
                 field_mapping_path: str = None,
                 output_dir: str = 'reports'):
        """
        初始化运行器

        Args:
            credentials_path: Google Sheets凭证路径
            field_mapping_path: 字段映射配置路径
            output_dir: 报告输出目录
        """
        self.credentials_path = credentials_path
        self.field_mapping_path = field_mapping_path
        self.output_dir = output_dir

        # 初始化各模块
        self.extractor = DOMTextExtractor(headless=True)
        self.comparator = TextComparator(threshold=95)
        self.validator = ArabicValidator()
        self.reporter = ReportGenerator(output_dir=output_dir)

        # 加载字段映射
        self.field_mappings = self._load_field_mappings()

    def _load_field_mappings(self) -> List[Dict]:
        """加载字段映射配置"""
        if self.field_mapping_path and os.path.exists(self.field_mapping_path):
            with open(self.field_mapping_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return config.get('fields', [])
        return []

    def run_verification(self,
                         url: str,
                         lang: str = 'en',
                         sheet_id: str = None,
                         sheet_tab: str = None,
                         expected_texts: Dict[str, str] = None,
                         use_mock: bool = False) -> Dict:
        """
        执行文案核对

        Args:
            url: 页面URL
            lang: 语言代码 (en, ar)
            sheet_id: Google Sheets文档ID
            sheet_tab: 工作表名称
            expected_texts: 直接提供的期望文案（用于测试）
            use_mock: 是否使用模拟数据

        Returns:
            核对结果字典
        """
        print(f"\n开始文案核对...")
        print(f"URL: {url}")
        print(f"语言: {lang}")

        # 1. 获取期望文案
        print("\n[步骤1] 获取期望文案...")
        if expected_texts:
            # 直接使用提供的期望文案
            field_names = {}
            expected_list = []
            for field in self.field_mappings:
                field_id = field.get('id')
                if field_id in expected_texts:
                    expected_list.append(ExpectedText(
                        field_id=field_id,
                        field_name=field.get('name', field_id),
                        expected_text=expected_texts[field_id],
                        language=lang
                    ))
                    field_names[field_id] = field.get('name', field_id)
        elif use_mock:
            # 使用模拟数据（测试模式）
            mock_fetcher = MockSheetsFetcher(self._get_mock_data(lang))
            expected_list = mock_fetcher.fetch_expected_texts()
            field_names = {et.field_id: et.field_name for et in expected_list}
        elif sheet_id and sheet_tab:
            # 从Google Sheets获取
            fetcher = SheetsFetcher(self.credentials_path)
            expected_list = fetcher.fetch_expected_texts(sheet_id, sheet_tab, lang)
            field_names = {et.field_id: et.field_name for et in expected_list}
        else:
            print("警告: 未提供期望文案来源，将只提取页面文案")
            expected_list = []
            field_names = {}

        expected_dict = {et.field_id: et.expected_text for et in expected_list}
        print(f"  获取到 {len(expected_list)} 个期望文案字段")

        # 2. 提取页面实际文案
        print("\n[步骤2] 提取页面文案...")
        if self.field_mappings:
            extracted_list = self.extractor.extract_all_fields(url, self.field_mappings, lang)
        else:
            # 无字段映射时，使用通用选择器
            extracted_dict = self.extractor.extract_by_common_selectors(url, lang)
            extracted_list = []
            for selector, text in extracted_dict.items():
                extracted_list.append(ExtractedText(
                    field_id=selector,
                    field_name=selector,
                    text_content=text,
                    selector=selector,
                    element_type='text'
                ))

        actual_dict = {e.field_id: e.text_content for e in extracted_list}
        print(f"  提取到 {len(extracted_list)} 个页面文案字段")

        # 3. 文本比对
        print("\n[步骤3] 执行文本比对...")
        comparison_results = self.comparator.compare_batch(
            expected_dict, actual_dict, field_names
        )
        stats = self.comparator.get_pass_rate(comparison_results)
        print(f"  比对完成: 通过率 {stats['pass_rate']:.1f}%")

        # 4. 阿语特殊校验（如果是阿语）
        validation_results = []
        if lang == 'ar':
            print("\n[步骤4] 执行阿语特殊校验...")
            validation_results = self.validator.validate_batch(
                expected_dict, actual_dict, field_names
            )
            arabic_issues = sum(1 for v in validation_results if v.issues)
            print(f"  校验完成: 发现 {arabic_issues} 个阿语问题")

        # 5. 生成报告
        print("\n[步骤5] 生成报告...")
        md_report = self.reporter.generate_markdown_report(
            comparison_results, validation_results, url, lang
        )
        md_path = self.reporter.save_markdown_report(md_report)
        print(f"  Markdown报告: {md_path}")

        # 生成Excel报告
        try:
            excel_path = self.reporter.generate_excel_report(
                comparison_results, validation_results
            )
            print(f"  Excel报告: {excel_path}")
        except ImportError:
            print("  Excel报告: pandas未安装，跳过")

        # 控制台摘要
        print(self.reporter.generate_console_summary(comparison_results))

        return {
            'comparison_results': comparison_results,
            'validation_results': validation_results,
            'stats': stats,
            'md_report_path': md_path,
            'extracted_texts': actual_dict,
            'expected_texts': expected_dict
        }

    def _get_mock_data(self, lang: str) -> Dict[str, str]:
        """获取模拟数据（用于测试）"""
        mock_data = {
            'en': {
                'banner-title': 'Welcome to Our Event!',
                'banner-subtitle': 'Join us for exciting rewards',
                'cta-primary': 'Join Now',
                'cta-secondary': 'Learn More',
                'rules-title': 'Event Rules',
            },
            'ar': {
                'banner-title': 'مرحبا بكم في فعاليتنا!',
                'banner-subtitle': 'شاركنا للحصول على مكافآت مثيرة',
                'cta-primary': 'شارك الآن',
                'cta-secondary': 'تعلم المزيد',
                'rules-title': 'قواعد الفعالية',
            }
        }
        return mock_data.get(lang, mock_data['en'])


def main():
    """命令行入口"""
    parser = argparse.ArgumentParser(
        description='H5活动页面文案核对工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 使用Google Sheets作为期望文案来源
  python main.py --url "https://example.com/h5" --lang en --sheet-id "xxx" --sheet-tab "文案清单"

  # 使用模拟数据测试
  python main.py --url "https://example.com/h5" --lang ar --mock

  # 使用直接提供的期望文案（JSON文件）
  python main.py --url "https://example.com/h5" --lang en --expected-file "expected.json"
        """
    )

    parser.add_argument('--url', required=True, help='H5页面URL')
    parser.add_argument('--lang', default='en', choices=['en', 'ar'],
                        help='语言代码: en(英语), ar(阿拉伯语)')
    parser.add_argument('--sheet-id', help='Google Sheets文档ID')
    parser.add_argument('--sheet-tab', help='Google Sheets工作表名称')
    parser.add_argument('--credentials', default='data/credentials.json',
                        help='Google Sheets凭证文件路径')
    parser.add_argument('--field-mapping', default='data/field_mapping.yaml',
                        help='字段映射配置文件路径')
    parser.add_argument('--output-dir', default='reports',
                        help='报告输出目录')
    parser.add_argument('--expected-file', help='期望文案JSON文件路径')
    parser.add_argument('--mock', action='store_true',
                        help='使用模拟数据测试')
    parser.add_argument('--threshold', type=float, default=95,
                        help='相似度通过阈值(默认95%%)')
    parser.add_argument('--headless', action='store_true', default=True,
                        help='无头模式运行浏览器')
    parser.add_argument('--screenshot', action='store_true',
                        help='保存页面截图')

    args = parser.parse_args()

    # 检查必要参数
    if not args.mock and not args.sheet_id and not args.expected_file:
        print("警告: 未指定期望文案来源，将使用模拟数据测试模式")
        args.mock = True

    # 从文件加载期望文案（如果指定）
    expected_texts = None
    if args.expected_file:
        import json
        with open(args.expected_file, 'r', encoding='utf-8') as f:
            expected_texts = json.load(f)

    # 创建运行器
    runner = TextVerificationRunner(
        credentials_path=args.credentials,
        field_mapping_path=args.field_mapping,
        output_dir=args.output_dir
    )

    # 设置自定义阈值
    runner.comparator.threshold = args.threshold

    # 设置无头模式
    runner.extractor.headless = args.headless

    # 执行核对
    result = runner.run_verification(
        url=args.url,
        lang=args.lang,
        sheet_id=args.sheet_id,
        sheet_tab=args.sheet_tab,
        expected_texts=expected_texts,
        use_mock=args.mock
    )

    # 保存截图（如果需要）
    if args.screenshot:
        screenshot_path = os.path.join(args.output_dir, 'page_screenshot.png')
        runner.extractor.take_screenshot(args.url, screenshot_path, args.lang)
        print(f"截图已保存: {screenshot_path}")

    return result


if __name__ == '__main__':
    main()