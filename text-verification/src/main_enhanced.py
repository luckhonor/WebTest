"""文案核对功能 - 主程序入口（增强版）"""

import argparse
import os
import sys
import json
import yaml
from typing import Dict, List, Optional
from urllib.parse import urlparse
from datetime import datetime

# 添加src目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extractor.dom_extractor import DOMTextExtractor, ExtractedText
from fetcher.sheets_fetcher import SheetsFetcher, ExpectedText, MockSheetsFetcher
from comparator.text_comparator import TextComparator, ComparisonResult
from validator.arabic_validator import ArabicValidator, ValidationResult
from reporter.report_generator import ReportGenerator
from reporter.html_report_generator import HTMLReportGenerator


def get_url_path_name(url: str) -> str:
    """
    从URL提取路径名称作为报告目录名

    Args:
        url: 页面URL

    Returns:
        路径名称，如 'relationship_style_test'
    """
    try:
        parsed = urlparse(url)
        path = parsed.path.strip('/')
        if path:
            # 取第一个路径段，去掉文件扩展名
            first_segment = path.split('/')[0]
            # 去掉可能的文件扩展名
            if '.' in first_segment:
                first_segment = first_segment.rsplit('.', 1)[0]
            return first_segment
        # 如果没有路径，使用域名
        return parsed.netloc.replace('.', '_')
    except:
        return 'unknown_report'


def create_report_directory(base_dir: str, url: str) -> str:
    """
    创建以URL路径命名的报告目录

    Args:
        base_dir: 基础报告目录
        url: 页面URL

    Returns:
        创建的报告目录路径
    """
    path_name = get_url_path_name(url)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_dir = os.path.join(base_dir, f"{path_name}_{timestamp}")
    os.makedirs(report_dir, exist_ok=True)
    os.makedirs(os.path.join(report_dir, 'screenshots'), exist_ok=True)
    return report_dir


