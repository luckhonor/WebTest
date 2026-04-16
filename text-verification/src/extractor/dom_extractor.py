"""DOM文本提取器 - 使用Playwright从页面DOM中提取文本内容"""

import re
from typing import Dict, List, Optional
from dataclasses import dataclass

from playwright.sync_api import sync_playwright, Page, Locator


@dataclass
class ExtractedText:
    """提取的文本数据结构"""
    field_id: str
    field_name: str
    text_content: str
    selector: str
    element_type: str  # text, button, input, etc.


class DOMTextExtractor:
    """使用Playwright从H5页面DOM提取文本"""

    def __init__(self, headless: bool = True, timeout: int = 30000):
        """
        初始化提取器

        Args:
            headless: 是否无头模式运行
            timeout: 页面加载超时时间(ms)
        """
        self.headless = headless
        self.timeout = timeout
        self._browser = None
        self._page = None

    def _launch_browser(self):
        """启动浏览器"""
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=self.headless)

    def _close_browser(self):
        """关闭浏览器"""
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()

    def _create_page(self, lang: str = 'en') -> Page:
        """
        创建页面实例，设置语言环境

        Args:
            lang: 语言代码 (en, ar)
        """
        context = self._browser.new_context(
            locale=lang,
            # 阿语环境设置RTL
            extra_http_headers={
                'Accept-Language': f'{lang},en;q=0.9'
            }
        )
        page = context.new_page()
        page.set_default_timeout(self.timeout)
        return page

    def extract_single_field(self, page: Page, selector: str, field_id: str,
                             field_name: str) -> Optional[ExtractedText]:
        """
        提取单个字段的文本

        Args:
            page: Playwright页面对象
            selector: CSS选择器或XPath
            field_id: 字段ID
            field_name: 字段名称

        Returns:
            ExtractedText对象，若元素不存在返回None
        """
        try:
            locator = page.locator(selector)
            if locator.count() == 0:
                return None

            text_content = locator.first.text_content() or ""
            # 清理文本（去除多余空白）
            text_content = self._clean_text(text_content)

            # 判断元素类型
            element_type = self._get_element_type(locator.first)

            return ExtractedText(
                field_id=field_id,
                field_name=field_name,
                text_content=text_content,
                selector=selector,
                element_type=element_type
            )
        except Exception as e:
            print(f"[提取失败] {field_name}: {e}")
            return None

    def extract_all_fields(self, url: str, field_mappings: List[Dict],
                           lang: str = 'en') -> List[ExtractedText]:
        """
        批量提取所有字段文本

        Args:
            url: 页面URL
            field_mappings: 字段映射配置列表
            lang: 语言代码

        Returns:
            提取结果列表
        """
        results = []

        self._launch_browser()
        try:
            page = self._create_page(lang)
            page.goto(url, wait_until='networkidle')

            # 等待页面稳定
            page.wait_for_load_state('domcontentloaded')

            for field in field_mappings:
                extracted = self.extract_single_field(
                    page=page,
                    selector=field.get('selector', ''),
                    field_id=field.get('id', ''),
                    field_name=field.get('name', '')
                )
                if extracted:
                    results.append(extracted)
                elif field.get('required', False):
                    # 必填字段缺失，记录空值
                    results.append(ExtractedText(
                        field_id=field.get('id', ''),
                        field_name=field.get('name', ''),
                        text_content="[元素未找到]",
                        selector=field.get('selector', ''),
                        element_type='missing'
                    ))

        finally:
            self._close_browser()

        return results

    def extract_by_common_selectors(self, url: str, lang: str = 'en') -> Dict[str, str]:
        """
        使用通用选择器提取页面所有文本（用于无字段映射时）

        Args:
            url: 页面URL
            lang: 语言代码

        Returns:
            {selector: text} 字典
        """
        results = {}

        self._launch_browser()
        try:
            page = self._create_page(lang)
            page.goto(url, wait_until='networkidle')

            # 常见文本元素选择器
            common_selectors = [
                'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                'p', 'span', 'label',
                'button', 'a',
                '[data-testid]',
                '.text', '.title', '.content'
            ]

            for selector in common_selectors:
                locators = page.locator(selector)
                count = locators.count()
                for i in range(count):
                    try:
                        text = locators.nth(i).text_content()
                        if text and self._is_meaningful_text(text):
                            key = f"{selector}[{i}]"
                            results[key] = self._clean_text(text)
                    except:
                        continue

        finally:
            self._close_browser()

        return results

    def _clean_text(self, text: str) -> str:
        """
        清理文本内容

        Args:
            text: 原始文本

        Returns:
            清理后的文本
        """
        # 去除多余空白和换行
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _is_meaningful_text(self, text: str) -> bool:
        """
        判断文本是否有实际意义（排除纯空白、占位符等）

        Args:
            text: 文本内容

        Returns:
            是否有意义的文本
        """
        if not text:
            return False
        cleaned = self._clean_text(text)
        # 排除常见占位符
        placeholders = ['loading...', '...', 'placeholder', '---']
        if cleaned.lower() in placeholders:
            return False
        return len(cleaned) > 0

    def _get_element_type(self, locator: Locator) -> str:
        """
        获取元素类型

        Args:
            locator: Playwright定位器

        Returns:
            元素类型字符串
        """
        try:
            tag = locator.evaluate('el => el.tagName.toLowerCase()')
            type_map = {
                'button': 'button',
                'a': 'link',
                'input': 'input',
                'h1': 'heading',
                'h2': 'heading',
                'h3': 'heading',
                'p': 'text',
                'span': 'text',
                'label': 'label',
                'img': 'image'
            }
            return type_map.get(tag, 'text')
        except:
            return 'unknown'

    def take_screenshot(self, url: str, output_path: str, lang: str = 'en',
                        full_page: bool = True) -> str:
        """
        截取页面截图（用于OCR备用）

        Args:
            url: 页面URL
            output_path: 截图保存路径
            lang: 语言代码
            full_page: 是否全页截图

        Returns:
            截图文件路径
        """
        self._launch_browser()
        try:
            page = self._create_page(lang)
            page.goto(url, wait_until='networkidle')
            page.screenshot(path=output_path, full_page=full_page)
            return output_path
        finally:
            self._close_browser()

    def extract_with_screenshots(self, url: str, field_mappings: List[Dict],
                                  lang: str = 'en', screenshot_dir: str = 'screenshots') -> Dict:
        """
        提取文本并截取每个元素的截图

        Args:
            url: 页面URL
            field_mappings: 字段映射配置
            lang: 语言代码
            screenshot_dir: 截图保存目录

        Returns:
            {
                'texts': [ExtractedText],
                'screenshots': {field_id: screenshot_path},
                'page_screenshot': str
            }
        """
        import os
        os.makedirs(screenshot_dir, exist_ok=True)

        results = {
            'texts': [],
            'screenshots': {},
            'page_screenshot': ''
        }

        self._launch_browser()
        try:
            page = self._create_page(lang)
            page.goto(url, wait_until='networkidle')
            page.wait_for_load_state('domcontentloaded')

            # 截取整体页面截图
            page_screenshot_path = os.path.join(screenshot_dir, 'page_screenshot.png')
            page.screenshot(path=page_screenshot_path, full_page=True)
            results['page_screenshot'] = page_screenshot_path

            # 提取每个字段并截图
            for field in field_mappings:
                selector = field.get('selector', '')
                field_id = field.get('id', '')
                field_name = field.get('name', '')

                try:
                    locator = page.locator(selector)
                    if locator.count() == 0:
                        results['texts'].append(ExtractedText(
                            field_id=field_id,
                            field_name=field_name,
                            text_content="[元素未找到]",
                            selector=selector,
                            element_type='missing'
                        ))
                        continue

                    # 提取文本
                    text_content = locator.first.text_content() or ""
                    text_content = self._clean_text(text_content)
                    element_type = self._get_element_type(locator.first)

                    results['texts'].append(ExtractedText(
                        field_id=field_id,
                        field_name=field_name,
                        text_content=text_content,
                        selector=selector,
                        element_type=element_type
                    ))

                    # 截取元素截图
                    element_screenshot_path = os.path.join(screenshot_dir, f'{field_id}.png')
                    try:
                        locator.first.screenshot(path=element_screenshot_path)
                        results['screenshots'][field_id] = element_screenshot_path
                    except Exception as e:
                        # 元素截图失败，跳过
                        print(f"  截图失败 [{field_name}]: {e}")

                except Exception as e:
                    print(f"  提取失败 [{field_name}]: {e}")
                    results['texts'].append(ExtractedText(
                        field_id=field_id,
                        field_name=field_name,
                        text_content="[提取失败]",
                        selector=selector,
                        element_type='error'
                    ))

        finally:
            self._close_browser()

        return results


# 使用示例
if __name__ == '__main__':
    extractor = DOMTextExtractor(headless=True)

    # 示例字段映射
    fields = [
        {'id': 'banner-title', 'name': 'Banner标题', 'selector': '[data-testid="banner-title"]'},
        {'id': 'cta-btn', 'name': 'CTA按钮', 'selector': '.cta-btn'}
    ]

    # 提取文本
    results = extractor.extract_all_fields(
        url='https://example.com/h5',
        field_mappings=fields,
        lang='en'
    )

    for r in results:
        print(f"{r.field_name}: {r.text_content}")