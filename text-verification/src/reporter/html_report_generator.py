"""HTML报告生成器 - 生成可视化的H5网页报告"""

import os
from datetime import datetime
from typing import Dict, List
from dataclasses import dataclass

from comparator.text_comparator import ComparisonResult
from validator.arabic_validator import ValidationResult


# CSS样式模板（独立定义，避免f-string冲突）
HTML_CSS = '''
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }

        .header {
            background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }

        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }

        .header .meta {
            font-size: 0.9em;
            opacity: 0.8;
        }

        .stats-section {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 20px;
            padding: 30px;
            background: #f8f9fa;
        }

        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 12px;
            text-align: center;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            transition: transform 0.3s;
        }

        .stat-card:hover {
            transform: translateY(-5px);
        }

        .stat-card.pass { border-left: 4px solid #28a745; }
        .stat-card.fail { border-left: 4px solid #dc3545; }
        .stat-card.missing { border-left: 4px solid #ffc107; }
        .stat-card.rate { border-left: 4px solid #17a2b8; }

        .stat-number {
            font-size: 2.5em;
            font-weight: bold;
            margin-bottom: 5px;
        }

        .stat-label {
            color: #666;
            font-size: 0.9em;
        }

        .page-screenshot-section {
            padding: 30px;
            background: white;
        }

        .section-title {
            font-size: 1.5em;
            color: #333;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #eee;
        }

        .screenshot-container {
            text-align: center;
            overflow: hidden;
            border-radius: 8px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.15);
        }

        .screenshot-container img {
            max-width: 100%;
            height: auto;
            display: block;
        }

        .results-section {
            padding: 30px;
        }

        .result-card {
            background: white;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            border-left: 4px solid #ddd;
            transition: all 0.3s;
        }

        .result-card:hover {
            box-shadow: 0 8px 25px rgba(0,0,0,0.15);
        }

        .result-card.pass { border-left-color: #28a745; background: #f0fff4; }
        .result-card.fail { border-left-color: #dc3545; background: #fff5f5; }
        .result-card.missing { border-left-color: #ffc107; background: #fffaf0; }

        .result-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }

        .field-name {
            font-size: 1.2em;
            font-weight: 600;
            color: #333;
        }

        .status-badge {
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 600;
        }

        .status-pass { background: #28a745; color: white; }
        .status-fail { background: #dc3545; color: white; }
        .status-missing { background: #ffc107; color: #333; }

        .similarity-bar {
            height: 8px;
            background: #eee;
            border-radius: 4px;
            margin: 15px 0;
            overflow: hidden;
        }

        .similarity-fill {
            height: 100%;
            border-radius: 4px;
            transition: width 0.5s;
        }

        .similarity-fill.high { background: #28a745; }
        .similarity-fill.medium { background: #ffc107; }
        .similarity-fill.low { background: #dc3545; }

        .text-compare {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            margin-top: 15px;
        }

        .text-box {
            padding: 15px;
            border-radius: 8px;
            background: #f8f9fa;
        }

        .text-box.expected { border: 2px solid #17a2b8; }
        .text-box.actual { border: 2px solid #6c757d; }

        .text-label {
            font-size: 0.85em;
            color: #666;
            margin-bottom: 8px;
            font-weight: 600;
        }

        .text-content {
            font-size: 1em;
            color: #333;
            word-break: break-word;
        }

        .text-content.arabic {
            direction: rtl;
            text-align: right;
        }

        .field-screenshot {
            margin-top: 15px;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }

        .field-screenshot img {
            max-width: 100%;
            display: block;
        }

        .validation-section {
            padding: 30px;
            background: #f8f9fa;
        }

        .validation-table {
            width: 100%;
            border-collapse: collapse;
            background: white;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }

        .validation-table th {
            background: #343a40;
            color: white;
            padding: 15px;
            text-align: left;
        }

        .validation-table td {
            padding: 12px 15px;
            border-bottom: 1px solid #eee;
        }

        .validation-table tr:hover {
            background: #f5f5f5;
        }

        .icon-check { color: #28a745; font-size: 1.2em; }
        .icon-cross { color: #dc3545; font-size: 1.2em; }

        .footer {
            padding: 20px;
            text-align: center;
            color: #666;
            background: #f8f9fa;
        }

        .download-links {
            display: flex;
            justify-content: center;
            gap: 15px;
            margin-top: 30px;
        }

        .download-btn {
            padding: 12px 24px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 600;
            transition: transform 0.3s;
        }

        .download-btn:hover {
            transform: translateY(-3px);
        }

        @media (max-width: 768px) {
            .text-compare {
                grid-template-columns: 1fr;
            }
            .header h1 {
                font-size: 1.8em;
            }
        }
    </style>
'''


