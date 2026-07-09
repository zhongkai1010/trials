# Python 代码编写规范

适用范围：monorepo 内所有 Python 子项目（`trials-spider/`、`trials-web-api/`、`trials-cfdi-captcha/`）。

类型检查工具为 **Pyrefly**；各子项目在各自 `pyproject.toml` 的 `[tool.pyrefly]` 中配置 `search-path`、`project-excludes` 等。根目录 `pyrefly.toml` 仅作 monorepo 声明，**不要**在根目录直接 `pyrefly check`。

与 Ruff 的关系：Ruff 负责格式与语法 lint（`scripts/ruff_format.bat`）；Pyrefly 负责静态类型检查（`scripts/pyrefly_check.bat`）。二者互补，**类型问题以 Pyrefly 为准**。

---

## 一、注释规范

### 总原则

每个公共函数必须写明**参数说明**和**内部处理逻辑说明**。注释应当让读者不读代码就能理解函数做了什么、怎么做的。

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

### 单行注释要求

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

---

## 二、代码结构规范

### 1. 函数内部使用 `# region/# endregion` 分块

当函数内部逻辑超过 3-5 步、或包含多个相互独立的处理阶段时，使用 `# region / # endregion` 分块注释。每个 region 的第一句要说明该步骤的目标。

```python
def clean_xxx_name(text: str | None) -> str:
    """清洗 xxx 名称。

    Args:
        text: 原始名称文本；为 None 时返回空字符串。

    Returns:
        清洗后的名称（无首尾空白）。
    """
    # region 1. 基础校验
    s = (text or "").strip()
    if not s:
        return ""
    # endregion

    # region 2. 多步处理
    result = s
    result = some_step(result)
    result = another_step(result)
    # endregion

    return result.strip()
```

### 2. return 表达式保持可读的最后一步

返回值计算建议分两步：先算 `result`（或关键中间变量），最后统一 `return result.strip()` / `return result`。`return` 行不建议直接套一长串嵌套调用。

### 3. 避免多层 `if` 嵌套

**目标**：在业务主流程、循环体、对外入口函数中，尽量只保留一层 `if` / `elif` / `else`。

**优先手段**（可组合使用）：
- **卫语句 / 早返回**：先处理无效输入、空值、可跳过的情形，`return` / `continue` 退出，减少后续缩进。
- **扁平分支**：用 `if` / `elif` / `else` 表达互斥阶段，而不是把下一阶段塞进上一阶段的 `else` 深处。
- **辅助函数**：当一段逻辑需要多步校验或多层判断时，抽到私有辅助函数，在辅助函数内部用早返回 flatten 嵌套。
- **命名**：辅助函数名应说明意图（例如 `_apply_standard_match`、`_region_fallback_stats`），避免 `_helper1` 这类无信息名称。

不推荐（主流程内多层嵌套）：

```python
if not matched:
    if region_json is not None:
        if not address:
            if parse_province(...):
                if parse_city(...):
                    if parse_district(...):
                        update(...)
```

推荐：主流程一层分支 + 细节进辅助函数：

```python
if matched:
    stats["processed"] += 1
elif region_json is None:
    stats["skipped"] += 1
else:
    count_processed, outcome = _region_fallback_stats(db, record_id, row, region_json)
    stats[outcome] += 1
    stats["processed"] += int(count_processed)  # bool 视作 0/1，避免再套一层 if
```

```python
def _region_fallback_stats(...) -> tuple[bool, Literal["updated", "skipped"]]:
    if not record_address:
        ok = _try_hierarchy_region(...)
        return (False, "updated" if ok else "skipped")
    parsed_province, parsed_city, parsed_district = parse_address_with_region_json(...)
    if not (parsed_province or parsed_city or parsed_district):
        return (True, "skipped")
    update_location_fields(...)
    return (True, "updated")
```

### 4. 函数命名规则

