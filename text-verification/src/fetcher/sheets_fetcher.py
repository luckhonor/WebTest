"""Google Sheets数据获取器 - 从Google Sheets读取期望文案"""

import os
from typing import Dict, List, Optional
from dataclasses import dataclass

try:
    import gspread
    HAS_GSPREAD = True
except ImportError:
    HAS_GSPREAD = False


@dataclass
class ExpectedText:
    """期望文案数据结构"""
    field_id: str
    field_name: str
    expected_text: str
    language: str
    notes: str = ""


class SheetsFetcher:
    """从Google Sheets获取期望文案"""

    def __init__(self, credentials_path: str = None):
        """
        初始化Google Sheets获取器

        Args:
            credentials_path: Service Account凭证JSON文件路径
                             如果未提供，将使用环境变量或默认路径
        """
        if not HAS_GSPREAD:
            raise ImportError("gspread未安装，请运行: pip install gspread google-auth")

        # 确定凭证路径
        if credentials_path is None:
            credentials_path = os.environ.get('GOOGLE_SHEETS_CREDENTIALS',
                                            'data/credentials.json')

        if not os.path.exists(credentials_path):
            raise FileNotFoundError(
                f"凭证文件不存在: {credentials_path}\n"
                "请从Google Cloud Console下载Service Account凭证"
            )

        self.client = gspread.service_account(filename=credentials_path)

    def open_sheet(self, sheet_id: str) -> gspread.Worksheet:
        """
        打开指定的Sheet文档

        Args:
            sheet_id: Google Sheets文档ID（从URL中提取）

        Returns:
            Sheet对象
        """
        try:
            spreadsheet = self.client.open_by_key(sheet_id)
            return spreadsheet
        except gspread.exceptions.APIError as e:
            raise Exception(f"无法访问Sheet文档: {e}\n请确认已将文档共享给Service Account")

    def get_worksheet(self, spreadsheet: gspread.Spreadsheet,
                      tab_name: str) -> gspread.Worksheet:
        """
        获取指定的工作表（Tab）

        Args:
            spreadsheet: Spreadsheet对象
            tab_name: 工作表名称

        Returns:
            Worksheet对象
        """
        try:
            return spreadsheet.worksheet(tab_name)
        except gspread.exceptions.WorksheetNotFound:
            raise Exception(f"工作表不存在: {tab_name}")

    def fetch_all_records(self, sheet_id: str, tab: str) -> List[Dict]:
        """
        获取工作表所有记录

        Args:
            sheet_id: Sheet文档ID
            tab: 工作表名称

        Returns:
            记录列表 [{列名: 值}]
        """
        spreadsheet = self.open_sheet(sheet_id)
        worksheet = self.get_worksheet(spreadsheet, tab)
        records = worksheet.get_all_records()
        return records

    def fetch_expected_texts(self, sheet_id: str, tab: str,
                             lang: str = 'en',
                             field_col: str = 'field_id',
                             name_col: str = 'field_name',
                             text_col: str = None) -> List[ExpectedText]:
        """
        获取期望文案列表

        Args:
            sheet_id: Sheet文档ID
            tab: 工作表名称
            lang: 语言代码 (en, ar)
            field_col: 字段ID列名
            name_col: 字段名称列名
            text_col: 文案列名（如果为None，自动根据语言选择）
                      - 英语: 'text_en' 或 'en'
                      - 阿语: 'text_ar' 或 'ar'

        Returns:
            ExpectedText列表
        """
        # 自动确定文案列名
        if text_col is None:
            text_col = f'text_{lang}' if lang in ['en', 'ar'] else lang

        records = self.fetch_all_records(sheet_id, tab)

        expected_texts = []
        for record in records:
            # 检查必填列是否存在
            if field_col not in record:
                continue

            field_id = record.get(field_col, '')
            field_name = record.get(name_col, field_id)
            expected_text = record.get(text_col, '')
            notes = record.get('notes', '')

            # 只保留有文案的记录
            if expected_text:
                expected_texts.append(ExpectedText(
                    field_id=field_id,
                    field_name=field_name,
                    expected_text=expected_text,
                    language=lang,
                    notes=notes
                ))

        return expected_texts

    def fetch_texts_as_dict(self, sheet_id: str, tab: str,
                            lang: str = 'en',
                            key_col: str = 'field_id',
                            text_col: str = None) -> Dict[str, str]:
        """
        获取期望文案字典

        Args:
            sheet_id: Sheet文档ID
            tab: 工作表名称
            lang: 语言代码
            key_col: 作为键的列名
            text_col: 文案列名

        Returns:
            {field_id: expected_text} 字典
        """
        expected_texts = self.fetch_expected_texts(sheet_id, tab, lang,
                                                    field_col=key_col,
                                                    text_col=text_col)
        return {et.field_id: et.expected_text for et in expected_texts}

    def fetch_multilingual_texts(self, sheet_id: str, tab: str,
                                 languages: List[str] = ['en', 'ar']) -> Dict[str, Dict[str, str]]:
        """
        获取多语言期望文案

        Args:
            sheet_id: Sheet文档ID
            tab: 工作表名称
            languages: 语言列表

        Returns:
            {field_id: {lang: text}} 字典
        """
        spreadsheet = self.open_sheet(sheet_id)
        worksheet = self.get_worksheet(spreadsheet, tab)
        records = worksheet.get_all_records()

        multilingual = {}
        for record in records:
            field_id = record.get('field_id', '')
            if not field_id:
                continue

            texts_by_lang = {}
            for lang in languages:
                text_col = f'text_{lang}'
                text = record.get(text_col, '')
                if text:
                    texts_by_lang[lang] = text

            if texts_by_lang:
                multilingual[field_id] = texts_by_lang

        return multilingual

    def update_cell(self, sheet_id: str, tab: str,
                    row: int, col: int, value: str):
        """
        更新单元格内容（可用于标记验证状态）

        Args:
            sheet_id: Sheet文档ID
            tab: 工作表名称
            row: 行号（从1开始）
            col: 列号（从1开始）
            value: 新值
        """
        spreadsheet = self.open_sheet(sheet_id)
        worksheet = self.get_worksheet(spreadsheet, tab)
        worksheet.update_cell(row, col, value)

    def append_row(self, sheet_id: str, tab: str,
                   values: List[str]):
        """
        在工作表末尾添加一行

        Args:
            sheet_id: Sheet文档ID
            tab: 工作表名称
            values: 行数据列表
        """
        spreadsheet = self.open_sheet(sheet_id)
        worksheet = self.get_worksheet(spreadsheet, tab)
        worksheet.append_row(values)