class HTMLReportGenerator:
    """HTML网页报告生成器"""

    def __init__(self, output_dir: str = 'reports'):
        self.output_dir = output_dir

    def generate_html_report(self,
                             comparison_results: List[ComparisonResult],
                             validation_results: List[ValidationResult] = None,
                             page_url: str = '',
                             language: str = 'en',
                             screenshots: Dict[str, str] = None,
                             page_screenshot: str = None) -> str:
        """生成HTML网页格式报告"""

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # 统计数据
        passed = sum(1 for r in comparison_results if r.status == 'PASS')
        failed = sum(1 for r in comparison_results if r.status == 'FAIL')
        missing = sum(1 for r in comparison_results if r.status == 'MISSING')
        total = len(comparison_results)
        pass_rate = (passed / total * 100) if total > 0 else 0

        # 构建HTML
        html_parts = []

        # HTML头
        html_parts.append(f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>文案核对报告 - {self._get_url_path(page_url)}</title>
{HTML_CSS}
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>文案核对报告</h1>
            <div class="meta">
                <p>页面: {page_url}</p>
                <p>语言: {self._get_lang_name(language)}</p>
                <p>时间: {timestamp}</p>
            </div>
        </div>

        <div class="stats-section">
            <div class="stat-card pass">
                <div class="stat-number">{passed}</div>
                <div class="stat-label">通过</div>
            </div>
            <div class="stat-card fail">
                <div class="stat-number">{failed}</div>
                <div class="stat-label">失败</div>
            </div>
            <div class="stat-card missing">
                <div class="stat-number">{missing}</div>
                <div class="stat-label">缺失</div>
            </div>
            <div class="stat-card rate">
                <div class="stat-number">{pass_rate:.1f}%</div>
                <div class="stat-label">通过率</div>
            </div>
        </div>
''')

        # 页面整体截图
        if page_screenshot:
            screenshot_rel = "page_screenshot.png"
            html_parts.append(f'''
        <div class="page-screenshot-section">
            <h2 class="section-title">页面整体截图</h2>
            <div class="screenshot-container">
                <img src="{screenshot_rel}" alt="页面截图">
            </div>
        </div>
''')

        # 文案差异详情
        html_parts.append('''
        <div class="results-section">
            <h2 class="section-title">文案差异详情</h2>
''')

        for result in comparison_results:
            status_class = result.status.lower()
            status_text = self._get_status_text(result.status)

            # 相似度颜色
            if result.similarity >= 95:
                sim_class = 'high'
            elif result.similarity >= 70:
                sim_class = 'medium'
            else:
                sim_class = 'low'

            expected_text = result.expected or ''
            actual_text = result.actual or ''

            # 判断是否阿语
            is_arabic = self._is_arabic(expected_text) or self._is_arabic(actual_text)
            arabic_class = 'arabic' if is_arabic else ''

            # 字段截图
            field_screenshot_html = ''
            if screenshots and result.field_id in screenshots:
                field_shot_rel = os.path.basename(screenshots[result.field_id])
                field_screenshot_html = f'''
            <div class="field-screenshot">
                <div class="text-label">文案区域截图</div>
                <img src="screenshots/{field_shot_rel}" alt="{result.field_name}">
            </div>
'''

            html_parts.append(f'''
            <div class="result-card {status_class}">
                <div class="result-header">
                    <span class="field-name">{result.field_name} ({result.field_id})</span>
                    <span class="status-badge status-{status_class}">{status_text}</span>
                </div>

                <div class="similarity-bar">
                    <div class="similarity-fill {sim_class}" style="width: {result.similarity}%"></div>
                </div>
                <div style="text-align: right; color: #666; font-size: 0.9em;">相似度: {result.similarity:.1f}%</div>

                <div class="text-compare">
                    <div class="text-box expected">
                        <div class="text-label">期望文案</div>
                        <div class="text-content {arabic_class}">{expected_text}</div>
                    </div>
                    <div class="text-box actual">
                        <div class="text-label">实际文案</div>
                        <div class="text-content {arabic_class}">{actual_text}</div>
                    </div>
                </div>

                {field_screenshot_html}

                <div style="margin-top: 10px; padding: 10px; background: #f0f0f0; border-radius: 4px; font-size: 0.85em; color: #666;">
                    <strong>差异详情:</strong> {result.diff_details}
                </div>
            </div>
''')

        html_parts.append('''
        </div>
''')

        # 阿语校验结果
        if validation_results and len(validation_results) > 0:
            html_parts.append('''
        <div class="validation-section">
            <h2 class="section-title">阿语特殊校验</h2>
            <table class="validation-table">
                <thead>
                    <tr>
                        <th>字段名称</th>
                        <th>方向</th>
                        <th>RTL正确</th>
                        <th>连字符</th>
                        <th>问题</th>
                    </tr>
                </thead>
                <tbody>
''')
            for v in validation_results:
                rtl_icon = 'OK' if v.rtl_correct else 'X'
                connected_icon = 'OK' if v.connected_chars_ok else 'X'
                issues_text = '; '.join(v.issues[:3]) if v.issues else '无'

                html_parts.append(f'''
                    <tr>
                        <td>{v.field_name}</td>
                        <td>{v.direction}</td>
                        <td>{rtl_icon}</td>
                        <td>{connected_icon}</td>
                        <td>{issues_text}</td>
                    </tr>
''')

            html_parts.append('''
                </tbody>
            </table>
        </div>
''')

        # 下载链接
        html_parts.append('''
        <div class="download-links">
            <a href="report.md" class="download-btn">下载 Markdown</a>
            <a href="report.xlsx" class="download-btn">下载 Excel</a>
            <a href="page_screenshot.png" class="download-btn">下载截图</a>
        </div>
''')

        # 页脚
        html_parts.append(f'''
        <div class="footer">
            <p>文案核对工具 v1.0 | Claude Code 自动化测试</p>
            <p>报告生成时间: {timestamp}</p>
        </div>
    </div>
</body>
</html>
''')

        return ''.join(html_parts)

    def save_html_report(self, html_content: str, output_dir: str) -> str:
        """保存HTML报告"""
        filepath = os.path.join(output_dir, 'index.html')
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        return filepath

    def _get_url_path(self, url: str) -> str:
        """从URL提取路径名称"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            path = parsed.path.strip('/')
            if path:
                return path.split('/')[0] if '/' in path else path
            return 'unknown'
        except:
            return 'unknown'

    def _get_lang_name(self, lang: str) -> str:
        """获取语言名称"""
        lang_map = {'en': '英语', 'ar': '阿拉伯语', 'zh': '中文'}
        return lang_map.get(lang, lang)

    def _get_status_text(self, status: str) -> str:
        """获取状态文本"""
        status_map = {
            'PASS': 'PASS',
            'FAIL': 'FAIL',
            'MISSING': 'MISS',
            'WARNING': 'WARN',
            'EXTRA': 'EXTRA'
        }
        return status_map.get(status, status)

    def _is_arabic(self, text: str) -> bool:
        """检测是否阿语"""
        if not text:
            return False
        for char in text:
            code = ord(char)
            if 0x0600 <= code <= 0x06FF:
                return True
        return False