- **私有函数**：所有仅供模块内部使用的函数（含辅助函数、`@staticmethod` 线程处理函数）必须以下划线 `_` 开头，如 `_parse_city`、`_process_range`。
- **公共函数**：供外部模块调用的函数采用常规命名（不以 `_` 开头），如 `clean_cn_pure_name`、`classify_name`。
- 判断标准：如果一个函数只被本文件内的其他函数调用，加 `_`；如果被 `import` 到其他文件使用，不加 `_`。

### 5. 文件内函数排序规范

- **自顶向下**：按函数调用链的**正序**排列——对外暴露的公共函数放最上方，被调用的私有函数按调用顺序依次向下排列。
- **公共函数在文件最顶部**：所有对外暴露的公共函数（不含 `_` 前缀）必须放在文件开头，作为模块的"入口"。
- 排序原则：读者从文件头读到文件尾时，先看到对外接口和高层调用流程，再看到底层实现细节，符合"先总后分"的阅读直觉。

**工具函数文件示例**（`name_cn_pure.py`）：

```python
# name_cn_pure.py

def clean_cn_pure_name(text: str | None) -> str:
    """清洗纯中文机构名称（公共函数）。"""
    s = _strip_title_suffix(text)
    s = _normalize_hospital_name(s)
    return _remove_brackets(s)


def _strip_title_suffix(text: str) -> str:
    """去除名称末尾的职称后缀。"""
    ...


def _normalize_hospital_name(text: str) -> str:
    """将医院名称中的简称替换为全称。"""
    ...


def _remove_brackets(text: str) -> str:
    """去除名称中的括号及其内容。"""
    ...
```

**Worker 文件示例**（`run.py`）：

```python
# run.py

class CnPureCleansingWorker(BaseWorker):
    SECTION: ClassVar[str] = "cn_pure_cleansing"

    # region 顶层：配置加载
    def load_config(self): ...
    # endregion

    # region 高层：步骤编排
    def _execute_steps(self): ...
    # endregion

    # region 中层：线程调度
    def _run_thread_fetch(self, cfg, task_ranges): ...
    # endregion

    # region 中层：单线程处理
    @staticmethod
    def _process_range(start_idx, end_idx, thread_id, cfg, logger): ...
    # endregion

    # region 底层：数据库操作
    @staticmethod
    def _upsert_batch(cfg, records, logger): ...
    # endregion
```

排序规则：`load_config`（入口）→ `_execute_steps`（编排）→ `_run_thread_fetch`（调度）→ `_process_range`（线程处理）→ `_upsert_batch`（底层写入）。

---

## 三、类型注解规范

### 1. 改动后运行 Pyrefly 检查

完成 Python 修改后，在 monorepo 根目录执行：

```bash
python scripts/utils/pyrefly_check.py
# 或仅检查当前子项目
python scripts/utils/pyrefly_check.py --module trials-web-api
```

- 脚本默认 `--min-severity warn`，**warn 与 error 均需处理**（含 `unnecessary-type-conversion`、`untyped-import` 等）。
- CI / 仅关心 error 时可用 `--errors-only`。
- 子项目优先使用各自 `.venv` 中的 `pyrefly` 与类型桩包。

### 2. 注解优先于压制

- **优先**补全参数、返回值、关键变量类型，或修正代码使类型成立。
- **禁止**为通过检查而批量添加 `# pyrefly: ignore`；确需压制时须带规则名，例如 `# pyrefly: ignore[bad-argument-type]`，并写明业务原因。
- 过渡期可识别 `# type: ignore`、`# pyright: ignore`（以各子项目 `enabled-ignores` 为准），**新代码优先写 `# pyrefly: ignore[...]`**。

### 3. 禁止冗余类型转换（`unnecessary-type-conversion`）

类型已确定时，不要套 `int()` / `str()` / `float()` / `bool()` / `bytes()` 外壳。

```python
# 不推荐
total = int(await self.session.scalar(count_stmt) or 0)
message = str(exc.detail)
return int(n or 0)

# 推荐
total = await self.session.scalar(count_stmt) or 0
message = exc.detail
return n or 0
```