class TextVerificationRunner:
    """文案核对运行器（增强版）"""

    def __init__(self, credentials_path: str = None,
                 field_mapping_path: str = None,
                 output_dir: str = 'reports'):
        self.credentials_path = credentials_path
        self.field_mapping_path = field_mapping_path
        self.output_dir = output_dir

        self.extractor = DOMTextExtractor(headless=True)
        self.comparator = TextComparator(threshold=95)
        self.validator = ArabicValidator()
        self.md_reporter = ReportGenerator()
        self.html_reporter = HTMLReportGenerator()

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
                         use_mock: bool = False,
                         with_screenshots: bool = True) -> Dict:
        """
        执行文案核对（增强版，支持元素截图和HTML报告）

        Args:
            url: 页面URL
            lang: 语言代码 (en, ar)
            sheet_id: Google Sheets文档ID
            sheet_tab: 工作表名称
            expected_texts: 直接提供的期望文案
            use_mock: 是否使用模拟数据
            with_screenshots: 是否截取元素截图

        Returns:
            核对结果字典
        """
        print(f"\n{'='*60}")
        print(f"开始文案核对...")
        print(f"{'='*60}")
        print(f"URL: {url}")
        print(f"语言: {lang}")

        # 创建报告目录（以URL路径命名）
        report_dir = create_report_directory(self.output_dir, url)
        screenshot_dir = os.path.join(report_dir, 'screenshots')
        print(f"报告目录: {report_dir}")

        # 1. 获取期望文案
        print(f"\n{'─'*40}")
        print("[步骤1] 获取期望文案...")
        field_names = {f.get('id'): f.get('name', f.get('id')) for f in self.field_mappings}

        if expected_texts:
            expected_dict = expected_texts
        elif use_mock:
            mock_fetcher = MockSheetsFetcher(self._get_mock_data(lang))
            expected_list = mock_fetcher.fetch_expected_texts()
            expected_dict = {et.field_id: et.expected_text for et in expected_list}
        elif sheet_id and sheet_tab:
            fetcher = SheetsFetcher(self.credentials_path)
            expected_list = fetcher.fetch_expected_texts(sheet_id, sheet_tab, lang)
            expected_dict = {et.field_id: et.expected_text for et in expected_list}
        else:
            print("警告: 未提供期望文案来源，使用模拟数据")
            mock_fetcher = MockSheetsFetcher(self._get_mock_data(lang))
            expected_list = mock_fetcher.fetch_expected_texts()
            expected_dict = {et.field_id: et.expected_text for et in expected_list}

        print(f"  期望文案字段数: {len(expected_dict)}")

        # 2. 提取页面文案并截图
        print(f"\n{'─'*40}")
        print("[步骤2] 提取页面文案并截图...")

        if self.field_mappings:
            if with_screenshots:
                extract_result = self.extractor.extract_with_screenshots(
                    url, self.field_mappings, lang, screenshot_dir
                )
                extracted_list = extract_result['texts']
                field_screenshots = extract_result['screenshots']
                page_screenshot = extract_result['page_screenshot']
                print(f"  提取文案字段数: {len(extracted_list)}")
                print(f"  元素截图数: {len(field_screenshots)}")
                print(f"  页面截图: {page_screenshot}")
            else:
                extracted_list = self.extractor.extract_all_fields(url, self.field_mappings, lang)
                field_screenshots = {}
                # 截取整体页面截图
                page_screenshot = os.path.join(report_dir, 'page_screenshot.png')
                self.extractor.take_screenshot(url, page_screenshot, lang)
                print(f"  提取文案字段数: {len(extracted_list)}")
                print(f"  页面截图: {page_screenshot}")
        else:
            # 无字段映射时，使用通用选择器
            extracted_dict = self.extractor.extract_by_common_selectors(url, lang)
            extracted_list = []
            for selector, text in extracted_dict.items():
                extracted_list.append(ExtractedText(
                    field_id=selector, field_name=selector,
                    text_content=text, selector=selector, element_type='text'
                ))
            field_screenshots = {}
            page_screenshot = os.path.join(report_dir, 'page_screenshot.png')
            self.extractor.take_screenshot(url, page_screenshot, lang)

        actual_dict = {e.field_id: e.text_content for e in extracted_list}

        # 3. 文本比对
        print(f"\n{'─'*40}")
        print("[步骤3] 执行文本比对...")
        comparison_results = self.comparator.compare_batch(
            expected_dict, actual_dict, field_names
        )
        stats = self.comparator.get_pass_rate(comparison_results)
        print(f"  通过率: {stats['pass_rate']:.1f}%")
        print(f"  通过: {stats['passed']}, 失败: {stats['failed']}, 缺失: {stats['missing']}")

        # 4. 阿语特殊校验
        validation_results = []
        if lang == 'ar':
            print(f"\n{'─'*40}")
            print("[步骤4] 执行阿语特殊校验...")
            validation_results = self.validator.validate_batch(
                expected_dict, actual_dict, field_names
            )
            arabic_issues = sum(1 for v in validation_results if v.issues)
            print(f"  校验完成: 发现 {arabic_issues} 个问题")

        # 5. 生成报告
        print(f"\n{'─'*40}")
        print("[步骤5] 生成报告...")

        # Markdown报告
        md_report = self.md_reporter.generate_markdown_report(
            comparison_results, validation_results, url, lang
        )
        md_path = os.path.join(report_dir, 'report.md')
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md_report)
        print(f"  Markdown: {md_path}")

        # HTML报告
        html_report = self.html_reporter.generate_html_report(
            comparison_results, validation_results, url, lang,
            screenshots=field_screenshots,
            page_screenshot=page_screenshot
        )
        html_path = self.html_reporter.save_html_report(html_report, report_dir)
        print(f"  HTML: {html_path}")

        # Excel报告
        try:
            import pandas as pd
            excel_path = os.path.join(report_dir, 'report.xlsx')
            self.md_reporter.output_dir = report_dir
            self.md_reporter.generate_excel_report(
                comparison_results, validation_results, 'report.xlsx'
            )
            print(f"  Excel: {excel_path}")
        except ImportError:
            print("  Excel: pandas未安装，跳过")

        # 复制页面截图到报告目录根目录（确保HTML报告可以正确引用）
        if page_screenshot:
            import shutil
            dest_screenshot = os.path.join(report_dir, 'page_screenshot.png')
            if page_screenshot != dest_screenshot:
                shutil.copy(page_screenshot, dest_screenshot)
            print(f"  页面截图: {dest_screenshot}")

        # 保存提取数据JSON
        extracted_json = {
            'url': url,
            'language': lang,
            'timestamp': datetime.now().isoformat(),
            'expected_texts': expected_dict,
            'actual_texts': actual_dict,
            'stats': stats
        }
        json_path = os.path.join(report_dir, 'data.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(extracted_json, f, ensure_ascii=False, indent=2)
        print(f"  数据JSON: {json_path}")

        # 控制台摘要
        print(f"\n{'='*60}")
        print(self.md_reporter.generate_console_summary(comparison_results))
        print(f"{'='*60}")
        print(f"报告已保存至: {report_dir}")
        print(f"HTML报告: {html_path}")
        print(f"{'='*60}")

        return {
            'comparison_results': comparison_results,
            'validation_results': validation_results,
            'stats': stats,
            'report_dir': report_dir,
            'html_report_path': html_path,
            'md_report_path': md_path,
            'page_screenshot': page_screenshot,
            'field_screenshots': field_screenshots,
            'extracted_texts': actual_dict,
            'expected_texts': expected_dict
        }

    def _get_mock_data(self, lang: str) -> Dict[str, str]:
        """获取模拟数据"""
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
        description='H5活动页面文案核对工具（增强版）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 测试模式
  python main.py --url "https://example.com/h5" --lang en --mock

  # 正式核对（阿语）
  python main.py --url "https://example.com/relationship_test" --lang ar --sheet-id "xxx"

  # 使用期望文案JSON文件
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
                        help='报告输出根目录')
    parser.add_argument('--expected-file', help='期望文案JSON文件路径')
    parser.add_argument('--mock', action='store_true',
                        help='使用模拟数据测试')
    parser.add_argument('--threshold', type=float, default=95,
                        help='相似度通过阈值(默认95%%)')
    parser.add_argument('--headless', action='store_true', default=True,
                        help='无头模式运行浏览器')
    parser.add_argument('--screenshots', action='store_true', default=True,
                        help='截取每个文案元素的截图')
    parser.add_argument('--no-screenshots', action='store_true',
                        help='不截取元素截图，只截页面整体')

    args = parser.parse_args()

    # 从文件加载期望文案
    expected_texts = None
    if args.expected_file:
        with open(args.expected_file, 'r', encoding='utf-8') as f:
            expected_texts = json.load(f)

    # 创建运行器
    runner = TextVerificationRunner(
        credentials_path=args.credentials,
        field_mapping_path=args.field_mapping,
        output_dir=args.output_dir
    )

    runner.comparator.threshold = args.threshold
    runner.extractor.headless = args.headless
    with_screenshots = not args.no_screenshots

    # 执行核对
    result = runner.run_verification(
        url=args.url,
        lang=args.lang,
        sheet_id=args.sheet_id,
        sheet_tab=args.sheet_tab,
        expected_texts=expected_texts,
        use_mock=args.mock,
        with_screenshots=with_screenshots
    )

    return result


if __name__ == '__main__':
    main()