class MockSheetsFetcher:
    """模拟数据获取器（用于测试）"""

    def __init__(self, mock_data: Dict[str, str] = None):
        """
        初始化模拟获取器

        Args:
            mock_data: 模拟数据字典
        """
        self.mock_data = mock_data or {}

    def fetch_texts_as_dict(self, sheet_id: str = None, tab: str = None,
                            lang: str = 'en') -> Dict[str, str]:
        """返回模拟数据"""
        return self.mock_data

    def fetch_expected_texts(self, sheet_id: str = None, tab: str = None,
                             lang: str = 'en') -> List[ExpectedText]:
        """返回模拟期望文案列表"""
        return [
            ExpectedText(field_id=k, field_name=k, expected_text=v, language=lang)
            for k, v in self.mock_data.items()
        ]


# 使用示例
if __name__ == '__main__':
    if HAS_GSPREAD:
        # 实际使用示例
        fetcher = SheetsFetcher('data/credentials.json')

        # 获取英语文案
        texts_en = fetcher.fetch_texts_as_dict(
            sheet_id='your-sheet-id',
            tab='文案清单',
            lang='en'
        )
        print("英语文案:", texts_en)

        # 获取阿语文案
        texts_ar = fetcher.fetch_texts_as_dict(
            sheet_id='your-sheet-id',
            tab='文案清单',
            lang='ar'
        )
        print("阿语文案:", texts_ar)
    else:
        # 使用模拟数据测试
        mock_fetcher = MockSheetsFetcher({
            'banner-title': 'Welcome!',
            'cta-btn': 'Join Now'
        })
        print("模拟数据:", mock_fetcher.fetch_texts_as_dict())