链式调用去掉冗余 `str()` 时，保留方法链括号：

```python
# 不推荐
name = str(g("药品名称") or "").strip()

# 推荐
name = (g("药品名称") or "").strip()
```

Validator 中参数已是 `int` 时，直接 `return v`，不要 `return int(v)`。

### 4. 禁止冗余 cast（`redundant-cast`）

`cast(T, x)` 仅在静态类型与运行时不一致、且无法通过重构消除时使用。若 `x` 已是 `T`，去掉 `cast`。

```python
# 不推荐
row_id: int | None = cast(int, _rid) if _rid is not None else None

# 推荐
row_id: int | None = _rid
```

### 5. 类内返回类型用 `Self`

Pydantic `model_validator` / 返回自身实例的方法，类体尚未完成定义，**不要**写具体 DTO 类名（会触发 Ruff F821 / Pyrefly 问题），使用 `typing.Self`：

```python
from typing import Self

class RoleCreateDto(SysRoleBase):
    @model_validator(mode="after")
    def _require_role_fields(self) -> Self:
        ...
        return self
```

### 6. 第三方库须有类型桩（`untyped-import`）

导入无内联类型的第三方包时，在对应子项目依赖中补充 **types-*** 包（与 Pyrefly 提示一致），不要默认用 ignore 糊弄。

| 库 | 类型桩包 | 配置位置示例 |
|----|----------|--------------|
| openpyxl | `types-openpyxl` | `trials-web-api/requirements-dev.txt` |
| aiofiles | `types-aiofiles` | `trials-spider/pyproject.toml` |
| PyMySQL | `types-PyMySQL` | `trials-spider/pyproject.toml` |
| tqdm | `types-tqdm` | `trials-spider/pyproject.toml` |
| PyYAML (`import yaml`) | `types-PyYAML` | `trials-cfdi-captcha` dev 依赖 |

仅当库无官方/社区桩、且短期无法补类型时，方可在 `[tool.pyrefly]` 的 `ignore-missing-imports` 中登记模块名（参考 `trials-spider` 对 `playwright` 的做法）。

### 7. 注解书写习惯

- 新模块文件顶部使用 `from __future__ import annotations`（与现有代码保持一致时跟随周边文件）。
- 优先现代联合类型：`str | None`，避免无必要的 `Optional[str]`（除非与周边风格统一）。
- 公开函数、Repository / Service 方法、Worker 对外入口：补全参数与返回值注解。
- `Any` 仅用于边界（JSON 动态字段、ORM 反射等）；能收窄则收窄，不要滥用。
- SQLAlchemy 2.x：`scalar()` / `rowcount` 等已有明确类型时，不要再用 `int()` 包一层。

## 常见问题速查

| Pyrefly 规则 | 处理原则 |
|--------------|----------|
| `unnecessary-type-conversion` | 去掉多余的 `int/str/float/...()` |
| `untyped-import` | 安装 `types-*` 或登记 `ignore-missing-imports` |
| `redundant-cast` | 删除多余 `cast()` |
| `bad-argument-type` / `bad-return` | 修正注解或调用处类型，必要时收窄 `Any` |
| `missing-return` / `missing-param-type` | 补注解或改为明确分支 |

## 与现有规范的关系

- `trials-web-api/**` 的 Service / Repository 层同时遵循对应 `trials-web-api-*-style.md`。
- 本规范统一了注释、代码结构与类型注解要求；与其它规则冲突时，**类型安全要求优先**。

## 禁止事项

- 不要为通过 Pyrefly 而大面积 `pyrefly suppress` 或堆砌 ignore。
- 不要依赖 Ruff `RUF046` 替代 Pyrefly（Ruff 仅覆盖少量语法级冗余 `int()`，无法替代类型感知检查）。
- 不要在 Worker / 业务代码中用 `cast(Any, ...)` 逃避检查（除非与既有第三方边界模式一致且有注释说明）。