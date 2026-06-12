# trials-spider 公共函数注释规范

适用于 `trials-spider/common/` 和 `trials-spider/apps/*/utils/` 下所有公共函数文件。

## 总原则

每个公共函数必须写明**参数说明**和**内部处理逻辑说明**。注释应当让读者不读代码就能理解函数做了什么、怎么做的。

## 注释层级

### 简单函数（逻辑 ≤ 3 步）

用一句话概述处理逻辑：

```python
def strip_punctuation(text: str) -> str:
    """去除字符串末尾的标点符号。

    将 text 末尾的常见中英文标点（。！？,.!? 等）逐个移除，返回清理后的字符串。

    Args:
        text: 待处理的原始字符串。

    Returns:
        去除末尾标点后的字符串。
    """
    result = text.strip()
    for ch in "。！？,.!?":
        result = result.rstrip(ch)  # 逐个移除末尾匹配字符
    return result
```

### 复杂函数（逻辑 > 3 步）

用 1、2、3 编号逐行说明处理流程，每个分支和关键调用加单行注释：

```python
def clean_cn_pure_name(text: str | None) -> str:
    """清洗纯中文机构名称。

    处理流程：
    1. 空值校验，None 或空字符串直接返回空。
    2. 去除名称末尾的机构类型后缀（如"医院"、"中心"）。
    3. 统一医院名称中的简称（如"附一"→"第一附属医院"）。
    4. 去除括号及其内容（如"（三级甲等）"）。
    5. 合并多余空白，返回清洗结果。

    Args:
        text: 原始机构名称；为 None 时返回空字符串。

    Returns:
        清洗后的标准机构名称。
    """
    if not text or not text.strip():  # 空值校验
        return ""

    s = text.strip()

    s = _strip_institution_suffix(s)  # 步骤2：去除类型后缀
    s = _normalize_hospital_abbr(s)  # 步骤3：统一医院简称
    s = _remove_bracket_content(s)   # 步骤4：去除括号内容

    return " ".join(s.split())  # 步骤5：合并空白
```

## 单行注释要求

函数内部的 `if` 判断、`for` 循环、关键函数调用必须加单行中文注释，说明**业务意图**而非翻译代码：

```python
result = text.strip()

if len(result) < 2:                        # 名称过短无意义，跳过
    return ""

for pattern in _REMOVE_PATTERNS:           # 逐条匹配清洗规则
    result = pattern.sub("", result)

city = extract_city(result)                # 提取城市信息用于后续区域匹配
if city and city not in _KNOWN_CITIES:     # 未知城市视为解析失败
    return result
```

## 适用范围

- `trials-spider/common/` 下所有 `.py` 文件中的公共函数
- `trials-spider/apps/*/utils/` 下所有 `.py` 文件中的公共函数
- 私有函数（`_` 前缀）建议遵循相同规范，但不强制要求
