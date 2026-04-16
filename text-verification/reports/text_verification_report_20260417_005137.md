# 文案核对报告

> 生成时间: 2026-04-17 00:51:37
> 页面URL: https://test2.qmovies.tv/relationship_style_test/?activityId=695b34dc91350b4d6262ab67&uid=682442329846d23a46fbc084&token=b997fe517d7a43f6aaa94660442a7dbe
> 语言: ar

## 统计概览

| 指标 | 数值 |
|-----|-----|
| 总字段数 | 5 |
| 通过 ✅ | 0 |
| 失败 ❌ | 2 |
| 缺失 ⚠️ | 3 |
| 通过率 | 0.0% |

## 文案差异详情

| 字段ID | 字段名称 | 期望文案 | 实际文案 | 相似度 | 状态 |
|-------|---------|---------|---------|-------|-----|
| banner-title | banner-title | مرحبا بكم في فعاليتنا! | [元素未找到] | 0.0% | ⚠️ |
| banner-subtitle | banner-subtitle | شاركنا للحصول على مكافآت مثيرة | [元素未找到] | 0.0% | ⚠️ |
| cta-primary | cta-primary | شارك الآن | [元素未找到] | 0.0% | ⚠️ |
| cta-secondary | cta-secondary | تعلم المزيد | [未匹配] | 0.0% | ❌ |
| rules-title | rules-title | قواعد الفعالية | [未匹配] | 0.0% | ❌ |

## 失败项详细分析

### cta-secondary (cta-secondary)

- **期望文案**: `تعلم المزيد`
- **实际文案**: `[未匹配]`
- **相似度**: 0.0%
- **差异详情**: 替换: 'تعلم المزيد' -> '[未匹配]'

### rules-title (rules-title)

- **期望文案**: `قواعد الفعالية`
- **实际文案**: `[未匹配]`
- **相似度**: 0.0%
- **差异详情**: 替换: 'قواعد الفعالية' -> '[未匹配]'

## 阿语特殊校验

| 字段ID | 字段名称 | 方向 | RTL正确 | 连字符 | 问题列表 |
|-------|---------|-----|--------|-------|----------|
| banner-title | banner-title | LTR | ❌ | ✅ | 期望RTL方向，实际为LTR |
| banner-subtitle | banner-subtitle | LTR | ❌ | ✅ | 期望RTL方向，实际为LTR |
| cta-primary | cta-primary | LTR | ❌ | ✅ | 期望RTL方向，实际为LTR |
| cta-secondary | cta-secondary | LTR | ❌ | ✅ | 期望RTL方向，实际为LTR |
| rules-title | rules-title | LTR | ❌ | ✅ | 期望RTL方向，实际为LTR |

## Bug报告

- `[文案]-[P1]-[cta-secondary文案不一致]`
  - 期望: `تعلم المزيد`
  - 实际: `[未匹配]`

- `[文案]-[P1]-[rules-title文案不一致]`
  - 期望: `قواعد الفعالية`
  - 实际: `[未匹配]`

