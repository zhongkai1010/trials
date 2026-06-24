# trials-spider Python 代码编写规范

本项目 Python 工具函数/模块的代码写法规范，重点提升可读性与一致性。

## 必须遵守

1. 函数必须有注释/文档字符串
   - 每个 `def`（尤其是对外调用的工具函数、清洗函数、数据库/名称处理函数）都应有 docstring。
   - docstring 至少包含：函数职责说明、参数/返回值说明（如适用）。

2. 参数必须加注释
   - docstring 里应使用 `Args:`（或同等结构）逐个解释每个参数含义、类型/范围（如适用）。
   - 如果参数是可选项（`Optional[...]` / `None` 可用），需说明 `None` 的语义。

3. 函数内部步骤过多：使用 `# region/# endregion` 分块注释
   - 当函数内部逻辑超过 3-5 步、或包含多个相互独立的处理阶段时，优先使用：
     - `# region 步骤X: ...`
     - `# endregion`
   - 每个 region 的第一句要说明该步骤的目标/输入/输出（简短即可）。

4. return 表达式保持"可读的最后一步"
   - 返回值计算建议分两步：先算 `result`（或关键中间变量），最后统一 `return result.strip()` / `return result`。
   - `return` 行不建议直接套一长串嵌套调用，除非该调用本身非常短且语义明确。

5. 条件与分支：避免多层 `if` 嵌套
   - **目标**：在业务主流程、循环体、对外入口函数中，**尽量只保留一层** `if` / `elif` / `else`（或与 `for` 并列的同一缩进层级），避免 `if` 里再套多层 `if`。
   - **优先手段**（可组合使用）：
     - **卫语句 / 早返回**：先处理无效输入、空值、可跳过的情形，`return` / `continue` 退出，减少后续缩进。
     - **扁平分支**：用 `if` / `elif` / `else` 表达互斥阶段，而不是把下一阶段塞进上一阶段的 `else` 深处。
     - **含义合并**：互斥条件可写成 `if a: ... elif b: ... else: ...`，避免 `if a:` 下再写 `if b:`。
   - **辅助函数**：当一段逻辑需要多步校验或多层判断才能得出结论时，**抽到私有辅助函数**（模块级 `_do_xxx` / `_parse_xxx` 或短小闭包），在辅助函数内部可用早返回 flatten 嵌套；主流程只保留一次函数调用与简单分支。
   - **命名**：辅助函数名应说明意图（例如 `_apply_standard_match`、`_region_fallback_stats`），避免 `_helper1` 这类无信息名称。
   - **边界**：不要为了"零嵌套"强行把无关逻辑拆散；通常 **主流程一层 + 私有函数内可再用早返回** 即可。

6. 函数命名规则
   - **私有函数**：所有仅供模块内部使用的函数（含辅助函数、`@staticmethod` 线程处理函数）必须以下划线 `_` 开头，如 `_parse_city`、`_process_range`。
   - **公共函数**：供外部模块调用的函数采用常规命名（不以 `_` 开头），如 `clean_cn_pure_name`、`classify_name`。
   - 判断标准：如果一个函数只被本文件内的其他函数调用，加 `_`；如果被 `import` 到其他文件使用，不加 `_`。

7. 文件内函数排序规范
   - **自顶向下**：按函数调用链的**正序**排列——对外暴露的公共函数放最上方，被调用的私有函数按调用顺序依次向下排列。
   - **公共函数在文件最顶部**：所有对外暴露的公共函数（不含 `_` 前缀）必须放在文件开头，作为模块的"入口"。
   - 排序原则：读者从文件头读到文件尾时，先看到对外接口和高层调用流程，再看到底层实现细节，符合"先总后分"的阅读直觉。

## 参考写法（示例）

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

### 控制流扁平化（示例）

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

推荐：主流程一层分支 + 细节进辅助函数（辅助函数内用早返回）：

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

### 函数命名与排序示例

**不推荐**（公共函数与私有函数混杂，排序无规则）：

```python
# name_cn_pure.py

def clean_cn_pure_name(text: str | None) -> str:
    """清洗纯中文机构名称（公共函数）。"""
    s = _strip_title_suffix(text)
    s = _normalize_hospital_name(s)
    return _remove_brackets(s)


def _normalize_hospital_name(text: str) -> str:
    """将医院名称中的简称替换为全称。"""
    ...


def _strip_title_suffix(text: str) -> str:
    """去除名称末尾的职称后缀。"""
    ...


def _remove_brackets(text: str) -> str:
    """去除名称中的括号及其内容。"""
    ...
```

**推荐**（自顶向下排列，公共函数在文件最顶部）：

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

## 适用范围

- `apps/institution/utils/name_*.py` 等"名称清洗/规范化工具"类文件
- 其它需要统一代码可读性的 Python 工具函数/模块
- `database/repositories/` 和 `database/models/` 中的方法参考各自规范
