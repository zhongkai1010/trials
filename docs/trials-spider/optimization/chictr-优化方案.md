# ChiCTR 项目优化方案

> 本方案基于 `trials-spider/apps/chictr` 实际目录与代码现状（截至 2026-06-25）重新核对完善，旧版方案中与代码不符或描述失真的条目已修订。

## 第一部分：项目全面分析

### 1.1 项目概述

ChiCTR（中国临床试验注册中心）数据采集项目，位于 `trials-spider/apps/chictr`，负责从 [chictr.org.cn](https://www.chictr.org.cn) 采集临床试验注册数据，包括列表抓取、详情下载、HTML 解析、子表拆分、历史版本采集及试验状态检查等完整流程。

### 1.2 架构设计

项目采用 **BaseWorker 流水线架构**，由 [main.py](file:///d:/projects/trials/trials-spider/apps/chictr/main.py) 编排 12 个顺序执行的 Worker，每个 Worker 继承 `BaseWorker`，实现 `load_config()` → `_execute_steps()` 的标准生命周期。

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

[main.py](file:///d:/projects/trials/trials-spider/apps/chictr/main.py) 中 `_WORKER_CLASSES` 顺序与旧方案一致：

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

[config.ini](file:///d:/projects/trials/trials-spider/apps/chictr/config.ini) 实际节点：

| 节点 | 用途 | 关键配置项 |
|------|------|-----------|
| `[main]` | 应用名称与前缀 | name, prefix |
| `[log]` | 日志配置 | level, log_dir, log_filename, console, file, encoding, append_mode, colorize |
| `[database]` | SQLite 配置 | database_path, create_if_not_exists, use_wal_mode, busy_timeout_ms |
| `[browser]` | Playwright 配置 | headless, slow_mo, page_timeout, viewport_width/height, locale, timezone, permissions, os_platform, browser_version, user_agent, geolocation |
| `[chictr]` | 公共路径 | download_dir, history_download_dir, archive_dir |
| `[scraper]` | 列表抓取 | name, enabled, log_filename, exists_cumulative_count |
| `[download]` | 详情页下载 | name, enabled, log_filename, thread_count |
| `[parser]` | 详情页解析 | name, enabled, log_filename, thread_count |
| `[institution]` | 机构信息解析 | name, enabled, log_filename, thread_count |
| `[investigator]` | 研究者信息解析 | name, enabled, log_filename, thread_count, address_json_path |
| `[ethics]` | 伦理委员会解析 | name, enabled, log_filename, thread_count |
| `[disease]` | 目标疾病解析 | name, enabled, log_filename, thread_count |
| `[archive]` | 文件归档 | name, enabled, log_filename, thread_count |
| `[change_scraper]` | 历史版本列表 | name, enabled, log_filename, thread_count, max_count |
| `[change_download]` | 历史版本详情下载 | name, enabled, log_filename, thread_count |
| `[change_parser]` | 历史版本详情解析 | name, enabled, log_filename, thread_count |
| `[status_check]` | 试验状态检查 | name, enabled, log_filename, thread_count |

实际默认线程数：`download=20`、`parser=20`、`institution=20`、`investigator=20`、`ethics=20`、`disease=20`、`archive=20`、`change_scraper=10`、`change_download=10`、`change_parser=20`、`status_check=10`。

### 1.5 constants.py

[constants.py](file:///d:/projects/trials/trials-spider/apps/chictr/constants.py) 定义项目级常量：

- `PROJ_BASE_URL` / `PARAM_PROJ`：详情页 URL 模板与参数名
- `FILE_EXT_HTML`：文件扩展名 `.html`
- `SCRIPT_TAG_PATTERN`：script 标签清理正则
- `WAIT_UNTIL_DOMCONTENTLOADED` / `LOAD_STATE_NETWORKIDLE`：页面加载状态常量
- `PROJ_NOT_FOUND_MARKERS`：详情页"试验不存在"标记文本（实际仅声明，未被 `12_status_check` 使用，见缺陷 16）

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
| 8 | ArchiveWorker | 归档 HTML 文件 | 下载目录 HTML | archive_dir/登记号/ + 重置 is_parsed | 是(20) | 否 |
| 9 | ChangeScraperWorker | 解析历史版本列表 | ctr_trial.history_url | ctr_trial_change | 是(10) | 是（每线程独立 browser） |
| 10 | ChangeDownloadWorker | 下载历史版本详情 | ctr_trial_change 未下载记录 | HTML 文件 + is_download 标记 | 是(10) | 是（每线程独立 browser） |
| 11 | ChangeParserWorker | 解析历史版本详情 | HTML 文件 | ctr_trial_change_detail + 归档迁移 | 是(20) | 否 |
| 12 | StatusCheckWorker | 检查试验是否存在 | ctr_trial delete_status=0 | 更新 delete_status | 是(10) | 是（每线程独立 browser） |

补充说明：

- `8_archive` 在归档完成后会执行 `_reset_all_is_parsed`，将 `ctr_trial_detail.is_parsed` 全部置 0，供下一轮 `4_institution`/`5_investigator`/`6_ethics`/`7_disease` 重新消费。
- `9_change_scraper` 在主流程末尾会执行 `reset_all_is_update_to_zero`（仅当 `is_update=1 且 delete_status!=2` 的记录数为 0 时），用于全量重置。
- `11_change_parser` 在解析完成后会执行 `_migrate_to_archive`，将历史版本 HTML 迁移到 `archive_dir/登记号/`。

### 1.7 utils/ 工具模块

| 模块 | 功能 | 关键函数 |
|------|------|---------|
| [browser.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/browser.py) | 浏览器操作封装 | `fetch_chictr_total_pages`（获取总页数）、`get_table_rows_from_page`（解析列表表格）、`open_batch_tabs`（批量开 tab，**当前未被任何 Worker 调用**）、`save_page_and_mark`（保存 HTML）、`build_proj_url`（拼接 URL）、`filter_script_tags`（清理 script 标签） |
| [file.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/file.py) | 文件操作工具 | `extract_registration_number`（从文件名提取登记号）、`extract_history_version_date`（提取版本日期）、`save_trial_detail_html`（保存详情 HTML）、`save_change_detail_html`（保存历史版本 HTML） |
| [parser_details.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/parser_details.py) | 详情页 HTML 解析 | `parse_from_html`（解析全部字段，返回 dict） |
| [parser_history.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/parser_history.py) | 历史版本 HTML 解析 | `parse_history_detail_html`（解析历史版本全部字段） |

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
| 批量写入分批+逐条回退 | ❌ | N/A | ❌ | ❌ | ❌ | ❌ | ❌ | N/A | ❌ | N/A | ❌ | N/A |
| if/for/函数调用中文注释 | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ❌ | ❌ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ |
| 私有函数 _ 前缀 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 公共函数无 _ 前缀 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 函数排序自底向上 | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| docstring 完整 | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |

> 说明：相比旧方案，本表根据实际代码逐项核对：
> - 旧方案将"中文注释"全部标 ❌，实际 `1_scraper`/`2_download`/`3_parser`/`4_institution`/`5_investigator`/`8_archive`/`9_change_scraper`/`10_change_download`/`11_change_parser`/`12_status_check` 已通过 `# region` 区块与少量行内注释覆盖了主要分支，但 `6_ethics`/`7_disease` 几乎无中文注释，故标 ❌，其余标 ⚠️。
> - 旧方案将"批量写入分批+逐条回退"标到 9 个 Worker，实际 `2_download` 已使用 `batch_update_is_download_by_trial_id` 批量更新 is_download，且 `8_archive` 不写库，故二者标 N/A；其余 7 个解析/写入 Worker 仍为逐条写入，标 ❌。
> - 旧方案将"函数排序自底向上"全部标 ⚠️，实际所有 Worker 均采用 `load_config → _execute_steps → _run_thread_fetch → _process_range` 的自顶向下顺序，与规范明确冲突，故全部标 ❌。
> - 旧方案将"docstring 完整"全部标 ⚠️，实际仅 `6_ethics`/`7_disease` 的 `load_config` 与 `_execute_steps`/`_run_thread_fetch`/`_submit` 缺失 docstring，其余 Worker 均已补齐，故调整为对应单元格 ❌。

### 2.2 关键缺陷与问题

#### 缺陷 1：批量写入缺少分批提交 + 逐条回退机制（高优先级）

**涉及 Worker**：`3_parser`、`4_institution`、`5_investigator`、`6_ethics`、`7_disease`、`9_change_scraper`、`11_change_parser`（共 7 个）

**现状**：各 Worker 的 `_process_range` 方法中逐条写入数据库，未实现分批提交 + 逐条回退。`3_parser`/`11_change_parser` 在循环外层使用单一 session，一条失败可能污染整批 session；`4_institution`/`5_investigator`/`6_ethics`/`7_disease` 已使用独立 `write_session`，但仍逐条 `insert`。

**问题示例**（[3_parser/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/3_parser/run.py#L196-L228)）：

```python
init_db(cfg)
with get_session_local()() as session:
    details_repo = CTRTrialDetailRepository(session)
    for i in range(start_index, end_clamped + 1):
        # ... 逐条 insert_or_replace，无分批提交
        ok = details_repo.insert_or_replace(data)
```

**规范要求**：批量写入应分批提交（upsert 500-1000，insert 200-500），单批失败时逐条重试，确保仅脏数据丢失。

**修改建议**：`database/repositories/base.py` 已提供 `batch_upsert(data_list, unique_keys)`，但 `CTRTrialDetailRepository`/`CTRTrialChangeDetailRepository` 当前仅暴露 `insert_or_replace`（按 `registration_number` 单条 upsert）。建议：

1. 在 `CTRTrialDetailRepository` 与 `CTRTrialChangeDetailRepository` 中新增 `batch_insert_or_replace(records: list[dict]) -> tuple[int, int]`，内部调用 `BaseRepository.batch_upsert(records, ["registration_number"])`。
2. Worker 的 `_process_range` 改为先收集 `batch_records`，达到阈值（如 500）后调用 `batch_insert_or_replace`，失败时回退到逐条 `insert_or_replace`。

#### 缺陷 2：6_ethics / 7_disease 的 run.py 缺少中文注释（高优先级）

**涉及文件**：[6_ethics/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/6_ethics/run.py)、[7_disease/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/7_disease/run.py)

**现状**：这两个 Worker 的 `_process_range` 中几乎没有任何中文注释，`if`/`for`/函数调用均无说明业务意图的注释。其余 10 个 Worker 已通过 `# region` 区块和少量行内注释覆盖主要分支，但仍存在零散未注释的关键判断。

**规范要求**：`run.py` 文件中的 `if` 判断、`for` 循环、函数调用必须加单行中文注释，说明业务意图而非翻译代码。

**问题示例**（[6_ethics/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/6_ethics/run.py#L143-L196)）：

```python
# 当前：无注释
for row in rows:
    (...) = (c.strip() for c in row[:14])
    if not registration_number:
        error += 1
        pbar.update(1)
        continue

    try:
        if ethic_committee_name or ethic_committee_name_en:
            if ethic_repo.insert(...):
                inserted += 1
            else:
                skipped += 1
```

**修改建议**：优先补齐 `6_ethics`/`7_disease` 的注释，再统一巡检其余 10 个 Worker 的零散未注释分支（如 `4_institution` 的 `is_lead = 1 if idx == 0 else 0`、`9_change_scraper` 的 `if NO_DATA_TEXT in html` 等）。

#### 缺陷 3：函数排序未严格遵循自底向上规则（中优先级）

**涉及文件**：所有 12 个 Worker 的 `run.py`

**现状**：所有 Worker 类中方法排列顺序均为 `load_config` → `_execute_steps` → `_run_thread_fetch` → `_process_range`（及辅助方法），这是"自顶向下"的调用链顺序。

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

#### 缺陷 4：6_ethics / 7_disease 的 load_config 与 _execute_steps 缺少 docstring（中优先级）

**涉及文件**：[6_ethics/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/6_ethics/run.py#L35)、[7_disease/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/7_disease/run.py#L35)

**现状**：`EthicsWorker.load_config()`、`DiseaseWorker.load_config()`、`EthicsWorker._execute_steps()`、`DiseaseWorker._execute_steps()`、以及二者的 `_run_thread_fetch`/`_submit` 均缺少 docstring，不符合"每个公共方法必须加完整 docstring"的规范。

```python
# 6_ethics/run.py - 缺少 docstring
def load_config(self) -> Any:
    db_cfg = load_database_config(self.config, self.logger)
    ...

def _execute_steps(self) -> dict[str, Any]:
    with self.step(1, "加载配置和初始化"):
        ...
```

**对比** [1_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/1_scraper/run.py#L42-L71) 已有完整 docstring。

**修改建议**：为 `6_ethics`/`7_disease` 的 `load_config`、`_execute_steps`、`_run_thread_fetch`、`_submit` 补充标准 docstring，格式参照 `1_scraper`。

#### 缺陷 5：_effective_thread_count 方法重复定义（中优先级）

**涉及 Worker**：`8_archive`、`9_change_scraper`、`10_change_download`、`11_change_parser`、`12_status_check`（共 5 个）

**现状**：5 个 Worker 各自定义了完全相同的 `_effective_thread_count` 方法（已核对，逻辑一致）：

```python
def _effective_thread_count(self, cfg) -> int:
    if cfg.thread_count is None:
        return max(1, cpu_count() or 1)
    return max(1, cfg.thread_count)
```

`BaseWorker` 当前未提供此方法（已核对 [common/base_worker.py](file:///d:/projects/trials/trials-spider/common/base_worker.py)）。

**修改建议**：将此方法提升到 `BaseWorker`，签名改为 `_effective_thread_count(self, thread_count: int | None) -> int`，避免跨 Worker 重复。

#### 缺陷 6：thread_count 解析逻辑不一致（中优先级）

**涉及文件**：所有 Worker 的 `load_config()`

**现状**：Worker 间 `thread_count` 解析方式不统一：

| Worker | 解析方式 | thread_count 类型 |
|--------|---------|------------------|
| 1_scraper | 无 thread_count | N/A |
| 2_download | `config.getint` 直接取值 | `int` |
| 3_parser ~ 7_disease | 手动解析 `None` 字符串 | `int` |
| 8_archive ~ 12_status_check | 手动解析 `None` 字符串 | `int \| None` |

手动解析 `None` 字符串的代码在 9 个 Worker 中重复出现（已核对，逻辑一致）：

```python
raw_tc = self.config.get(self.section, "thread_count", fallback="None")
if raw_tc is None or raw_tc.strip().lower() == "none":
    thread_count = cpu_count() or 1
else:
    thread_count = max(1, int(raw_tc))
```

**修改建议**：在 `common/config.py` 中新增 `load_thread_count(config, section, *, allow_none=False)` 工具函数，统一解析逻辑。`allow_none=True` 时返回 `int | None`（供 `8_archive`~`12_status_check` 使用），`allow_none=False` 时返回 `int`（供 `3_parser`~`7_disease` 使用）。

#### 缺陷 7：parser_details.py 与 parser_history.py 大量代码重复（高优先级）

**涉及文件**：[utils/parser_details.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/parser_details.py)、[utils/parser_history.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/parser_history.py)

**现状**：两个文件 80% 以上代码完全重复，包括：

- `_get_try_datetime` — 完全相同
- `_get_text_from_selector` — 完全相同
- `_get_text_list_from_selector` — 完全相同（且两个文件均未实际调用此函数，属于死代码）
- `parse_from_html` 与 `parse_history_detail_html` — 字段名和解析逻辑相同，仅 CSS 选择器前缀不同

**差异点**（已逐行核对）：

1. **选择器前缀**：`parser_details.py` 使用 `html > body > div:nth-of-type(1) > div > div:nth-of-type(3) > div:nth-of-type(N) > ...` 完整路径；`parser_history.py` 使用 `div.retrieve-box > div:nth-of-type(N) > ...` 相对路径。
2. **行号偏移**：相同字段在两个文件中的 `tr:nth-of-type(N)` 编号不同（详情页从 `tr:nth-of-type(1)` 开始，历史版本页多了一个标题行，从 `tr:nth-of-type(2)` 开始）。
3. **`safety_committee` 解析**：`parser_details.py` 使用 `split("/")` 取前两段；`parser_history.py` 使用 `split("/", 1)` 并在无 `/` 时回退到原文。
4. **`final_results` 选择器**：两个文件的选择器路径不同。
5. **`sample_collection` 选择器**：`parser_details.py` 用 `div:nth-of-type(9)`，`parser_history.py` 用 `div:nth-of-type(10)`。
6. **返回值类型**：`parser_details.py` 返回 `dict[str, Any]`（日期字段为 `Optional[str]`）；`parser_history.py` 返回 `dict[str, str]`（日期字段为 `str`，空时 `""`）。

**修改建议**：抽取公共基础函数到 `utils/parser_base.py`，两个解析函数通过参数化选择器前缀与行号偏移复用逻辑：

```python
# utils/parser_base.py
def _get_try_datetime(value: str) -> str | None: ...
def _get_text_from_selector(tree, selector) -> str: ...
# 移除未使用的 _get_text_list_from_selector

def _parse_trial_fields(tree, *, selector_prefix: str, row_offset: int) -> dict:
    """解析公共字段，selector_prefix 区分详情页/历史版本页，row_offset 修正行号偏移。"""
    ...
```

#### 缺陷 8：ScraperWorker 存在重复翻页逻辑（中优先级）

**涉及文件**：[1_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/1_scraper/run.py#L155-L194)

**现状**：`_run_sequential_pages` 中，循环体内先 `page.goto(BASE_URL + "?page=" + str(page_num))`，循环末尾又 `page.goto(BASE_URL + "?page=" + str(next_page))`，导致每页实际导航两次（第一次处理当前页，第二次预跳转下一页），且最后一页会多一次无效导航。

```python
for page_num in range(1, total_pages + 1):
    if exists_cumulative_count >= 0:
        cumulative_exists = exists_cumulative_count  # 见缺陷 14
    page.goto(BASE_URL + "?page=" + str(page_num), timeout=page_timeout)
    # ... 处理当前页 ...
    if page_num < total_pages:
        next_page = page_num + 1
        page.goto(BASE_URL + "?page=" + str(next_page), timeout=page_timeout)  # 预跳转下一页
```

**修改建议**：移除循环末尾的预跳转逻辑，让循环自然翻页：

```python
for page_num in range(1, total_pages + 1):
    page.goto(f"{BASE_URL}?page={page_num}", timeout=page_timeout)
    if sleep_after_load:
        page.wait_for_timeout(int(sleep_after_load * 1000))
    # ... 处理当前页 ...
```

#### 缺陷 9：ScraperWorker._process_page 中逐条 insert/update 无批量优化（中优先级）

**涉及文件**：[1_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/1_scraper/run.py#L234-L272)

**现状**：`_process_page` 对每行数据逐条调用 `repo.exists_by_registration_number` + `repo.update_by_registration_number` / `repo.insert`，每条记录至少 2 次数据库操作（1 次查询 + 1 次写入），且每次写入都 `_finalize(commit=True)` 单独提交。

**修改建议**：改为批量 upsert 模式。`CTRTrialRepository` 当前未提供 `upsert_by_registration_number`，需新增：

```python
# database/repositories/ctr_trial.py
def upsert_by_registration_number(self, registration_number: str, **fields) -> bool:
    """按登记号 upsert，返回 True=新增，False=更新。"""
    ...
```

Worker 侧改为：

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

#### 缺陷 10：DownloadWorker 每条记录创建新 page 但未充分利用（低优先级）

**涉及文件**：[2_download/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/2_download/run.py#L221-L272)

**现状**：`_process_range` 中，对每条记录创建新 `page`（`page = create_browser_page(context)`），处理后 `page.close()`。

**当前做法**：

```python
for row in rows:
    page = create_browser_page(context)  # 每条记录新建 page
    try:
        page.goto(url, ...)
        save_page_and_mark(page, row, download_dir, logger)
    finally:
        page.close()  # 每条记录关闭 page
```

**规范建议**：改为线程内复用单个 page，通过 `page.goto()` 切换 URL。但需注意：`save_page_and_mark` 内部会调用 `page.close()`（见 [utils/browser.py#L245-L249](file:///d:/projects/trials/trials-spider/apps/chictr/utils/browser.py#L245-L249)），若复用 page 需同步修改 `save_page_and_mark` 不再关闭 page。

**修改建议**：将 `save_page_and_mark` 拆分为 `read_page_content` 与 `close_page` 两步，Worker 侧复用 page：

```python
page = create_browser_page(context)
try:
    for row in rows:
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=page_timeout_ms)
            page.wait_for_load_state("networkidle", timeout=page_timeout_ms)
            content = page.content()
            if filter_script:
                content = filter_script_tags(content)
            save_trial_detail_html(content, download_dir, reg_num, reg_time)
        except PlaywrightTimeoutError:
            ...
finally:
    page.close()
```

#### 缺陷 11：ChangeScraperWorker._process_range 中 session 生命周期过长（中优先级）

**涉及文件**：[9_change_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/9_change_scraper/run.py#L308-L437)

**现状**：`_process_range` 在最外层使用 `with session_scope(cfg) as session:` 包裹整个处理逻辑（包括 Playwright 浏览器操作与逐条 `set_is_update` 写入），导致数据库 session 在浏览器访问期间一直持有，增加锁竞争风险。

```python
with session_scope(cfg) as session:
    trials_repo = CTRTrialRepository(session)
    changes_repo = CTRTrialChangeRepository(session)
    rows = trials_repo.get_unupdated_dicts(...)  # 查询
    # ... 浏览器操作（耗时较长）...
    trials_repo.set_is_update(row_id, 1)  # 逐条写入
```

**修改建议**：将查询和写入分离到不同 session，浏览器操作期间不持有 session：

```python
# 1. 查询阶段：独立 session
with session_scope(cfg) as session:
    rows = CTRTrialRepository(session).get_unupdated_dicts(limit=limit, offset=offset)

# 2. 浏览器操作阶段：无 session，结果收集到内存
results: list[tuple[int | None, list[tuple[str, str, str]]]] = []
with sync_playwright() as playwright:
    ...
    for row in rows:
        # ... 浏览器操作，收集 (row_id, entries) ...
        results.append((row_id, entries))

# 3. 写入阶段：独立 session
with session_scope(cfg) as session:
    trials_repo = CTRTrialRepository(session)
    changes_repo = CTRTrialChangeRepository(session)
    for row_id, entries in results:
        for regno, version_time, file_url in entries:
            changes_repo.insert(regno, version_time, file_url, is_download=0)
        if row_id is not None:
            trials_repo.set_is_update(row_id, 1)
```

#### 缺陷 12：ChangeDownloadWorker._process_range 同样存在 session 生命周期过长（中优先级）

**涉及文件**：[10_change_download/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/10_change_download/run.py#L228-L313)

**现状**：与缺陷 11 相同，`session_scope` 包裹了 Playwright 浏览器操作与逐条 `set_is_download_by_id` 写入。

**修改建议**：同缺陷 11，将查询和写入分离。

#### 缺陷 13：StatusCheckWorker._process_range session 生命周期过长（中优先级）

**涉及文件**：[12_status_check/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/12_status_check/run.py#L219-L310)

**现状**：同缺陷 11，`session_scope` 包裹了 Playwright 浏览器操作与逐条 `set_delete_status` 写入。

**修改建议**：同缺陷 11。

#### 缺陷 14：ScraperWorker.cumulative_exists 累计逻辑错误（高优先级，旧方案未识别严重性）

**涉及文件**：[1_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/1_scraper/run.py#L140-L182)

**现状**：`cumulative_exists` 的累加逻辑有误——每次循环开始都重置为 `exists_cumulative_count`：

```python
cumulative_exists = 0
exists_cumulative_count = cfg.exists_cumulative_count
for page_num in range(1, total_pages + 1):
    if exists_cumulative_count >= 0:
        cumulative_exists = exists_cumulative_count  # 每次重置！
    # ...
    cumulative_exists += page_exists
    if exists_cumulative_count >= 0 and page_exists >= exists_cumulative_count:
        # 实际判断的是 page_exists，而非 cumulative_exists
        break
```

这意味着 `cumulative_exists` 永远等于 `exists_cumulative_count + page_exists`，而非累计值；且中断条件实际用的是 `page_exists >= exists_cumulative_count`（单页已存在数），与配置注释"累计数量等于这个值，就停止抓取"语义不符。

**修改建议**：明确语义后二选一：

- **方案 A（按单页中断，与当前实际行为一致）**：移除 `cumulative_exists` 变量，配置注释改为"单页已存在数达到阈值则停止"。
- **方案 B（按累计中断，与配置注释一致）**：移除循环内的重置逻辑，让 `cumulative_exists` 真正累计，中断条件改为 `cumulative_exists >= exists_cumulative_count`。

建议采用方案 B，与配置注释保持一致。

#### 缺陷 15：parser_details.py 中 CSS 选择器过于脆弱（低优先级）

**涉及文件**：[utils/parser_details.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/parser_details.py)

**现状**：`parse_from_html` 使用大量 `nth-of-type` 定位选择器，如：

```python
"html > body > div:nth-of-type(1) > div > div:nth-of-type(3) > div:nth-of-type(3) > table > tbody > tr:nth-of-type(1) > td:nth-of-type(2)"
```

这种选择器对页面结构变化极其敏感，任何 DOM 层级调整都会导致解析失败。

**修改建议**：优先使用语义化选择器（如 `td.splaceTen`、`a.getview` 等已有 class 选择器），减少对 `nth-of-type` 的依赖。可考虑按字段标签文本匹配对应的 `td` 内容。

#### 缺陷 16：constants.py 中 PROJ_NOT_FOUND_MARKERS 未被使用（低优先级，旧方案未识别）

**涉及文件**：[constants.py](file:///d:/projects/trials/trials-spider/apps/chictr/constants.py#L25)、[12_status_check/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/12_status_check/run.py#L31)

**现状**：`constants.py` 定义了 `PROJ_NOT_FOUND_MARKERS = ("没有找到", "未找到", "不存在", "无此项目")`，但 `12_status_check/run.py` 自定义了 `NOT_FOUND_MARKER = "没有查询到任何符合条件的公开项目。"` 并直接使用，未引用 `PROJ_NOT_FOUND_MARKERS`。

**修改建议**：统一使用 `constants.PROJ_NOT_FOUND_MARKERS`，或将 `NOT_FOUND_MARKER` 迁移到 `constants.py` 并在 `12_status_check` 中导入。

#### 缺陷 17：utils/browser.py 中 open_batch_tabs 为死代码（低优先级，旧方案未识别）

**涉及文件**：[utils/browser.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/browser.py#L174-L215)

**现状**：`open_batch_tabs` 函数当前未被任何 Worker 调用（已通过 grep 确认仅 `browser.py` 自身定义）。该函数使用 `ThreadPoolExecutor` 并发等待多个 page 的 `networkidle`，但 `2_download` 已改为逐条下载模式。

**修改建议**：确认无后续使用计划后删除 `open_batch_tabs`，避免维护负担；若计划恢复批量 tab 模式，则补充对应 Worker 调用。

#### 缺陷 18：config.ini 中 archive_dir 路径含中文（低优先级）

**涉及文件**：[config.ini](file:///d:/projects/trials/trials-spider/apps/chictr/config.ini#L196)

**现状**：`archive_dir = D:\中国临床试验注册中心`，路径包含中文字符，可能导致编码问题。

**修改建议**：将归档目录改为纯英文路径，如 `D:\projects\trials\data\ctr_archive`。

#### 缺陷 19：9_change_scraper 中 NO_DATA_TEXT 等常量未集中到 constants.py（低优先级，旧方案未识别）

**涉及文件**：[9_change_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/9_change_scraper/run.py#L34-L35)、[12_status_check/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/12_status_check/run.py#L28-L31)

**现状**：`9_change_scraper` 在 `run.py` 顶部定义了 `NO_DATA_TEXT`、`VERSION_DATE_PATTERN`；`12_status_check` 定义了 `DELETE_STATUS_EXISTS`、`DELETE_STATUS_NOT_FOUND`、`SEARCH_PROJ_BASE_URL`、`NOT_FOUND_MARKER`。这些常量散落在各 Worker 中，未集中到 `constants.py`。

**修改建议**：将业务常量统一迁移到 `constants.py`，Worker 中通过导入使用。

#### 缺陷 20：1_scraper 与 utils/browser.py 中 BASE_URL 重复定义（低优先级，旧方案未识别）

**涉及文件**：[1_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/1_scraper/run.py#L21)、[utils/browser.py](file:///d:/projects/trials/trials-spider/apps/chictr/utils/browser.py#L26)、[12_status_check/run.py](file:///d:/projects/trials/trials-spider/apps/chictr/workers/12_status_check/run.py#L30)

**现状**：`https://www.chictr.org.cn/searchproj.html` 在 3 个文件中分别定义为 `BASE_URL`、`LIST_BASE_URL`、`SEARCH_PROJ_BASE_URL`，命名不统一且重复。

**修改建议**：在 `constants.py` 中统一定义 `SEARCH_PROJ_BASE_URL`，各文件导入使用。

---

## 第三部分：优化提效建议

### 3.1 高优先级优化

#### 优化 1：合并 parser_details.py 与 parser_history.py 消除代码重复

**问题**：两个解析文件 80%+ 代码重复，维护成本高，修改一处容易遗漏另一处。

**方案**：

1. 创建 `utils/parser_base.py`，包含：
   - 公共辅助函数：`_get_try_datetime`、`_get_text_from_selector`
   - 移除未使用的 `_get_text_list_from_selector`
   - 参数化解析函数：`_parse_trial_fields(tree, *, selector_prefix, row_offset)` — 根据 `selector_prefix` 切换详情页/历史版本页选择器，`row_offset` 修正行号偏移
   - 统一 `safety_committee` 解析逻辑（使用 `split("/", 1)` 并回退）
   - 统一返回值类型为 `dict[str, str]`（日期字段空时返回 `""`）

2. `parser_details.py` 和 `parser_history.py` 仅保留入口函数，调用公共逻辑：

```python
# parser_details.py
from apps.chictr.utils.parser_base import _parse_trial_fields

def parse_from_html(html_content: str) -> dict[str, str]:
    """从详情页 HTML 解析临床试验信息。"""
    tree = HTMLParser(html_content)
    return _parse_trial_fields(tree, selector_prefix="detail", row_offset=0)
```

**预期收益**：减少约 600 行重复代码，后续字段调整只需改一处。

#### 优化 2：统一 thread_count 解析逻辑

**问题**：9 个 Worker 重复相同的 `thread_count` 解析代码，且 `2_download` 与其余 Worker 解析方式不一致。

**方案**：在 `common/config.py` 中新增工具函数：

```python
def load_thread_count(
    config: ConfigParser,
    section: str,
    *,
    allow_none: bool = False,
) -> int | None:
    """从 config.ini 的指定 section 加载 thread_count。

    Args:
        config: 配置解析器。
        section: 配置节名。
        allow_none: 为 True 时返回 int | None（None 表示自动）；为 False 时返回 int。

    Returns:
        线程数；allow_none=True 且配置为 None 时返回 None，否则返回至少为 1 的 int。
    """
    raw = config.get(section, "thread_count", fallback="None")
    if raw is None or str(raw).strip().lower() == "none":
        return None if allow_none else max(1, cpu_count() or 1)
    return max(1, int(raw))
```

**预期收益**：消除 9 处重复代码，统一解析行为，`2_download` 也可复用（`allow_none=False`）。

#### 优化 3：为 6_ethics / 7_disease 补充 run.py 中文注释

**问题**：规范要求 `if`/`for`/函数调用必须加单行中文注释，`6_ethics`/`7_disease` 当前几乎无注释。

**方案**：优先补齐这两个 Worker 的注释，重点覆盖：

- 空值/边界判断（`if not registration_number`）
- 循环体（`for row in rows`）
- 关键函数调用（`repo.insert`、`init_db`）
- 异常处理分支
- 字段拆包（`(c.strip() for c in row[:14])`）

**注释示例**：

```python
for row in rows:  # 逐条处理本区间内的详情行
    (...) = (c.strip() for c in row[:14])  # 拆包并去除首尾空白
    if not registration_number:  # 登记号为空记为错误
        error += 1
        pbar.update(1)
        continue

    try:
        if ethic_committee_name or ethic_committee_name_en:  # 有伦理委员会名称才写入子表
            if ethic_repo.insert(...):  # insert 返回 True 表示新增
                inserted += 1
            else:  # 已存在则跳过
                skipped += 1
```

完成后统一巡检其余 10 个 Worker 的零散未注释分支。

**预期收益**：提升代码可读性和可维护性，符合团队规范。

#### 优化 4：引入批量写入安全机制

**问题**：当前 7 个解析/写入 Worker 逐条写入无分批保护，大批量数据时单条失败可能影响整批。

**方案**：

1. 在 `CTRTrialDetailRepository`、`CTRTrialChangeDetailRepository` 中新增 `batch_insert_or_replace(records: list[dict]) -> tuple[int, int]`，内部调用 `BaseRepository.batch_upsert(records, ["registration_number"])`。
2. 对写入量大的 Worker（`3_parser`、`4_institution`、`5_investigator`、`6_ethics`、`7_disease`、`11_change_parser`），在 `_process_range` 中引入分批提交：

```python
BATCH_SIZE = 500
batch_records: list[dict] = []

for i in range(start_index, end_clamped + 1):
    # ... 解析得到 data ...
    batch_records.append(data)

    if len(batch_records) >= BATCH_SIZE:  # 达到批次大小则提交
        try:
            written, skipped = repo.batch_insert_or_replace(batch_records)
            inserted += written
            skipped_count += skipped
        except Exception:
            # 逐条回退
            for record in batch_records:
                try:
                    if repo.insert_or_replace(record):
                        inserted += 1
                    else:
                        skipped_count += 1
                except Exception:
                    error += 1
        batch_records = []

# 处理剩余记录
if batch_records:
    # ... 同上 ...
```

**预期收益**：提升写入性能（批量 SQL 减少事务次数），增强容错能力。

#### 优化 5：修复 ScraperWorker.cumulative_exists 累计逻辑错误

**问题**：`cumulative_exists` 每次循环重置，中断条件实际用的是 `page_exists`，与配置注释"累计数量"语义不符。

**方案**：采用方案 B（按累计中断），与配置注释保持一致：

```python
cumulative_exists = 0
for page_num in range(1, total_pages + 1):
    page.goto(f"{BASE_URL}?page={page_num}", timeout=page_timeout)
    if sleep_after_load:
        page.wait_for_timeout(int(sleep_after_load * 1000))

    page_ins, page_skipped, page_err, page_exists = ScraperWorker._process_page(...)
    inserted += page_ins
    skipped += page_skipped
    error_count += page_err
    cumulative_exists += page_exists
    pbar.update(1)

    if exists_cumulative_count > 0 and cumulative_exists >= exists_cumulative_count:
        self.logger.info(
            "  累计已存在数 {} >= 阈值 {}, 停止抓取",
            cumulative_exists,
            exists_cumulative_count,
        )
        break
```

**预期收益**：修复逻辑错误，使中断条件按配置注释预期工作。

### 3.2 中优先级优化

#### 优化 6：修复 ScraperWorker 重复翻页问题

**问题**：循环内每页导航两次（当前页 + 预跳转下一页），浪费网络请求和时间。

**方案**：移除循环末尾的预跳转，让循环自然翻页（见缺陷 8）。

**预期收益**：减少约 50% 的页面导航请求，缩短列表抓取时间。

#### 优化 7：优化 ScraperWorker 逐条查询+写入为批量 upsert

**问题**：`_process_page` 对每行数据先 `exists_by_registration_number` 再 `insert`/`update`，每条至少 2 次数据库操作，且每次写入单独 commit。

**方案**：

1. 在 `CTRTrialRepository` 中新增 `upsert_by_registration_number(registration_number, **fields) -> bool`。
2. Worker 侧改为单次 upsert，消除查询步骤（见缺陷 9）。

**预期收益**：每条记录减少 1 次数据库查询，列表抓取速度提升约 30-50%。

#### 优化 8：分离浏览器 Worker 的查询与写入 session

**问题**：`9_change_scraper`、`10_change_download`、`12_status_check` 的 `_process_range` 中，`session_scope` 包裹了整个 Playwright 操作，session 持有时间过长。

**方案**：将数据查询、浏览器操作、数据写入分为三个阶段，使用独立 session（见缺陷 11/12/13）。

**预期收益**：减少 SQLite 锁竞争，提高多线程并发写入效率。

#### 优化 9：统一 Worker 方法排序为自底向上

**问题**：当前所有 Worker 方法按"自顶向下"排列，不符合规范。

**方案**：对每个 Worker 类，将方法按调用链倒序重排：

```
推荐顺序（自底向上）：
1. _parse_xxx / _is_proj_not_found / _parse_history_table 等底层辅助 @staticmethod
2. _process_range / _process_file_range 等线程处理 @staticmethod
3. _run_thread_fetch 中层调度
4. _execute_steps 高层编排
5. load_config 顶层配置
```

**预期收益**：阅读代码时先看到原子操作，再看到组合调用，符合直觉。

#### 优化 10：补充缺失的 docstring

**问题**：`6_ethics`、`7_disease` 的 `load_config`、`_execute_steps`、`_run_thread_fetch`、`_submit` 缺少 docstring。

**方案**：统一补充标准 docstring，格式参照 `1_scraper`。

#### 优化 11：_effective_thread_count 提升到 BaseWorker

**问题**：5 个 Worker 重复定义相同的 `_effective_thread_count` 方法。

**方案**：在 `BaseWorker` 中添加：

```python
def _effective_thread_count(self, thread_count: int | None) -> int:
    """解析实际使用的线程数。None 时使用 CPU 核数。

    Args:
        thread_count: 配置中的线程数；为 None 时使用 CPU 核数。

    Returns:
        至少为 1 的线程数。
    """
    if thread_count is None:
        return max(1, cpu_count() or 1)
    return max(1, int(thread_count))
```

各 Worker 调用改为 `self._effective_thread_count(cfg.thread_count)`。

**预期收益**：消除 5 处重复代码，统一行为。

### 3.3 低优先级优化

#### 优化 12：改进 parser CSS 选择器鲁棒性

**问题**：`parser_details.py` 使用大量 `nth-of-type` 选择器，对 DOM 变化极其敏感。

**方案**：分阶段优化：

1. **短期**：为每个字段的选择器添加注释说明其对应的字段标签文本，便于后续维护。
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

#### 优化 13：DownloadWorker 改为线程内复用 page

**问题**：当前每条记录创建/销毁一个 page，开销较大；且 `save_page_and_mark` 内部会关闭 page，阻碍复用。

**方案**：

1. 将 `save_page_and_mark` 拆分为 `read_page_content(page, filter_script=True) -> str` 与显式 `page.close()` 两步。
2. Worker 侧改为线程内复用单个 page（见缺陷 10）。

**预期收益**：减少 page 创建/销毁开销，每条记录节省约 50-100ms。

#### 优化 14：config.ini 中 archive_dir 路径去中文

**问题**：`archive_dir = D:\中国临床试验注册中心` 路径含中文，可能引发编码问题。

**方案**：改为英文路径 `D:\projects\trials\data\ctr_archive`，同步修改代码中对该路径的引用（实际代码均通过 `cfg.archive_dir` 读取，无硬编码，仅需改配置）。

#### 优化 15：清理死代码与统一常量定义

**问题**：

- `utils/browser.py` 的 `open_batch_tabs` 未被调用（缺陷 17）
- `parser_details.py` / `parser_history.py` 的 `_get_text_list_from_selector` 未被调用
- `constants.PROJ_NOT_FOUND_MARKERS` 未被使用（缺陷 16）
- `NO_DATA_TEXT`、`NOT_FOUND_MARKER`、`SEARCH_PROJ_BASE_URL` 等常量散落在各 Worker（缺陷 19）
- `BASE_URL` / `LIST_BASE_URL` / `SEARCH_PROJ_BASE_URL` 重复定义（缺陷 20）

**方案**：

1. 删除 `open_batch_tabs`、`_get_text_list_from_selector` 等死代码。
2. 将 `NO_DATA_TEXT`、`NOT_FOUND_MARKER`、`SEARCH_PROJ_BASE_URL`、`DELETE_STATUS_EXISTS`、`DELETE_STATUS_NOT_FOUND` 等业务常量统一迁移到 `constants.py`。
3. 各 Worker 通过 `from apps.chictr.constants import ...` 导入使用。

**预期收益**：减少代码冗余，统一常量管理，降低维护成本。

---

## 优化实施优先级汇总

| 优先级 | 编号 | 优化项 | 影响范围 | 对应缺陷 |
|--------|------|--------|---------|---------|
| 高 | 1 | 合并 parser 重复代码 | utils/ | 缺陷 7 |
| 高 | 2 | 统一 thread_count 解析 | common/ + 9 Worker | 缺陷 6 |
| 高 | 3 | 补充 6_ethics/7_disease 中文注释 | 2 Worker | 缺陷 2 |
| 高 | 4 | 引入批量写入安全机制 | 7 Worker + 2 Repository | 缺陷 1 |
| 高 | 5 | 修复 cumulative_exists 累计逻辑 | 1_scraper | 缺陷 14 |
| 中 | 6 | 修复 ScraperWorker 重复翻页 | 1_scraper | 缺陷 8 |
| 中 | 7 | 优化 ScraperWorker 批量 upsert | 1_scraper + ctr_trial repo | 缺陷 9 |
| 中 | 8 | 分离浏览器 Worker 查询/写入 session | 3 Worker | 缺陷 11/12/13 |
| 中 | 9 | 统一 Worker 方法排序 | 12 Worker | 缺陷 3 |
| 中 | 10 | 补充缺失 docstring | 6_ethics/7_disease | 缺陷 4 |
| 中 | 11 | _effective_thread_count 提升到 BaseWorker | common/ + 5 Worker | 缺陷 5 |
| 低 | 12 | 改进 CSS 选择器鲁棒性 | utils/ | 缺陷 15 |
| 低 | 13 | DownloadWorker 复用 page | 2_download + utils/browser | 缺陷 10 |
| 低 | 14 | archive_dir 路径去中文 | config.ini | 缺陷 18 |
| 低 | 15 | 清理死代码与统一常量定义 | utils/ + constants.py + 多 Worker | 缺陷 16/17/19/20 |

---

## 附录：与旧方案的主要差异

| 项 | 旧方案 | 本方案（基于实际代码核对） |
|----|--------|--------------------------|
| 批量写入缺陷涉及 Worker 数 | 9 个 | 7 个（`2_download` 已批量更新 is_download，`8_archive` 不写库） |
| 中文注释覆盖率 | 全部 ❌ | `6_ethics`/`7_disease` 为 ❌，其余 10 个为 ⚠️（已有 region 区块与少量行内注释） |
| 函数排序 | 全部 ⚠️ | 全部 ❌（明确违反自底向上规范） |
| docstring 完整性 | 全部 ⚠️ | 仅 `6_ethics`/`7_disease` 为 ❌，其余已补齐 |
| `cumulative_exists` 逻辑 | 列为中优先级优化 14 | 提升为高优先级优化 5（语义与配置注释不符，影响中断行为） |
| `constants.PROJ_NOT_FOUND_MARKERS` 未使用 | 未识别 | 新增缺陷 16 |
| `open_batch_tabs` 死代码 | 未识别 | 新增缺陷 17 |
| 常量散落与重复定义 | 未识别 | 新增缺陷 19、20 |
| `2_download` 的 `save_page_and_mark` 关闭 page 阻碍复用 | 未识别 | 在缺陷 10 中补充说明 |
| parser 两文件差异点 | 仅提及选择器前缀与 safety_committee | 补充行号偏移、final_results 选择器、sample_collection 选择器、返回值类型差异 |
| `8_archive` 重置 is_parsed / `9_change_scraper` 重置 is_update / `11_change_parser` 归档迁移 | 未提及 | 在 1.6 节补充说明 |
