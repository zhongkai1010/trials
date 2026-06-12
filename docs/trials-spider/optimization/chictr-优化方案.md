# ChiCTR 项目优化方案

## 第一部分：项目全面分析

### 1.1 项目概述

ChiCTR（中国临床试验注册中心）数据采集项目，位于 `trials-spider/apps/chictr`，负责从 [chictr.org.cn](https://www.chictr.org.cn) 采集临床试验注册数据，包括列表抓取、详情下载、HTML 解析、子表拆分、历史版本采集及试验状态检查等完整流程。

### 1.2 架构设计

项目采用 **BaseWorker 流水线架构**，由 `main.py` 编排 12 个顺序执行的 Worker，每个 Worker 继承 `BaseWorker`，实现 `load_config()` → `_execute_steps()` 的标准生命周期。

```
main.py (run_standard_pipeline)
  └─ 12 个 Worker 顺序执行
       ├─ 每个 Worker: load_config → _execute_steps → make_result
       └─ 多线程 Worker: split_task_ranges → run_thread_pool → _process_range
```

数据流向：

```
ChiCTR 网站 → 列表页 HTML → ctr_trial 表
                              ↓
           详情页 HTML 文件 ← 下载保存
                              ↓
           ctr_trial_detail 表 ← HTML 解析
              ↓       ↓        ↓        ↓
        institution  investigator  ethic  disease 子表
                              ↓
           归档目录 ← 文件迁移
                              ↓
           历史版本列表 → ctr_trial_change 表
                              ↓
           历史版本详情 HTML → ctr_trial_change_detail 表
                              ↓
           状态检查 → 更新 delete_status
```

### 1.3 main.py 编排逻辑

```python
_WORKER_CLASSES = [
    ScraperWorker,          # 1. 列表抓取
    DownloadWorker,         # 2. 详情页下载
    ParserWorker,           # 3. 详情页解析
    InstitutionWorker,      # 4. 机构信息解析
    InvestigatorWorker,     # 5. 研究者信息解析
    EthicsWorker,           # 6. 伦理委员会解析
    DiseaseWorker,          # 7. 目标疾病解析
    ArchiveWorker,          # 8. 文件归档
    ChangeScraperWorker,    # 9. 历史版本列表解析
    ChangeDownloadWorker,   # 10. 历史版本详情下载
    ChangeParserWorker,     # 11. 历史版本详情解析
    StatusCheckWorker,      # 12. 试验状态检查
]
```

通过 `run_standard_pipeline(_WORKER_CLASSES, __file__)` 统一调度，每个 Worker 根据 `config.ini` 中 `enabled` 字段决定是否执行。

### 1.4 config.ini 配置结构

| 节点 | 用途 | 关键配置项 |
|------|------|-----------|
| `[main]` | 应用名称与前缀 | name, prefix |
| `[log]` | 日志配置 | level, log_dir, log_filename, encoding |
| `[database]` | SQLite 配置 | database_path, use_wal_mode, busy_timeout_ms |
| `[browser]` | Playwright 配置 | headless, slow_mo, page_timeout, viewport, locale |
| `[chictr]` | 公共路径 | download_dir, history_download_dir, archive_dir |
| `[scraper]` ~ `[status_check]` | 各 Worker 配置 | name, enabled, log_filename, thread_count 等 |

### 1.5 constants.py

定义项目级常量：详情页 URL 模板、文件扩展名、script 标签清理正则、页面加载状态常量、项目不存在标记文本。

### 1.6 Worker 职责与处理流程

| # | Worker | 职责 | 输入 | 输出 | 多线程 | 浏览器 |
|---|--------|------|------|------|--------|--------|
| 1 | ScraperWorker | 翻页抓取列表表格 | 列表页 URL | ctr_trial | 否 | 是（单线程顺序翻页） |
| 2 | DownloadWorker | 下载详情页 HTML | ctr_trial 未下载记录 | HTML 文件 + is_download 标记 | 是(20) | 是（每线程独立 browser） |
| 3 | ParserWorker | 解析详情页 HTML | HTML 文件 | ctr_trial_detail | 是(20) | 否 |
| 4 | InstitutionWorker | 拆解机构信息 | ctr_trial_detail.recruitment_locations | ctr_trial_institution | 是(20) | 否 |
| 5 | InvestigatorWorker | 拆解研究者信息 | ctr_trial_detail 研究负责人字段 | ctr_trial_investigator | 是(20) | 否 |
| 6 | EthicsWorker | 拆解伦理委员会信息 | ctr_trial_detail 伦理字段 | ctr_trial_ethic | 是(20) | 否 |
| 7 | DiseaseWorker | 拆解目标疾病信息 | ctr_trial_detail 疾病字段 | ctr_trial_disease | 是(20) | 否 |
| 8 | ArchiveWorker | 归档 HTML 文件 | 下载目录 HTML | archive_dir/登记号/ | 是(20) | 否 |
| 9 | ChangeScraperWorker | 解析历史版本列表 | ctr_trial.history_url | ctr_trial_change | 是(10) | 是（每线程独立 browser） |
| 10 | ChangeDownloadWorker | 下载历史版本详情 | ctr_trial_change 未下载记录 | HTML 文件 + is_download 标记 | 是(10) | 是（每线程独立 browser） |
| 11 | ChangeParserWorker | 解析历史版本详情 | HTML 文件 | ctr_trial_change_detail | 是(20) | 否 |
| 12 | StatusCheckWorker | 检查试验是否存在 | ctr_trial delete_status=0 | 更新 delete_status | 是(10) | 是（每线程独立 browser） |

### 1.7 utils/ 工具模块

| 模块 | 功能 | 关键函数 |
|------|------|---------|
| `browser.py` | 浏览器操作封装 | `fetch_chictr_total_pages`（获取总页数）、`get_table_rows_from_page`（解析列表表格）、`open_batch_tabs`（批量开 tab）、`save_page_and_mark`（保存 HTML）、`build_proj_url`（拼接 URL）、`filter_script_tags`（清理 script 标签） |
| `file.py` | 文件操作工具 | `extract_registration_number`（从文件名提取登记号）、`extract_history_version_date`（提取版本日期）、`save_trial_detail_html`（保存详情 HTML）、`save_change_detail_html`（保存历史版本 HTML） |
| `parser_details.py` | 详情页 HTML 解析 | `parse_from_html`（解析全部字段，返回 dict） |
| `parser_history.py` | 历史版本 HTML 解析 | `parse_history_detail_html`（解析历史版本全部字段） |

---

## 第二部分：缺陷与问题识别

### 2.1 规范合规性检查总表

| 检查项 | 1_scraper | 2_download | 3_parser | 4_institution | 5_investigator | 6_ethics | 7_disease | 8_archive | 9_change_scraper | 10_change_download | 11_change_parser | 12_status_check |
|--------|:---------:|:----------:|:--------:|:-------------:|:--------------:|:--------:|:---------:|:---------:|:----------------:|:------------------:|:----------------:|:---------------:|
| 继承 BaseWorker | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Config dataclass | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无 def run() 兼容入口 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无 task.py | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无 _Holder 间接提交 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无独立 _load_xxx_config | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无 apps/*/database/ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| with self.step(n, desc) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| split_task_ranges + run_thread_pool + @staticmethod | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 浏览器线程隔离 | ✅ | ✅ | N/A | N/A | N/A | N/A | N/A | N/A | ✅ | ✅ | N/A | ✅ |
| 批量写入分批+逐条回退 | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | N/A | ❌ | ❌ | ❌ | N/A |
| if/for/函数调用中文注释 | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| 私有函数 _ 前缀 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 公共函数无 _ 前缀 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 函数排序自底向上 | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ |
| docstring 完整 | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ |

### 2.2 关键缺陷与问题

#### 缺陷 1：批量写入缺少分批提交 + 逐条回退机制（高优先级）

**涉及 Worker**：所有涉及数据库写入的 Worker（2_download, 3_parser, 4_institution, 5_investigator, 6_ethics, 7_disease, 9_change_scraper, 10_change_download, 11_change_parser）

**现状**：各 Worker 的 `_process_range` 方法中，逐条写入数据库，但未实现分批提交 + 逐条回退的安全机制。当单条写入失败时，仅做 `error += 1` 计数，部分 Worker（如 ParserWorker）在循环外层使用单一 session，一条失败可能导致整批 session 不可用。

**问题示例**（3_parser/run.py）：

```python
init_db(cfg)
with get_session_local()() as session:
    details_repo = CTRTrialDetailRepository(session)
    for i in range(start_index, end_clamped + 1):
        # ... 逐条 insert_or_replace，无分批提交
        ok = details_repo.insert_or_replace(data)
```

**规范要求**：批量写入应分批提交（upsert 500-1000，insert 200-500），单批失败时逐条重试，确保仅脏数据丢失。

**修改建议**：对写入量大的 Worker，引入 `_safe_batch_upsert` 模式：

```python
@staticmethod
def _safe_batch_upsert(repo, records, batch_size=500):
    """分批 upsert，单批失败不影响其他批次。"""
    total_written, total_failed = 0, 0
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        try:
            total_written += repo.batch_upsert(batch)
        except Exception:
            for record in batch:
                try:
                    repo.batch_upsert([record])
                    total_written += 1
                except Exception:
                    total_failed += 1
    return total_written, total_failed
```

#### 缺陷 2：run.py 中 if/for/函数调用缺少单行中文注释（高优先级）

**涉及文件**：所有 12 个 Worker 的 `run.py`

**现状**：大部分 `if` 判断、`for` 循环和关键函数调用缺少说明业务意图的中文注释。仅有少量注释（如 `# 空 trial_id 记为错误`），但覆盖率远低于规范要求。

**规范要求**：`run.py` 文件中的 `if` 判断、`for` 循环、函数调用必须加单行中文注释，说明业务意图而非翻译代码。

**问题示例**（6_ethics/run.py）：

```python
# 当前：无注释
if ethic_committee_name or ethic_committee_name_en:
    if ethic_repo.insert(...):

# 应改为：
if ethic_committee_name or ethic_committee_name_en:  # 有伦理委员会名称才写入子表
    if ethic_repo.insert(...):  # insert 返回 True 表示新增
```

**修改建议**：逐文件补充注释，重点关注：
- 空值/边界判断（`if not xxx`）
- 循环体（`for row in rows`）
- 关键函数调用（`repo.insert`、`page.goto`、`init_db`）
- 异常处理分支

#### 缺陷 3：函数排序未严格遵循自底向上规则（中优先级）

**涉及文件**：所有 12 个 Worker 的 `run.py`

**现状**：Worker 类中方法排列顺序为 `load_config` → `_execute_steps` → `_run_thread_fetch` → `_process_range`（及辅助方法），这是"自顶向下"的调用链顺序。

**规范要求**：按调用链倒序排列——被调用的底层函数放文件上方，调用其他函数的高层函数依次向下排列。公共函数在文件最底部。

**当前顺序**：
```
load_config (顶层配置加载)
_execute_steps (高层编排)
_run_thread_fetch (中层调度)
_process_range (底层处理)
```

**推荐顺序**：
```
_process_range (底层处理)
_run_thread_fetch (中层调度)
_execute_steps (高层编排)
load_config (顶层配置加载)
```

**修改建议**：对每个 Worker 的方法顺序进行调整，将底层 `@staticmethod` 方法（如 `_process_range`、`_parse_xxx`）移到类定义的前部，高层方法（`_execute_steps`、`load_config`）移到后部。

#### 缺陷 4：部分 Worker 的 load_config 缺少完整 docstring（中优先级）

**涉及文件**：6_ethics/run.py、7_disease/run.py

**现状**：`EthicsWorker.load_config()` 和 `DiseaseWorker.load_config()` 缺少 docstring，不符合"每个公共方法必须加完整 docstring"的规范。

```python
# 6_ethics/run.py - 缺少 docstring
def load_config(self) -> Any:
    db_cfg = load_database_config(self.config, self.logger)
    ...

# 对比 1_scraper/run.py - 有完整 docstring
def load_config(self) -> Any:
    """加载 scraper 与 chictr 节点配置。
    Returns:
        解析后的 ScraperConfig 实例。
    """
```

**修改建议**：为所有缺少 docstring 的 `load_config` 补充标准 docstring。

#### 缺陷 5：_effective_thread_count 方法重复定义（中优先级）

**涉及 Worker**：8_archive, 9_change_scraper, 10_change_download, 11_change_parser, 12_status_check

**现状**：5 个 Worker 各自定义了完全相同的 `_effective_thread_count` 方法：

```python
def _effective_thread_count(self, cfg) -> int:
    if cfg.thread_count is None:
        return max(1, cpu_count() or 1)
    return max(1, int(cfg.thread_count))
```

**修改建议**：将此方法提升到 `BaseWorker` 或提供 `common` 工具函数，避免跨 Worker 重复。

#### 缺陷 6：thread_count 解析逻辑不一致（中优先级）

**涉及文件**：所有 Worker 的 `load_config()`

**现状**：Worker 间 `thread_count` 解析方式不统一：

| Worker | 解析方式 | thread_count 类型 |
|--------|---------|------------------|
| 1_scraper | 无 thread_count | N/A |
| 2_download | `config.getint` 直接取值 | `int` |
| 3_parser ~ 7_disease | 手动解析 `None` 字符串 | `int` |
| 8_archive ~ 12_status_check | 手动解析 `None` 字符串 | `int \| None` |

手动解析 `None` 字符串的代码在 5 个 Worker 中重复出现：

```python
raw_tc = self.config.get(sec, "thread_count", fallback="None")
if raw_tc is None or str(raw_tc).strip().lower() == "none":
    thread_count = cpu_count() or 1
else:
    thread_count = max(1, int(raw_tc))
```

**修改建议**：在 `common/config.py` 中提供 `load_thread_count(config, section)` 工具函数，统一解析逻辑。

#### 缺陷 7：parser_details.py 与 parser_history.py 大量代码重复（高优先级）

**涉及文件**：`utils/parser_details.py`、`utils/parser_history.py`

**现状**：两个文件 80% 以上代码完全重复，包括：
- `_get_try_datetime` — 完全相同
- `_get_text_from_selector` — 完全相同
- `_get_text_list_from_selector` — 完全相同
- `parse_from_html` 与 `parse_history_detail_html` — 字段名和解析逻辑相同，仅 CSS 选择器前缀不同

**差异点**：
- `parser_details.py` 使用 `html > body > div:nth-of-type(1) > div > div:nth-of-type(3) > ...` 完整路径选择器
- `parser_history.py` 使用 `div.retrieve-box > div:nth-of-type(N) > ...` 相对路径选择器
- `parser_history.py` 的 `safety_committee` 解析逻辑略有不同（使用 `/` 分割而非直接 split）

**修改建议**：抽取公共基础函数到 `utils/parser_base.py`，两个解析函数通过参数化选择器前缀复用逻辑：

```python
# utils/parser_base.py
def _get_try_datetime(value: str) -> Optional[str]: ...
def _get_text_from_selector(tree, selector) -> str: ...
def _get_text_list_from_selector(tree, selector) -> list[str]: ...

def _parse_common_fields(tree, selector_prefix: str) -> dict:
    """解析公共字段，selector_prefix 区分详情页与历史版本页。"""
    ...
```

#### 缺陷 8：ScraperWorker 存在重复翻页逻辑（中优先级）

**涉及文件**：1_scraper/run.py

**现状**：`_run_sequential_pages` 方法中，循环体内先 `page.goto(BASE_URL + "?page=" + str(page_num))`，循环末尾又 `page.goto(BASE_URL + "?page=" + str(next_page))`，导致每页实际导航两次（第一次处理当前页，第二次预跳转下一页），且最后一页会多一次无效导航。

```python
for page_num in range(1, total_pages + 1):
    page.goto(BASE_URL + "?page=" + str(page_num))  # 导航到当前页
    # ... 处理当前页 ...
    if page_num < total_pages:
        page.goto(BASE_URL + "?page=" + str(next_page))  # 预跳转下一页
```

**修改建议**：移除循环末尾的预跳转逻辑，让循环自然翻页：

```python
for page_num in range(1, total_pages + 1):
    page.goto(BASE_URL + f"?page={page_num}", timeout=page_timeout)
    if sleep_after_load:
        page.wait_for_timeout(int(sleep_after_load * 1000))
    # ... 处理当前页 ...
```

#### 缺陷 9：ScraperWorker._process_page 中逐条 insert/update 无批量优化（中优先级）

**涉及文件**：1_scraper/run.py

**现状**：`_process_page` 对每行数据逐条调用 `repo.exists_by_registration_number` + `repo.update_by_registration_number` / `repo.insert`，每条记录至少 2 次数据库操作（1 次查询 + 1 次写入），效率低下。

**修改建议**：改为批量 upsert 模式，先收集当前页所有行，再一次性写入：

```python
rows_data = get_table_rows_from_page(page, timeout_table_ms, logger)
# 批量 upsert
with get_session_local()() as session:
    repo = CTRTrialRepository(session)
    for row in rows_data:
        repo.upsert_by_registration_number(rn, **row_fields)
```

#### 缺陷 10：DownloadWorker 每条记录创建新 page 但未充分利用（低优先级）

**涉及文件**：2_download/run.py

**现状**：`_process_range` 中，对每条记录创建新 `page`（`page = create_browser_page(context)`），但规范建议线程内复用 context/page，通过 `page.goto()` 切换 URL。

**当前做法**：
```python
for row in rows:
    page = create_browser_page(context)  # 每条记录新建 page
    try:
        page.goto(url, ...)
        ...
    finally:
        page.close()  # 每条记录关闭 page
```

**规范建议**：
```python
page = create_browser_page(context)  # 线程内复用单个 page
try:
    for row in rows:
        page.goto(url, ...)
        ...
finally:
    page.close()
```

**修改建议**：改为线程内复用单个 page，减少 page 创建/销毁开销。但需注意：若页面存在内存泄漏风险，仍可保持当前逐条创建模式。

#### 缺陷 11：ChangeScraperWorker._process_range 中 session 生命周期过长（中优先级）

**涉及文件**：9_change_scraper/run.py

**现状**：`_process_range` 在最外层使用 `with session_scope(cfg) as session:` 包裹整个处理逻辑（包括 Playwright 浏览器操作），导致数据库 session 在浏览器访问期间一直持有，增加锁竞争风险。

```python
with session_scope(cfg) as session:
    # 查询数据
    rows = trials_repo.get_unupdated_dicts(...)
    # ... 浏览器操作（耗时较长）...
    # 写入数据
    trials_repo.set_is_update(row_id, 1)
```

**修改建议**：将查询和写入分离到不同 session，浏览器操作期间不持有 session：

```python
# 1. 查询阶段：独立 session
with session_scope(cfg) as session:
    rows = CTRTrialRepository(session).get_unupdated_dicts(...)

# 2. 浏览器操作阶段：无 session
with sync_playwright() as playwright:
    # ... 逐条处理 ...

# 3. 写入阶段：独立 session
with session_scope(cfg) as session:
    CTRTrialRepository(session).set_is_update(row_id, 1)
```

#### 缺陷 12：ChangeDownloadWorker._process_range 同样存在 session 生命周期过长（中优先级）

**涉及文件**：10_change_download/run.py

**现状**：与 ChangeScraperWorker 相同的问题，`session_scope` 包裹了 Playwright 浏览器操作。

**修改建议**：同缺陷 11，将查询和写入分离。

#### 缺陷 13：StatusCheckWorker._process_range session 生命周期过长（中优先级）

**涉及文件**：12_status_check/run.py

**现状**：同缺陷 11，`session_scope` 包裹了 Playwright 浏览器操作。

**修改建议**：同缺陷 11。

#### 缺陷 14：parser_details.py 中 CSS 选择器过于脆弱（低优先级）

**涉及文件**：utils/parser_details.py

**现状**：`parse_from_html` 使用大量 `nth-of-type` 定位选择器，如：

```python
"html > body > div:nth-of-type(1) > div > div:nth-of-type(3) > div:nth-of-type(3) > table > tbody > tr:nth-of-type(1) > td:nth-of-type(2)"
```

这种选择器对页面结构变化极其敏感，任何 DOM 层级调整都会导致解析失败。

**修改建议**：优先使用语义化选择器（如 `td.splaceTen`、`a.getview` 等已有 class 选择器），减少对 `nth-of-type` 的依赖。可考虑按字段标签文本匹配对应的 `td` 内容。

#### 缺陷 15：config.ini 中 archive_dir 路径含中文（低优先级）

**涉及文件**：config.ini

**现状**：`archive_dir = D:\中国临床试验注册中心`，路径包含中文字符，可能导致编码问题。

**修改建议**：将归档目录改为纯英文路径，如 `D:\projects\trials\data\ctr_archive`。

---

## 第三部分：优化提效建议

### 3.1 高优先级优化

#### 优化 1：合并 parser_details.py 与 parser_history.py 消除代码重复

**问题**：两个解析文件 80%+ 代码重复，维护成本高，修改一处容易遗漏另一处。

**方案**：

1. 创建 `utils/parser_base.py`，包含：
   - 公共辅助函数：`_get_try_datetime`、`_get_text_from_selector`、`_get_text_list_from_selector`
   - 参数化解析函数：`_parse_trial_fields(tree, selector_prefix)` — 根据 `selector_prefix` 切换详情页/历史版本页选择器

2. `parser_details.py` 和 `parser_history.py` 仅保留入口函数，调用公共逻辑：

```python
# parser_details.py
from utils.parser_base import _parse_trial_fields

def parse_from_html(html_content: str) -> dict:
    """从详情页 HTML 解析临床试验信息。"""
    tree = HTMLParser(html_content)
    return _parse_trial_fields(tree, selector_prefix="detail")
```

**预期收益**：减少约 600 行重复代码，后续字段调整只需改一处。

#### 优化 2：统一 thread_count 解析逻辑

**问题**：5 个 Worker 重复相同的 `thread_count` 解析代码。

**方案**：在 `common/config.py` 中新增工具函数：

```python
def load_thread_count(config: ConfigParser, section: str, fallback: int | None = None) -> int:
    """从 config.ini 的指定 section 加载 thread_count。

    Args:
        config: 配置解析器。
        section: 配置节名。
        fallback: 解析失败时的默认值；为 None 时使用 CPU 核数。

    Returns:
        至少为 1 的线程数。
    """
    raw = config.get(section, "thread_count", fallback="None")
    if raw is None or str(raw).strip().lower() == "none":
        return fallback if fallback is not None else max(1, cpu_count() or 1)
    return max(1, int(raw))
```

**预期收益**：消除 5 处重复代码，统一解析行为。

#### 优化 3：为所有 Worker 补充 run.py 中文注释

**问题**：规范要求 `if`/`for`/函数调用必须加单行中文注释，当前覆盖率极低。

**方案**：逐文件补充注释，按以下优先级执行：

1. 浏览器 Worker（1, 2, 9, 10, 12）— 涉及 Playwright 操作，注释价值最高
2. 解析 Worker（3, 4, 5, 6, 7, 11）— 涉及数据转换逻辑
3. 归档 Worker（8）— 逻辑相对简单

**注释示例**：

```python
for row in rows:  # 逐条处理当前分片内的记录
    reg_num = (str(row.get("registration_number") or "")).strip()
    if not reg_num:  # 登记号为空则跳过
        error += 1
        continue

    url = build_proj_url(trial_id)  # 拼接详情页 URL
    page = create_browser_page(context)
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=page_timeout_ms)  # 导航到详情页
        page.wait_for_load_state("networkidle", timeout=page_timeout_ms)  # 等待网络空闲
```

**预期收益**：提升代码可读性和可维护性，符合团队规范。

#### 优化 4：引入批量写入安全机制

**问题**：当前逐条写入无分批保护，大批量数据时单条失败可能影响整批。

**方案**：对写入量大的 Worker（3_parser, 4_institution, 5_investigator, 11_change_parser），在 `_process_range` 中引入分批提交：

```python
BATCH_SIZE = 500
batch_records = []

for i in range(start_index, end_clamped + 1):
    # ... 解析得到 data ...
    batch_records.append(data)

    if len(batch_records) >= BATCH_SIZE:  # 达到批次大小则提交
        try:
            repo.batch_upsert(batch_records)
            inserted += len(batch_records)
        except Exception:
            # 逐条回退
            for record in batch_records:
                try:
                    repo.insert_or_replace(record)
                    inserted += 1
                except Exception:
                    error += 1
        batch_records = []

# 处理剩余记录
if batch_records:
    # ... 同上 ...
```

**预期收益**：提升写入性能（批量 SQL 减少事务次数），增强容错能力。

### 3.2 中优先级优化

#### 优化 5：修复 ScraperWorker 重复翻页问题

**问题**：循环内每页导航两次（当前页 + 预跳转下一页），浪费网络请求和时间。

**方案**：移除循环末尾的预跳转，让循环自然翻页。同时将翻页逻辑简化：

```python
for page_num in range(1, total_pages + 1):
    page.goto(f"{BASE_URL}?page={page_num}", timeout=page_timeout)
    if sleep_after_load:
        page.wait_for_timeout(int(sleep_after_load * 1000))

    page_ins, page_skipped, page_err, page_exists = ScraperWorker._process_page(...)
    # ... 统计 ...

    if exists_cumulative_count >= 0 and page_exists >= exists_cumulative_count:
        self.logger.info("  本页已存在数 {} >= 阈值 {}, 停止抓取", page_exists, exists_cumulative_count)
        break
```

**预期收益**：减少约 50% 的页面导航请求，缩短列表抓取时间。

#### 优化 6：优化 ScraperWorker 逐条查询+写入为批量 upsert

**问题**：`_process_page` 对每行数据先 `exists_by_registration_number` 再 `insert`/`update`，每条至少 2 次数据库操作。

**方案**：使用 `INSERT OR REPLACE` 或 `upsert_by_registration_number` 批量写入，消除查询步骤：

```python
with get_session_local()() as session:
    repo = CTRTrialRepository(session)
    for row in rows_data:
        rn = (row.get("registration_number") or "").strip()
        if not rn:
            continue
        try:
            is_new = repo.upsert_by_registration_number(rn, **row_fields)
            if is_new:
                inserted += 1
            else:
                skipped += 1
        except Exception as exc:
            session.rollback()
            logger.warning("  登记号 {} 写入失败: {}", rn, exc)
            error_count += 1
```

**预期收益**：每条记录减少 1 次数据库查询，列表抓取速度提升约 30-50%。

#### 优化 7：分离浏览器 Worker 的查询与写入 session

**问题**：ChangeScraperWorker、ChangeDownloadWorker、StatusCheckWorker 的 `_process_range` 中，`session_scope` 包裹了整个 Playwright 操作，session 持有时间过长。

**方案**：将数据查询、浏览器操作、数据写入分为三个阶段，使用独立 session：

```python
@staticmethod
def _process_range(start_index, end_index, thread_id, cfg, logger, position=0):
    # 阶段1：查询待处理记录
    with session_scope(cfg) as session:
        rows = CTRTrialRepository(session).get_unupdated_dicts(limit=limit, offset=offset)

    # 阶段2：浏览器操作（不持有 session）
    results = []
    with sync_playwright() as playwright:
        browser = create_browser(playwright, cfg)
        try:
            context = create_browser_context(browser, cfg)
            try:
                for row in rows:
                    # ... 浏览器操作，收集写入数据 ...
                    results.append((row_id, parsed_data))
            finally:
                context.close()
        finally:
            browser.close()

    # 阶段3：批量写入
    with session_scope(cfg) as session:
        repo = CTRTrialChangeRepository(session)
        for row_id, data in results:
            # ... 写入数据库 ...
```

**预期收益**：减少 SQLite 锁竞争，提高多线程并发写入效率。

#### 优化 8：统一 Worker 方法排序为自底向上

**问题**：当前所有 Worker 方法按"自顶向下"排列，不符合规范。

**方案**：对每个 Worker 类，将方法按调用链倒序重排：

```
推荐顺序（自底向上）：
1. _parse_xxx / _is_proj_not_found 等底层辅助 @staticmethod
2. _process_range / _process_file_range 等线程处理 @staticmethod
3. _run_thread_fetch 中层调度
4. _execute_steps 高层编排
5. load_config 顶层配置
```

**预期收益**：阅读代码时先看到原子操作，再看到组合调用，符合直觉。

#### 优化 9：补充缺失的 docstring

**问题**：6_ethics、7_disease 的 `load_config` 缺少 docstring；部分 `_run_thread_fetch` 内的 `_submit` 闭包缺少注释。

**方案**：统一补充标准 docstring，格式参照已有规范。

### 3.3 低优先级优化

#### 优化 10：改进 parser CSS 选择器鲁棒性

**问题**：`parser_details.py` 使用大量 `nth-of-type` 选择器，对 DOM 变化极其敏感。

**方案**：分阶段优化：

1. **短期**：为每个字段的选择器添加注释说明其对应的字段标签文本，便于后续维护
2. **中期**：将 `nth-of-type` 选择器替换为基于字段标签文本的动态查找：

```python
def _find_value_by_label(tree, label_text: str) -> str:
    """根据字段标签文本查找对应的值单元格。"""
    cells = tree.css("td")
    for i, cell in enumerate(cells):
        if label_text in (cell.text(strip=True) or ""):
            if i + 1 < len(cells):
                return cells[i + 1].text(strip=True)
    return ""
```

**预期收益**：降低页面结构微调导致的解析失败风险。

#### 优化 11：DownloadWorker 改为线程内复用 page

**问题**：当前每条记录创建/销毁一个 page，开销较大。

**方案**：改为线程内复用单个 page，通过 `page.goto()` 切换 URL：

```python
page = create_browser_page(context)
try:
    for row in rows:
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=page_timeout_ms)
            page.wait_for_load_state("networkidle", timeout=page_timeout_ms)
            # ... 处理 ...
        except PlaywrightTimeoutError:
            # ... 错误处理 ...
finally:
    page.close()
```

**预期收益**：减少 page 创建/销毁开销，每条记录节省约 50-100ms。

#### 优化 12：config.ini 中 archive_dir 路径去中文

**问题**：`archive_dir = D:\中国临床试验注册中心` 路径含中文，可能引发编码问题。

**方案**：改为英文路径 `D:\projects\trials\data\ctr_archive`，同步修改代码中对该路径的引用。

#### 优化 13：_effective_thread_count 提升到 BaseWorker

**问题**：5 个 Worker 重复定义相同的 `_effective_thread_count` 方法。

**方案**：在 `BaseWorker` 中添加：

```python
def _effective_thread_count(self, thread_count: int | None) -> int:
    """解析实际使用的线程数。None 时使用 CPU 核数。"""
    if thread_count is None:
        return max(1, cpu_count() or 1)
    return max(1, int(thread_count))
```

**预期收益**：消除 5 处重复代码，统一行为。

#### 优化 14：ScraperWorker.exists_cumulative_count 判断逻辑优化

**问题**：当前 `cumulative_exists` 的累加逻辑有误——每次循环开始都重置为 `exists_cumulative_count`：

```python
for page_num in range(1, total_pages + 1):
    if exists_cumulative_count >= 0:
        cumulative_exists = exists_cumulative_count  # 每次重置！
    # ...
    cumulative_exists += page_exists
```

这意味着 `cumulative_exists` 永远等于 `exists_cumulative_count + page_exists`，而非累计值。

**方案**：移除循环内的重置逻辑，让 `cumulative_exists` 真正累计：

```python
cumulative_exists = 0
for page_num in range(1, total_pages + 1):
    # ... 处理当前页 ...
    cumulative_exists += page_exists
    if exists_cumulative_count > 0 and cumulative_exists >= exists_cumulative_count:
        self.logger.info("  累计已存在数 {} >= 阈值 {}, 停止抓取", cumulative_exists, exists_cumulative_count)
        break
```

**预期收益**：修复潜在的逻辑错误，使中断条件按预期工作。

---

## 优化实施优先级汇总

| 优先级 | 编号 | 优化项 | 影响范围 | 预估工作量 |
|--------|------|--------|---------|-----------|
| 高 | 1 | 合并 parser 重复代码 | utils/ | 2-3h |
| 高 | 2 | 统一 thread_count 解析 | common/ + 5 Worker | 1h |
| 高 | 3 | 补充 run.py 中文注释 | 12 Worker | 3-4h |
| 高 | 4 | 引入批量写入安全机制 | 9 Worker | 3-4h |
| 中 | 5 | 修复 ScraperWorker 重复翻页 | 1_scraper | 0.5h |
| 中 | 6 | 优化 ScraperWorker 批量 upsert | 1_scraper | 1h |
| 中 | 7 | 分离浏览器 Worker 查询/写入 session | 3 Worker | 2-3h |
| 中 | 8 | 统一 Worker 方法排序 | 12 Worker | 2h |
| 中 | 9 | 补充缺失 docstring | 2 Worker | 0.5h |
| 低 | 10 | 改进 CSS 选择器鲁棒性 | utils/ | 4-6h |
| 低 | 11 | DownloadWorker 复用 page | 2_download | 1h |
| 低 | 12 | archive_dir 路径去中文 | config.ini | 0.5h |
| 低 | 13 | _effective_thread_count 提升到 BaseWorker | common/ + 5 Worker | 1h |
| 低 | 14 | 修复 cumulative_exists 累计逻辑 | 1_scraper | 0.5h |
