# Text Verification - 文案核对功能

## 简介
H5活动页面多语言文案自动核对工具，支持英语和阿拉伯语，自动比对页面实际文案与协作文档期望文案的差异。

## 功能特性
- ✅ DOM文本自动提取（Playwright）
- ✅ Google Sheets期望文案读取
- ✅ Levenshtein相似度比对
- ✅ 阿语RTL方向性校验
- ✅ Markdown/Excel双格式报告

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 配置Google Sheets API
1. 在[Google Cloud Console](https://console.cloud.google.com/)创建项目
2. 启用Google Sheets API
3. 创建Service Account，下载credentials.json
4. 将Sheet文档共享给Service Account邮箱

### 3. 配置字段映射
编辑 `data/field_mapping.yaml`:
```yaml
fields:
  - id: "banner-title"
    name: "Banner标题"
    selector: "[data-testid='banner-title']"
  - id: "cta-button"
    name: "CTA按钮"
    selector: ".cta-btn"
```

### 4. 运行核对
```bash
python src/main.py --url "https://example.com/h5" --lang en --sheet-id "xxx"
```

## 输出示例
| 字段 | 期望文案 | 实际文案 | 相似度 | 状态 |
|-----|---------|---------|-------|-----|
| Banner标题 | Welcome! | Welcome | 94% | ❌ |
| CTA按钮 | Join Now | Join Now | 100% | ✅ |

## 项目结构
```
text-verification/
├── docs/           # 文档
├── src/            # 源代码
│   ├── extractor/  # 文本提取
│   ├── fetcher/    # 文档获取
│   ├── comparator/ # 文本比对
│   ├── validator/  # 阿语校验
│   └── reporter/   # 报告生成
├── tests/          # 测试用例
├── data/           # 配置数据
└── requirements.txt
```

## 技术文档
- [技术设计文档](docs/technical_design.md)