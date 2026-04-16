# 文案核对功能 - 使用指南

## 一、环境准备

### 1.1 安装依赖

```bash
cd E:\Claudecode\WebTest\text-verification
pip install -r requirements.txt
playwright install chromium
```

### 1.2 验证安装

```bash
python -c "from comparator.text_comparator import TextComparator; print('安装成功')"
```

---

## 二、快速测试（模拟数据模式）

无需配置Google Sheets，直接测试功能：

```bash
cd E:\Claudecode\WebTest\text-verification

# 测试英语文案核对
python src/main.py --url "https://example.com" --lang en --mock

# 测试阿语文案核对
python src/main.py --url "https://example.com" --lang ar --mock
```

**输出：**
- `reports/` 目录下生成 Markdown 报告
- 控制台显示通过率统计

---

## 三、正式使用（Google Sheets模式）

### 3.1 配置Google Sheets API

#### 步骤1：创建Google Cloud项目
1. 访问 [Google Cloud Console](https://console.cloud.google.com/)
2. 创建新项目或选择现有项目
3. 启用 **Google Sheets API**

#### 步骤2：创建Service Account
1. 进入 **IAM & Admin > Service Accounts**
2. 点击 **Create Service Account**
3. 填写名称（如：`text-verification`）
4. 点击 **Create and Continue**
5. 角色：选择 **Viewer**
6. 完成创建

#### 步骤3：生成凭证
1. 点击创建的Service Account
2. 进入 **Keys** 标签
3. 点击 **Add Key > Create new key**
4. 选择 **JSON** 格式
5. 下载JSON文件，保存为 `data/credentials.json`

#### 步骤4：共享Sheet文档
1. 打开你的Google Sheets文档
2. 点击 **Share** 按钮
3. 添加Service Account邮箱（从JSON文件中找到`client_email`字段）
4. 权限设置为 **Viewer**

### 3.2 准备文案文档格式

Google Sheets文档建议格式：

| field_id | field_name | text_en | text_ar | notes |
|----------|-----------|---------|---------|-------|
| banner-title | Banner标题 | Welcome! | مرحبا! | 主标题 |
| cta-btn | CTA按钮 | Join Now | شارك الآن | 主按钮 |
| rules-title | 规则标题 | Rules | قواعد | 次标题 |

### 3.3 执行核对命令

```bash
cd E:\Claudecode\WebTest\text-verification

# 英语文案核对
python src/main.py \
  --url "https://your-h5-page.com" \
  --lang en \
  --sheet-id "你的Sheet文档ID" \
  --sheet-tab "文案清单"

# 阿语文案核对
python src/main.py \
  --url "https://your-h5-page.com" \
  --lang ar \
  --sheet-id "你的Sheet文档ID" \
  --sheet-tab "文案清单"
```

**参数说明：**
| 参数 | 说明 | 必填 |
|-----|-----|-----|
| `--url` | H5页面URL | ✅ |
| `--lang` | 语言：en(英语)/ar(阿语) | ✅ |
| `--sheet-id` | Google Sheets文档ID | 使用Sheets模式必填 |
| `--sheet-tab` | 工作表名称 | 使用Sheets模式必填 |
| `--credentials` | 凭证文件路径 | 默认 `data/credentials.json` |
| `--threshold` | 相似度阈值 | 默认 95% |
| `--mock` | 使用模拟数据 | 测试模式 |
| `--screenshot` | 保存截图 | 可选 |

---

## 四、自定义字段映射

编辑 `data/field_mapping.yaml` 配置页面元素定位：

```yaml
fields:
  - id: "banner-title"
    name: "Banner标题"
    selector: "[data-testid='banner-title']"  # CSS选择器
    required: true

  - id: "cta-btn"
    name: "CTA按钮"
    selector: ".cta-button.primary"
    type: "button"

  - id: "rules-content"
    name: "规则内容"
    selector: ".rules-section"
    multiline: true  # 多行文本
```

---

## 五、输出报告

### 5.1 Markdown报告

生成位置：`reports/text_verification_report_xxxx.md`

报告格式示例：
```markdown
# 文案核对报告

> 生成时间: 2026-04-17
> 页面URL: https://example.com
> 语言: en

## 统计概览
| 总字段数 | 通过 ✅ | 失败 ❌ | 通过率 |
|---------|--------|--------|--------|
| 10      | 8      | 2      | 80%    |

## 文案差异详情
| 字段ID | 期望文案 | 实际文案 | 相似度 | 状态 |
|-------|---------|---------|-------|-----|
| banner-title | Welcome! | Welcome | 93% | ⚡ |
| cta-btn | Join Now | Join Now | 100% | ✅ |

## Bug报告
- `[文案]-[P1]-[Banner标题文案不一致]`
```

### 5.2 Excel报告

生成位置：`reports/text_verification_report_xxxx.xlsx`

包含三个Sheet：
- **文案比对** - 详细对比数据
- **统计概览** - 通过率统计
- **阿语校验** - RTL方向检测结果（阿语模式）

---

## 六、常见问题

### Q1: Google Sheets访问失败
```
错误: 无法访问Sheet文档
解决: 确认已将文档共享给Service Account邮箱
```

### Q2: 页面元素未找到
```
错误: [元素未找到]
解决: 检查field_mapping.yaml中的selector是否正确
      可在浏览器开发者工具中验证选择器
```

### Q3: 相似度过低
```
问题: 期望"Hello World"，实际"Hello"，相似度61%
解决: 检查是否存在截断、动态内容等情况
      可使用--threshold参数调整阈值
```

### Q4: 阿语显示乱码
```
问题: Windows终端阿语无法显示
解决: 这是编码问题，不影响报告生成
      报告文件中阿语正常显示
```

---

## 七、Python代码调用

```python
import sys
sys.path.insert(0, 'src')

from comparator.text_comparator import TextComparator
from validator.arabic_validator import ArabicValidator
from reporter.report_generator import ReportGenerator

# 直接比对文本
comparator = TextComparator(threshold=95)
result = comparator.compare_texts("期望文案", "实际文案", "field-id", "字段名")
print(f"相似度: {result.similarity}%, 状态: {result.status}")

# 阿语校验
validator = ArabicValidator()
is_arabic = validator.is_arabic_text("مرحبا")
direction = validator.detect_direction("مرحبا")
print(f"是阿语: {is_arabic}, 方向: {direction}")

# 生成报告
reporter = ReportGenerator()
# ... results为比对结果列表
md_report = reporter.generate_markdown_report(results)
reporter.save_markdown_report(md_report)
```

---

## 八、完整命令示例

```bash
# 基本测试
python src/main.py --url "https://test.com/h5" --lang en --mock

# 正式核对（英语）
python src/main.py \
  --url "https://your-app.com/activity/h5" \
  --lang en \
  --sheet-id "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms" \
  --sheet-tab "文案清单"

# 正式核对（阿语）
python src/main.py \
  --url "https://your-app.com/activity/h5" \
  --lang ar \
  --sheet-id "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms" \
  --sheet-tab "文案清单" \
  --threshold 90

# 保存截图
python src/main.py --url "https://test.com" --lang ar --mock --screenshot
```