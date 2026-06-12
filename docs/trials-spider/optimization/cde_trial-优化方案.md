# CDE 临床试验数据采集项目 — 优化方案

---

## 第一部分：项目全面分析

### 1.1 项目概述

`cde_trial` 是 trials-spider 下的临床试验数据采集应用，目标网站为中国药物临床试验登记与信息公示平台（`chinadrugtrials.org.cn`）。项目采用 **13 步流水线** 架构，从网页抓取到数据解析、子表提取、统计计算、归档对比，形成完整的数据处理闭环。

### 1.2 架构设计

```
main.py（入口，编排 13 个 Worker）
  │
  ├── run_standard_pipeline() → 依次执行各 Worker
  │
  ├── config.ini（统一配置：main/log/browser/database/cde + 各 Worker 节）
  │
  ├── constants.py（应用常量：字段列表、正则、状态键名）
  │
  ├── utils/（纯业务工具模块）
  │   ├── browser.py    — 异步浏览器操作（跳页、抓取、获取总数）
  │   ├── check.py      — HTML 完整性校验
  │   ├── compare.py    — 数据比对（差异检测、变更日志构建）
  │   ├── extract.py    — 子表数据提取（机构/研究者/申办方）
  │   ├── file.py       — 文件操作（HTML 列表、路径索引、目录解析）
  │   ├── page.py       — HTML 解析（selectolax 解析全部字段）
  │   └── test_drug_parse.py — 试验药物 name/usage 结构化解析
  │
  └── workers/（13 个 Worker，按编号顺序执行）
      ├── 1_scraper      — 全量数据抓取（Playwright 异步并发）
      ├── 2_update       — 滚动更新（增量下载 HTML）
      ├── 3_erratum      — 勘误补缺（检测缺失页码并补下载）
      ├── 4_parser       — HTML 解析入库
      ├── 5_institution  — 机构子表提取
      ├── 6_investigator — 研究者子表提取
      ├── 7_sponsor      — 申办方子表提取
      ├── 8_drug         — 试验药物子表提取
      ├── 9_ethics       — 伦理委员会子表提取
      ├── 10_statistics  — 统计指标计算
      ├── 11_archive     — 数据归档（zip 打包）
      ├── 12_unregister  — 注销记录检测
      └── 13_compare     — 数据对比（相邻日期 zip 比对）
```

### 1.3 main.py 编排逻辑

- 导入 `database.models` 注册 ORM 元数据
- 定义 `_WORKER_CLASSES` 列表（13 个 Worker 按执行顺序排列）
- 调用 `run_standard_pipeline(_WORKER_CLASSES, __file__)` 依次执行
- `run_standard_pipeline` 内部：加载配置 → 初始化数据库 → 遍历 Worker 列表 → 按 `enabled` 过滤 → 执行 `worker.execute()`

**Worker 执行顺序**：Scraper → Update → Erratum → Compare → Parser → Institution → Investigator → Sponsor → Drug → Ethics → Statistics → Archive → Unregister

> 注意：Compare（步骤 4）排在 Parser（步骤 5）之前，这意味着数据对比发生在 HTML 解析入库之前，对比的是原始 HTML 文件而非数据库记录。

### 1.4 config.ini 配置结构

| 配置节 | 用途 | 关键参数 |
|--------|------|----------|
| `[main]` | 应用名称与前缀 | name, prefix |
| `[log]` | 日志配置 | level, log_dir, log_filename, console, file, encoding |
| `[browser]` | 浏览器配置 | headless, slow_mo, page_timeout, viewport_*, locale, timezone, user_agent |
| `[database]` | 数据库配置 | database_path, create_if_not_exists, use_wal_mode, busy_timeout_ms |
| `[cde]` | CDE 公共配置 | target_url, download_dir, save_dir, status_file |
| `[scraper]` | 数据抓取 | enabled, thread_count, db_batch_size, max_quantity, max_refresh_retries |
| `[update]` | 滚动更新 | enabled, max_quantity, thread_count, file_batch_size, max_errors, max_browser_restarts |
| `[erratum]` | 勘误处理 | enabled, max_refresh_retries |
| `[parser]` | 数据解析 | enabled, thread_count, db_batch_size, file_batch_size |
| `[institution]`~`[ethics]` | 子表提取 | enabled, thread_count, batch_size |
| `[statistics]` | 统计计算 | enabled, thread_count, batch_size |
| `[archive]` | 数据归档 | enabled |
| `[unregister]` | 注销检测 | enabled, thread_count |
| `[compare]` | 数据对比 | enabled, thread_count, batch_size |

### 1.5 各 Worker 职责与数据流向

#### 1_scraper — 全量数据抓取

- **职责**：打开 CDE 列表页，按页码逐条抓取详情页 HTML，解析后直接 upsert 到 `cde_trial` 表
- **并发模型**：`asyncio` + Playwright（每个协程独立 browser/context/page）
- **数据流**：CDE 网站 → Playwright 抓取 → `parse_from_html()` 解析 → `_flush_cde_trial_batch()` 批量写库
- **特点**：抓取与解析一体化，不保存中间 HTML 文件

#### 2_update — 滚动更新

- **职责**：增量下载新增记录的 HTML 文件到 `download_dir`
- **并发模型**：`asyncio` + Playwright
- **数据流**：CDE 网站 → Playwright 抓取 → 文件批量写入磁盘
- **状态管理**：通过 `status.json` 记录 `last_updated_count`，支持断点续传
- **容错**：累计错误达 `max_errors` 时自动重启浏览器，最多重启 `max_browser_restarts` 次

#### 3_erratum — 勘误补缺

- **职责**：检测 `download_dir` 中缺失的页码，重新下载补全
- **并发模型**：单协程（未使用多协程）
- **数据流**：扫描已有 HTML → 计算缺失页码 → 逐页下载补全

#### 4_parser — HTML 解析入库

- **职责**：读取 `download_dir` 下 HTML 文件，解析后 upsert 到 `cde_trial` 表
- **并发模型**：多线程（`ThreadPoolExecutor`）
- **数据流**：HTML 文件 → `parse_from_html()` → `CDETrialRepository.upsert_batch()`
- **前置条件**：仅当 `last_updated_count == 0` 时执行（即所有文件已下载完毕）

#### 5_institution — 机构子表提取

- **职责**：从 `cde_trial` 的 JSON 字段提取机构信息，写入 `cde_trial_institution`
- **并发模型**：多线程 + `Lock` 串行化 commit
- **数据流**：`cde_trial` → `extract_institutions()` → `CDETrialInstitutionRepository.upsert()`

#### 6_investigator — 研究者子表提取

- **职责**：从 `cde_trial` 提取研究者信息，写入 `cde_trial_investigator`
- **并发模型**：同 institution
- **数据流**：`cde_trial` → `extract_investigators()` → `CDETrialInvestigatorRepository.upsert()`

#### 7_sponsor — 申办方子表提取

- **职责**：从 `cde_trial` 提取申办方信息，写入 `cde_trial_sponsor`
- **并发模型**：同 institution
- **数据流**：`cde_trial` → `extract_sponsors()` → `CDETrialSponsorRepository.upsert()`

#### 8_drug — 试验药物子表提取

- **职责**：从 `cde_trial` 的 `test_drug` JSON 解析结构化药物信息，写入 `cde_trial_drug`
- **并发模型**：同 institution
- **数据流**：`cde_trial` → `load_test_drug_items()` + `parse_test_drug_name/usage()` → `CDETrialDrugRepository.upsert()`

#### 9_ethics — 伦理委员会子表提取

- **职责**：从 `cde_trial` 的 `ethics_committee_info` JSON 提取伦理信息，写入 `cde_trial_ethic`
- **并发模型**：同 institution
- **数据流**：`cde_trial` → `loads_json_array_dict_items()` → `CDETrialEthicRepository.upsert()`

#### 10_statistics — 统计指标计算

- **职责**：基于 `cde_trial` 及子表数据计算统计指标（入组率、时间效率、复杂度等），写入 `cde_trial_statistic`
- **并发模型**：多线程 + `_STATISTICS_DB_WRITE_LOCK` + `retry_on_database_lock`
- **数据流**：`cde_trial` + 子表 → `_compute_statistics()` → `CDETrialStatisticRepository.upsert_row()`
- **特点**：计算逻辑复杂，涉及 10 大类统计指标

#### 11_archive — 数据归档

- **职责**：重置解析状态 → 复制 HTML 到 `all` 目录 → 打包 zip → 清空下载目录
- **并发模型**：单线程
- **前置条件**：`last_updated_count == 0`（所有文件已处理完毕）

#### 12_unregister — 注销记录检测

- **职责**：逐条打开详情页，通过页面标题判断记录是否已注销
- **并发模型**：`asyncio` + Playwright（每协程独立 browser/context）
- **数据流**：CDE 网站 → 页面标题判断 → 更新 `delete_status`

#### 13_compare — 数据对比

- **职责**：对相邻日期的 zip 归档进行 HTML 级别比对，检测字段变更并写入变更日志
- **并发模型**：`ThreadPoolExecutor`（解析比对阶段多线程，写库在主线程）
- **数据流**：zip 解压 → HTML 解析 → 字段比对 → `cde_trial_change_log`

### 1.6 utils/ 工具模块功能

| 模块 | 核心功能 | 主要函数 |
|------|----------|----------|
| `browser.py` | 异步浏览器操作 | `get_trial_total_items()`, `fetch_single_page_content()`, `jump_to_page_async()`, `get_registration_number_by_locator()` |
| `check.py` | HTML 完整性校验 | `is_html_complete()`, `check_html_completeness()`, `get_missing_sections()` |
| `compare.py` | 数据比对辅助 | `normalize_value()`, `has_diff()`, `build_change_log_row()`, `compare_single_file_to_row()`, `match_main_paths_batch()` |
| `extract.py` | 子表数据提取 | `extract_institutions()`, `extract_investigators()`, `extract_sponsors()` |
| `file.py` | 文件操作 | `list_html_paths_recursive_sorted()`, `stem_to_reg_no()`, `build_reg_no_html_path_index()`, `parse_dir_html()`, `parse_download_dir_files()` |
| `page.py` | HTML 解析（~1500 行） | `parse_from_html()`, `create_project()`, 30+ 个 `get_xxx()` 字段提取函数 |
| `test_drug_parse.py` | 试验药物解析 | `parse_test_drug_name()`, `parse_test_drug_usage()`, `load_test_drug_items()` |

---

## 第二部分：缺陷与问题识别

### 2.1 Worker 开发规范合规性检查

#### 2.1.1 Worker 继承与 Config dataclass

| Worker | 继承 BaseWorker | Config dataclass | 评估 |
|--------|----------------|-----------------|------|
| 1_scraper | ✅ | ✅ `ScraperConfig` | 合规 |
| 2_update | ✅ | ✅ `UpdateConfig` | 合规 |
| 3_erratum | ✅ | ✅ `ErratumConfig` | 合规 |
| 4_parser | ✅ | ✅ `ParserConfig` | 合规 |
| 5_institution | ✅ | ✅ `InstitutionConfig` | 合规 |
| 6_investigator | ✅ | ✅ `InvestigatorConfig` | 合规 |
| 7_sponsor | ✅ | ✅ `SponsorConfig` | 合规 |
| 8_drug | ✅ | ✅ `DrugConfig` | 合规 |
| 9_ethics | ✅ | ✅ `EthicsConfig` | 合规 |
| 10_statistics | ✅ | ✅ `StatisticsConfig` | 合规 |
| 11_archive | ✅ | ✅ `ArchiveConfig` | 合规 |
| 12_unregister | ✅ | ✅ `UnregisterConfig` | 合规 |
| 13_compare | ✅ | ✅ `CompareConfig` | 合规 |

**结论**：全部 Worker 均正确继承 `BaseWorker` 并定义了 Config dataclass。

#### 2.1.2 禁止模式检查

| 禁止模式 | 检查结果 | 说明 |
|----------|---------|------|
| `def run()` 兼容入口 | ✅ 无 | 所有 Worker 使用 `execute()` / `_execute_steps()` |
| 独立 `task.py` | ✅ 无 | 所有逻辑在 `run.py` 内 |
| `_Holder` 间接提交 | ✅ 无 | 直接使用 `XxxWorker._process_range` |
| 独立 `_load_xxx_config()` | ✅ 无 | 配置加载内联在 `load_config()` |
| `apps/*/database/` 表 CRUD | ✅ 无 | 均使用 `database.repositories.*` |

**结论**：无禁止模式违规。

#### 2.1.3 步骤编排 `with self.step(n, desc)` 检查

| Worker | 使用 `self.step` | 评估 |
|--------|-----------------|------|
| 1_scraper | ✅ 5 步 | 合规 |
| 2_update | ✅ 9 步 | 合规 |
| 3_erratum | ✅ 5 步 | 合规 |
| 4_parser | ✅ 5 步 | 合规 |
| 5_institution | ✅ 5 步 | 合规 |
| 6_investigator | ✅ 5 步 | 合规 |
| 7_sponsor | ✅ 5 步 | 合规 |
| 8_drug | ✅ 5 步 | 合规 |
| 9_ethics | ✅ 5 步 | 合规 |
| 10_statistics | ✅ 5 步 | 合规 |
| 11_archive | ✅ 7 步 | 合规 |
| 12_unregister | ✅ 5 步 | 合规 |
| 13_compare | ✅ 5 步 | 合规 |

**结论**：全部 Worker 均使用 `with self.step(n, desc)` 编排步骤。

#### 2.1.4 多线程模式检查

| Worker | 并发模型 | `split_task_ranges` | `run_thread_pool` | `@staticmethod` | 评估 |
|--------|---------|---------------------|--------------------|-----------------|------|
| 1_scraper | asyncio | ✅ | ❌ 自行 `asyncio.gather` | ✅ `_task` | 异步模式，合规 |
| 2_update | asyncio | ✅ | ❌ 自行 `asyncio.gather` | ✅ `_task` | 异步模式，合规 |
| 3_erratum | asyncio | ❌ 单协程 | ❌ | ✅ `_task` | 单协程，无需分片 |
| 4_parser | 多线程 | ✅ | ✅ | ✅ `_process_range` | 合规 |
| 5_institution | 多线程 | ✅ | ✅ | ✅ `_process_range` | 合规 |
| 6_investigator | 多线程 | ✅ | ✅ | ✅ `_process_range` | 合规 |
| 7_sponsor | 多线程 | ✅ | ✅ | ✅ `_process_range` | 合规 |
| 8_drug | 多线程 | ✅ | ✅ | ✅ `_process_range` | 合规 |
| 9_ethics | 多线程 | ✅ | ✅ | ✅ `_process_range` | 合规 |
| 10_statistics | 多线程 | ✅ | ✅ | ✅ `_process_range` | 合规 |
| 11_archive | 单线程 | ❌ | ❌ | ❌ | 单线程归档，合规 |
| 12_unregister | asyncio | ✅ | ❌ 自行 `asyncio.gather` | ✅ `_task` | 异步模式，合规 |
| 13_compare | 多线程 | ❌ | ❌ 自行 `ThreadPoolExecutor` | ✅ `_process_pair` | 见问题 |

**问题**：13_compare 的 `_process_pair` 内部自行创建 `ThreadPoolExecutor`，未使用 `BaseWorker.run_thread_pool`，且未使用 `split_task_ranges` 划分任务。

#### 2.1.5 浏览器 Worker 线程隔离检查

| Worker | 每线程独立 browser | try/finally 释放 | 评估 |
|--------|-------------------|-----------------|------|
| 1_scraper | ✅ 每协程独立 | ✅ | 合规 |
| 2_update | ✅ 每协程独立 | ✅ `_close_browser` | 合规 |
| 3_erratum | ✅ 单协程 | ✅ | 合规 |
| 12_unregister | ✅ 每协程独立 | ✅ | 合规 |

**结论**：浏览器 Worker 均实现了线程级隔离。

#### 2.1.6 批量写入分批提交 + 逐条回退检查

| Worker | 分批提交 | 逐条回退 | 评估 |
|--------|---------|---------|------|
| 1_scraper | ✅ `db_batch_size` | ❌ 无逐条回退 | **不符合** |
| 4_parser | ✅ `db_batch_size` | ❌ 无逐条回退 | **不符合** |
| 5_institution | ✅ `batch_size` + Lock | 🟡 已补异常 rollback，仍无逐条回退 | 部分合规 |
| 6_investigator | ✅ `batch_size` + Lock | ✅ 有 `session.rollback()` | 部分合规 |
| 7_sponsor | ✅ `batch_size` + Lock | 🟡 已补异常 rollback，仍无逐条回退 | 部分合规 |
| 8_drug | ✅ `batch_size` + Lock | ✅ 有 `session.rollback()` | 部分合规 |
| 9_ethics | ✅ `batch_size` + Lock | 🟡 已补异常 rollback，仍无逐条回退 | 部分合规 |
| 10_statistics | ✅ `batch_size` + Lock + retry | ✅ 有 `session.rollback()` | 合规 |
| 13_compare | ✅ 逐条 upsert | ❌ 无回退 | 部分合规 |

**问题**：多数 Worker 在批量提交失败时直接跳过或仅记录错误，未实现"逐条回退"机制。规范要求单批异常时对该批记录逐条重试，确保仅脏数据丢失而非整批。

#### 2.1.7 中文注释检查

| Worker | if/for/函数调用有单行中文注释 | 评估 |
|--------|------------------------------|------|
| 1_scraper | ⚠️ 部分有，部分缺失 | **需改进** |
| 2_update | ⚠️ 部分有，部分缺失 | **需改进** |
| 3_erratum | ⚠️ 部分有，部分缺失 | **需改进** |
| 4_parser | ⚠️ 部分有，部分缺失 | **需改进** |
| 5~9 提取类 | ⚠️ 部分有，部分缺失 | **需改进** |
| 10_statistics | ✅ 较完善 | 合规 |
| 11_archive | ⚠️ 部分有，部分缺失 | **需改进** |
| 12_unregister | ⚠️ 部分有，部分缺失 | **需改进** |
| 13_compare | ⚠️ 部分有，部分缺失 | **需改进** |

**问题**：多数 Worker 的 `_process_range` 等静态方法内，`if` 判断、`for` 循环、关键函数调用缺少单行中文注释。例如：

```python
# 当前写法（1_scraper _task）
if len(data_buffer) >= db_batch_size:
    await _flush_cde_trial_batch(data_buffer, db_write_lock)
    data_buffer.clear()

# 规范要求
if len(data_buffer) >= db_batch_size:  # 达到批量阈值，提交写库
    await _flush_cde_trial_batch(data_buffer, db_write_lock)
    data_buffer.clear()
```

#### 2.1.8 函数命名检查

| 问题 | 位置 | 说明 |
|------|------|------|
| `fetch_single_page_once` | `utils/browser.py:163` | 公共函数但功能与 `fetch_single_page_content` 重叠，命名不够清晰 |
| `_fetch_single_page_content_once` | `utils/browser.py:84` | ✅ 私有函数 `_` 前缀，合规 |
| `compare_single_file` | `utils/compare.py:587` | 公共函数，直接写库，与 `compare_single_file_to_row` 职责重叠 |

**结论**：命名基本合规，存在少量函数职责重叠问题。

#### 2.1.9 函数排序检查（自底向上，公共函数在文件最底部）

| 文件 | 评估 | 说明 |
|------|------|------|
| `utils/browser.py` | ⚠️ | 公共函数 `jump_to_page_async` 在文件底部（325 行），但 `get_trial_total_items`（234 行）在其上方，中间夹着 `_fetch_single_page_content_once`（84 行）和 `fetch_single_page_content`（113 行），排序不够严格 |
| `utils/compare.py` | ⚠️ | 私有函数 `_registration_number_text`（410 行）和 `_page_registration_numbers_align_with_expected`（417 行）出现在公共函数 `compare_single_file`（587 行）之前，但中间夹着多个公共函数 |
| `utils/page.py` | ❌ | **严重不符合**。`create_project`（1304 行）是公共入口函数，但放在文件中间偏后位置，其后的 `get_trial_results_summary` 等函数仍在它之后。私有函数 `_get_domestic_and_foreign`、`_get_try_integer`、`_get_try_datetime` 在文件顶部（15-88 行），合规。但 `create_project` 应在文件最底部 |
| `utils/extract.py` | ✅ | 三个公共函数 `extract_institutions`、`extract_investigators`、`extract_sponsors` 在文件底部，合规 |
| `utils/check.py` | ✅ | 公共函数在底部，合规 |
| `utils/file.py` | ✅ | 公共函数在底部，合规 |

**问题**：`utils/page.py` 的 `create_project` 不在文件最底部，其后面还有 `get_trial_results_summary` 等函数。

#### 2.1.10 docstring 完整性检查

| 文件 | 评估 | 说明 |
|------|------|------|
| `utils/browser.py` | ✅ | 所有函数有完整 docstring |
| `utils/check.py` | ✅ | 所有函数有完整 docstring |
| `utils/compare.py` | ✅ | 所有函数有完整 docstring |
| `utils/extract.py` | ✅ | 所有函数有完整 docstring |
| `utils/file.py` | ⚠️ | `list_html_paths_recursive_sorted`、`stem_to_reg_no`、`build_reg_no_html_path_index` 有 docstring，但 `parse_dir_html` 的 docstring 较简略 |
| `utils/page.py` | ⚠️ | 各 `get_xxx` 函数有 docstring 但过于简略，仅重复函数名的中文翻译，缺少参数说明和返回值说明 |
| `utils/test_drug_parse.py` | ✅ | 所有函数有完整 docstring |
| Worker run.py | ⚠️ | `load_config()` 缺少 docstring；部分 `_process_range` 缺少完整的 Args/Returns 说明 |

### 2.2 代码缺陷与潜在问题

#### 问题 1：`__main__.py` 导入错误 ✅ 已修复

**优先级**：🔴 高

**位置**：[__main__.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/__main__.py)

**修复方式**：在 `main.py` 中添加 `main()` 函数，内部调用 `run_standard_pipeline(_WORKER_CLASSES, __file__)`，使 `from .main import main` 正常工作。

```python
from .main import main

if __name__ == "__main__":
    main()
```

`main.py` 中并未定义 `main()` 函数，只有 `if __name__ == "__main__":` 块。此 `__main__.py` 执行时会抛出 `ImportError`。

**建议**：在 `main.py` 中添加 `main()` 函数，或修改 `__main__.py` 直接调用 `run_standard_pipeline`。

#### 问题 2：`utils/page.py` 文件过大（~1500 行）

**优先级**：🟡 中

**位置**：[page.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/page.py)

该文件包含 30+ 个字段提取函数和 1 个组装函数，每个函数都有极长的 CSS 选择器字符串。文件可读性差，维护成本高。

**建议**：按 HTML 章节拆分为多个模块（如 `_page_basic.py`、`_page_applicant.py`、`_page_trial_info.py` 等），由 `page.py` 统一导出。

#### 问题 3：`build_change_log_row` 与 `build_change_log_row_db_compare` 大量重复代码

**优先级**：🟡 中

**位置**：[compare.py:268-407](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/compare.py#L268)

两个函数的核心逻辑几乎完全相同（字段遍历、标准化比较、old/new 值处理），仅参数和少数字段不同。约 140 行重复代码。

**建议**：抽取公共的 `_build_change_log_row_impl()` 内部函数，两个公共函数委托调用。

#### 问题 4：`fetch_single_page_once` 与 `fetch_single_page_content` 职责重叠

**优先级**：🟡 中

**位置**：[browser.py:113-231](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/browser.py#L113)

`fetch_single_page_once`（163 行）和 `fetch_single_page_content`（113 行）都执行"跳转页面 → 获取注册号 → 获取 HTML → 校验完整性"的流程，但返回值不同、错误处理策略不同。两者逻辑高度重叠但独立维护。

**建议**：统一为一个核心函数，通过参数控制返回值格式和重试行为。

#### 问题 5：`compare_single_file` 直接写库违反抽象边界

**优先级**：🟡 中

**位置**：[compare.py:587-630](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/compare.py#L587)

`compare_single_file` 在 `utils/compare.py` 中直接调用 `init_db()` + `get_session_local()` + `CDETrialChangeLogRepository` 写库。`utils/` 模块应为纯业务逻辑，不应包含数据库写入操作。

**建议**：移除此函数（已有 `compare_single_file_to_row` 作为纯解析版本），或将其移到 Worker 层。

#### 问题 6：`parse_dir_html` 使用 `print` 而非 `logger`

**优先级**：🟡 中

**位置**：[file.py:74](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/file.py#L74)

```python
print(f"文件不存在，文件路径：{p}")
```

应使用 `logger.warning` 替代 `print`，保持日志输出统一。

#### 问题 7：`InstitutionWorker` 异常时未 rollback ✅ 已修复

**优先级**：🔴 高

**位置**：[5_institution/run.py:161-163](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/5_institution/run.py#L161)

```python
except Exception as e:
    error_count += 1
    logger.exception(...)
```

对比 `InvestigatorWorker`（6_institution）和 `DrugWorker`（8_drug）在异常时执行了 `session.rollback()` + `trials_since_commit = 0`，但 `InstitutionWorker` 和 `SponsorWorker`、`EthicsWorker` 缺少 rollback。这可能导致后续 commit 包含脏数据。

**建议**：统一在所有提取类 Worker 的异常处理中添加 `session.rollback()` + `trials_since_commit = 0`。

**修复结果**：`5_institution`、`7_sponsor`、`9_ethics` 已在单条异常分支补充 `session.rollback()` 并重置 `trials_since_commit`，与 `6_investigator`、`8_drug`、`10_statistics` 的异常处理模式对齐。

#### 问题 8：`ParserWorker` 在线程内调用 `asyncio.run()` ✅ 已修复

**优先级**：🔴 高

**位置**：[4_parser/run.py:176](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/4_parser/run.py#L176)

```python
read_result = asyncio.run(read_files_batch_async(file_batch_paths, FILE_ENCODING, logger, process_id))
```

在多线程环境中调用 `asyncio.run()` 存在风险：
1. 如果外层已有事件循环运行，会抛出 `RuntimeError`
2. 每次调用都创建新事件循环，性能开销大

**建议**：改用同步文件读取（`common.file` 中应有同步版本），或在线程外预读文件内容。

**修复结果**：`common/file.py` 已新增同步 `read_files_batch()`；`4_parser` 改为同步批量读取文件，不再在线程内调用 `asyncio.run()`。

#### 问题 9：`ErratumWorker` 未使用多协程

**优先级**：🟡 中

**位置**：[3_erratum/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/3_erratum/run.py)

Erratum 配置了 `thread_count` 但实际只使用单协程处理所有缺失页码，当缺失页码较多时效率低下。

**建议**：参照 `UpdateWorker` 的多协程模式，将缺失页码列表分片后并发下载。

#### 问题 10：`ArchiveWorker` 步骤 2 内延迟导入

**优先级**：🟡 中

**位置**：[11_archive/run.py:79-80](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/11_archive/run.py#L79)

```python
with get_session_local()() as session:
    from database.repositories.cde_trial import CDETrialRepository
```

在函数内部延迟导入 `CDETrialRepository`，不符合 Python 导入规范（应在文件顶部导入），且增加阅读和维护成本。

**建议**：将 `from database.repositories.cde_trial import CDETrialRepository` 移到文件顶部。

#### 问题 11：`ScraperWorker` 和 `UpdateWorker` 未使用 `_execute_steps`

**优先级**：🟡 中

**位置**：[1_scraper/run.py:111-112](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/1_scraper/run.py#L111), [2_update/run.py:116-117](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/2_update/run.py#L116)

这两个 Worker 覆写了 `execute()` 方法（因为需要 `asyncio.run`），而不是使用推荐的 `_execute_steps()` 模式。虽然功能正确，但绕过了 `BaseWorker.execute()` 中的 `STEP_ABORT_EXCEPTIONS` 捕获逻辑。

**建议**：在 `execute()` 中手动捕获 `STEP_ABORT_EXCEPTIONS`，或考虑在基类中增加对异步 Worker 的支持。

#### 问题 12：`page.py` 中 CSS 选择器硬编码且极长

**优先级**：🟡 中

**位置**：[page.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/page.py) 全文

所有字段提取函数使用硬编码的 CSS 选择器路径（如 `html > body > main > div:nth-of-type(2) > ...`），一旦目标网站结构调整，所有选择器都需要逐一修改，维护成本极高。

**建议**：将选择器提取为模块级常量或配置，集中管理。

#### 问题 13：`StatisticsWorker._compute_statistics` 中的 N+1 查询问题 ✅ 已完成

**优先级**：🔴 高

**位置**：[10_statistics/run.py:304-347](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/10_statistics/run.py#L304)

```python
result["test_drug_count"] = drug_repo.count_by_registration_number(reg)
# ...
total_centers, domestic_centers, foreign_centers = inst_repo.count_centers_by_registration_number(reg)
# ...
result["pi_count"] = inv_repo.count_principal_by_registration_number(reg)
# ...
earliest_approval = ... eth_repo.min_approval_date_by_registration_number(reg)
```

**原问题**：每条试验记录都执行 4 次独立的数据库查询（药物数、中心数、PI 数、最早批准日期），在 3 万+ 条记录的场景下将产生 12 万+ 次查询，严重影响性能。

**修复结果**：已在每个线程处理范围内批量预加载当前批次 registration_number 对应的药物数、中心数、PI 数和最早伦理批准日期，并通过映射传入 `_compute_statistics`，避免逐条查询。

#### 问题 14：Config 继承 `BrowserConfig` 的不合理性

**优先级**：🟡 中

多个非浏览器 Worker（如 `InstitutionWorker`、`InvestigatorWorker`、`SponsorWorker`、`DrugWorker`、`EthicsWorker`、`StatisticsWorker`、`ArchiveWorker`、`CompareWorker`）的 Config 均继承了 `BrowserConfig`，但这些 Worker 完全不使用浏览器。这导致 Config 中包含大量无用的浏览器配置字段。

**建议**：非浏览器 Worker 的 Config 仅继承 `DatabaseConfig`，移除 `BrowserConfig` 继承。

### 2.3 问题汇总表

| 编号 | 优先级 | 问题 | 位置 |
|------|--------|------|------|
| 1 | 🔴 高 | `__main__.py` 导入不存在的 `main()` 函数 ✅ 已修复 | `__main__.py` |
| 2 | 🟡 中 | `page.py` 文件过大（~1500 行） | `utils/page.py` |
| 3 | 🟡 中 | `build_change_log_row` 与 `build_change_log_row_db_compare` 重复代码 | `utils/compare.py` |
| 4 | 🟡 中 | `fetch_single_page_once` 与 `fetch_single_page_content` 职责重叠 | `utils/browser.py` |
| 5 | 🟡 中 | `compare_single_file` 在 utils 中直接写库 | `utils/compare.py` |
| 6 | 🟡 中 | `parse_dir_html` 使用 `print` 而非 `logger` | `utils/file.py` |
| 7 | 🔴 高 | `InstitutionWorker`/`SponsorWorker`/`EthicsWorker` 异常时未 rollback ✅ 已修复 | workers/5,7,9 |
| 8 | 🔴 高 | `ParserWorker` 在线程内调用 `asyncio.run()` ✅ 已修复 | workers/4 |
| 9 | 🟡 中 | `ErratumWorker` 未使用多协程 | workers/3 |
| 10 | 🟡 中 | `ArchiveWorker` 延迟导入 | workers/11 |
| 11 | 🟡 中 | Scraper/Update 未使用 `_execute_steps` 模式 | workers/1,2 |
| 12 | 🟡 中 | CSS 选择器硬编码 | `utils/page.py` |
| 13 | 🔴 高 | `StatisticsWorker` N+1 查询问题 ✅ 已完成 | workers/10 |
| 14 | 🟡 中 | 非浏览器 Worker Config 不合理继承 `BrowserConfig` | 多个 Worker |
| 15 | 🟡 中 | 批量写入缺少逐条回退机制 | 多个 Worker |
| 16 | 🟡 中 | `if`/`for`/函数调用缺少单行中文注释 | 多个 Worker |
| 17 | 🟡 中 | `page.py` 函数排序不符合自底向上规范 | `utils/page.py` |
| 18 | 🟡 中 | `page.py` docstring 过于简略 | `utils/page.py` |

---

## 第三部分：优化提效建议

### 3.1 性能优化

#### 优化 1：解决 StatisticsWorker N+1 查询问题 ✅ 已完成

**优先级**：🔴 高 | **预期收益**：统计计算耗时降低 70%+

**原现状**：每条试验记录执行 4 次独立查询，3 万条记录产生 12 万+ 次数据库查询。

**实施结果**：`CDETrialDrugRepository`、`CDETrialInstitutionRepository`、`CDETrialInvestigatorRepository`、`CDETrialEthicRepository` 已分别增加批量统计方法；`StatisticsWorker._process_range` 对当前线程范围内登记号执行 4 次批量聚合查询，再由 `_compute_statistics` 使用映射计算。

```python
registration_numbers = [val(row.get("registration_number")) or "" for row in rows]
drug_count_map = drug_repo.count_by_registration_numbers(registration_numbers)
center_count_map = inst_repo.count_centers_by_registration_numbers(registration_numbers)
pi_count_map = inv_repo.count_principal_by_registration_numbers(registration_numbers)
approval_date_map = eth_repo.min_approval_date_by_registration_numbers(registration_numbers)

stats = StatisticsWorker._compute_statistics(
    r,
    drug_count_map=drug_count_map,
    center_count_map=center_count_map,
    pi_count_map=pi_count_map,
    approval_date_map=approval_date_map,
)
```

```python
# 方案 B：SQL JOIN 一次性获取（更优，但改动较大）
# 在 Repository 层新增方法，返回 JOIN 后的宽表结果
```

#### 优化 2：ParserWorker 替换 `asyncio.run()` 为同步文件读取 ✅ 已完成

**优先级**：🔴 高 | **预期收益**：消除线程内事件循环冲突风险，提升文件读取性能

**方案**：

```python
# 替换前
read_result = asyncio.run(read_files_batch_async(file_batch_paths, FILE_ENCODING, logger, process_id))

# 替换后：使用同步批量读取
from common.file import read_files_batch_sync

read_result = read_files_batch_sync(file_batch_paths, FILE_ENCODING)
```

如果 `common.file` 中没有同步版本，则新增一个：

```python
def read_files_batch_sync(paths: list[Path], encoding: str) -> dict[Path, str]:
    """同步批量读取文件内容。"""
    result = {}
    for p in paths:
        try:
            result[p] = p.read_text(encoding=encoding)
        except (OSError, UnicodeDecodeError):
            pass
    return result
```

**实施结果**：已新增 `read_files_batch(files, encoding, logger, process_id)`，并替换 `4_parser` 中的 `asyncio.run(read_files_batch_async(...))`。

#### 优化 3：ErratumWorker 多协程化

**优先级**：🟡 中 | **预期收益**：勘误补缺耗时降低 50%+

**方案**：参照 `UpdateWorker` 的多协程模式，将缺失页码列表分片：

```python
# 当前：单协程处理所有缺失页码
result = await ErratumWorker._task(missing_pages, total_items, cfg, self.logger, playwright)

# 优化后：分片并发
task_ranges = self.split_task_ranges(len(missing_pages), cfg.thread_count, start_index=0)
coros = [
    ErratumWorker._task(
        missing_pages[start:end+1],  # 切片
        total_items, cfg, self.logger, playwright, position=i,
    )
    for i, (start, end) in enumerate(task_ranges)
]
results = await asyncio.gather(*coros, return_exceptions=True)
```

#### 优化 4：CSS 选择器集中管理

**优先级**：🟡 中 | **预期收益**：网站结构调整时维护成本降低 80%

**方案**：

```python
# selectors.py
SELECTORS = {
    "registration_number": (
        "html > body > main > div:nth-of-type(2) > div > div > div > div > "
        "div:nth-of-type(5) > div > div:nth-of-type(1) > div:nth-of-type(2) > "
        "div > table > tbody > tr:nth-of-type(1) > td:nth-of-type(1)"
    ),
    "drug_name": (
        "html > body > main > div:nth-of-type(2) > div > div > div > div > "
        "div:nth-of-type(5) > div > div:nth-of-type(2) > div:nth-of-type(2) > "
        "div > table:nth-of-type(1) > tbody > tr:nth-of-type(3) > td"
    ),
    # ...
}

# page.py
from .selectors import SELECTORS

def get_registration_number(tree: HTMLParser) -> str:
    element = tree.css_first(SELECTORS["registration_number"])
    return element.text(strip=True) if element else ""
```

### 3.2 代码质量优化

#### 优化 5：统一提取类 Worker 的异常处理模式 ✅ 已完成

**优先级**：🔴 高 | **预期收益**：消除潜在的数据一致性问题

**方案**：为所有提取类 Worker（5-9）统一添加 `session.rollback()` + `trials_since_commit = 0`：

```python
# 统一模式
except Exception as e:
    error_count += 1
    session.rollback()          # 回滚当前事务
    trials_since_commit = 0     # 重置计数器
    logger.exception("线程 {}: registration_number={} 处理失败: {}", process_id, reg, e)
```

**实施结果**：`5_institution`、`7_sponsor`、`9_ethics` 已补齐该异常处理模式。

#### 优化 6：实现批量写入逐条回退机制

**优先级**：🟡 中 | **预期收益**：提升数据写入可靠性，减少整批数据丢失风险

**方案**：在 `_process_range` 中增加逐条回退逻辑：

```python
# 当前：批量提交失败时直接跳过
if len(batch_buffer) >= config.db_batch_size:
    repo.upsert_batch(batch_buffer)
    batch_buffer.clear()

# 优化后：批量提交失败时逐条重试
if len(batch_buffer) >= config.db_batch_size:
    try:
        repo.upsert_batch(batch_buffer)
    except Exception:
        session.rollback()
        logger.warning("批量写入失败，回退逐条重试")
        for record in batch_buffer:
            try:
                repo.upsert_single(record)
            except Exception:
                logger.error("逐条写入失败: {}", record.get("registration_number"))
    batch_buffer.clear()
```

#### 优化 7：消除 `compare.py` 重复代码

**优先级**：🟡 中 | **预期收益**：减少约 80 行重复代码

**方案**：

```python
def _build_change_log_row_impl(
    registration_number: str,
    source_date: str,
    compare_date: str,
    old_data: dict[str, Any],
    new_data: dict[str, Any],
) -> dict[str, Any]:
    """构建变更日志行的核心逻辑（内部实现）。"""
    row: dict[str, Any] = {
        "registration_number": registration_number,
        "source_date": source_date,
        "compare_date": compare_date,
    }
    for k in COMPARE_FIELDS:
        # ... 统一的字段比较与值处理逻辑
    return row

def build_change_log_row(registration_number, source_dir, compare_dir,
                         source_time, compare_time, old_data, new_data,
                         source_stem=None, compare_stem=None):
    """构建变更日志行数据（HTML 对比用）。"""
    return _build_change_log_row_impl(
        registration_number, source_time, compare_time, old_data, new_data,
    )

def build_change_log_row_db_compare(registration_number, source_date,
                                     compare_date, old_data, new_data):
    """构建变更日志行（HTML 与 DB 比对用）。"""
    return _build_change_log_row_impl(
        registration_number, source_date, compare_date, old_data, new_data,
    )
```

#### 优化 8：修复 `__main__.py` 导入错误 ✅ 已修复

**优先级**：🔴 高 | **预期收益**：修复功能缺陷

**已实施方案**：在 `main.py` 中添加 `main()` 函数：

```python
def main() -> None:
    run_standard_pipeline(_WORKER_CLASSES, __file__)
```

#### 优化 9：移除非浏览器 Worker 的 `BrowserConfig` 继承

**优先级**：🟡 中 | **预期收益**：Config 语义更清晰，减少无用字段

**方案**：

```python
# 修改前
@dataclass
class InstitutionConfig(BrowserConfig, DatabaseConfig):
    ...

# 修改后
@dataclass
class InstitutionConfig(DatabaseConfig):
    ...
```

同时移除 `load_config()` 中的 `browser_cfg = load_browser_config(...)` 和 `**asdict(browser_cfg)`。

需要修改的 Worker：5_institution、6_investigator、7_sponsor、8_drug、9_ethics、10_statistics、11_archive、13_compare。

#### 优化 10：统一 `utils/page.py` 的 docstring 规范

**优先级**：🟡 中 | **预期收益**：提升代码可读性

**方案**：为每个 `get_xxx` 函数补充完整的 Args/Returns 说明：

```python
# 修改前
def get_drug_name(tree: HTMLParser) -> str:
    """
    药物名称

    Args:
        tree: HTMLParser 对象

    Returns:
        str: 药物名称
    """
    ...

# 修改后
def get_drug_name(tree: HTMLParser) -> str:
    """从 HTML 解析药物名称（截取"曾用名"之前的部分）。

    Args:
        tree: 已解析的 HTMLParser 对象。

    Returns:
        药物名称字符串；解析失败时返回空字符串。
    """
    ...
```

### 3.3 可复用性优化

#### 优化 11：提取公共的"子表提取 Worker"模式

**优先级**：🟡 中 | **预期收益**：减少 5 个 Worker 间的代码重复

5 个提取类 Worker（5-9）的 `_execute_steps` 和 `_run_thread_fetch` 结构完全相同，仅提取函数和目标 Repository 不同。虽然规范不建议引入中间基类，但可以在 `utils/` 中提供辅助函数减少模板代码：

```python
# utils/extract_helper.py
def run_extract_worker_steps(
    worker: BaseWorker,
    cfg,
    extract_fn,       # 如 extract_institutions
    repo_class,       # 如 CDETrialInstitutionRepository
    columns: list[str] | None = None,
) -> dict[str, Any]:
    """提取类 Worker 的通用步骤编排。"""
    with worker.step(1, "加载配置和初始化"):
        ...

    with worker.step(2, "统计所有记录"):
        init_db(cfg)
        with get_session_local()() as session:
            total_count = CDETrialRepository(session).count_parsed()
        ...

    # ... 通用步骤
```

> 注意：此优化需谨慎，仅在确认 5 个 Worker 的流程完全稳定后再实施。当前阶段建议保持独立文件。

#### 优化 12：`utils/compare.py` 移除直接数据库依赖

**优先级**：🟡 中 | **预期收益**：utils 层纯净化，符合抽象边界

**方案**：移除 `compare_single_file` 函数（已有 `compare_single_file_to_row` 作为纯解析版本），数据库写入逻辑统一在 Worker 层处理。同时移除 `compare.py` 顶部的 `from database import ...` 导入。

### 3.4 优化建议优先级排序

| 优先级 | 编号 | 优化项 | 预期收益 | 改动范围 |
|--------|------|--------|---------|---------|
| 🔴 高 | 8 | 修复 `__main__.py` 导入错误 ✅ 已修复 | 修复功能缺陷 | 1 文件 |
| 🔴 高 | 7 | 统一提取类 Worker 异常 rollback | 消除数据一致性风险 | 3 文件 |
| 🔴 高 | 1 | 解决 StatisticsWorker N+1 查询 | 性能提升 70%+ | 2 文件 |
| 🔴 高 | 8 | ParserWorker 替换 `asyncio.run()` | 消除运行时风险 | 1 文件 |
| 🔴 高 | 15 | 实现批量写入逐条回退 | 数据写入可靠性 | 多文件 |
| 🟡 中 | 9 | ErratumWorker 多协程化 | 勘误效率提升 50%+ | 1 文件 |
| 🟡 中 | 4 | CSS 选择器集中管理 | 维护成本降低 80% | 2 文件 |
| 🟡 中 | 7 | 消除 compare.py 重复代码 | 减少 80 行重复 | 1 文件 |
| 🟡 中 | 9 | 移除非浏览器 Worker 的 BrowserConfig | Config 语义清晰 | 8 文件 |
| 🟡 中 | 5 | 移除 compare.py 直接数据库依赖 | 抽象边界清晰 | 1 文件 |
| 🟡 中 | 10 | 统一 page.py docstring | 代码可读性 | 1 文件 |
| 🟡 中 | 16 | 补充 if/for/函数调用中文注释 | 规范合规 | 多文件 |
| 🟡 中 | 6 | 修复 parse_dir_html 的 print | 日志统一 | 1 文件 |
| 🟡 中 | 10 | 修复 ArchiveWorker 延迟导入 | 代码规范 | 1 文件 |
| 🟡 中 | 17 | 修复 page.py 函数排序 | 规范合规 | 1 文件 |
| 🟢 低 | 11 | 提取公共子表 Worker 模式 | 减少模板代码 | 待稳定后 |
| 🟢 低 | 4 | 统一 browser.py 抓取函数 | 减少逻辑重叠 | 1 文件 |
| 🟢 低 | 2 | 拆分 page.py 为多模块 | 文件可读性 | 多文件 |

---

## 附录：Worker 规范合规性总评

| 检查项 | 合规率 | 说明 |
|--------|--------|------|
| 继承 BaseWorker + Config dataclass | 13/13 (100%) | 全部合规 |
| 无禁止模式 | 5/5 (100%) | 全部合规 |
| 步骤编排 `with self.step` | 13/13 (100%) | 全部合规 |
| 多线程 `split_task_ranges` + `run_thread_pool` + `@staticmethod` | 12/13 (92%) | Compare Worker 未使用 |
| 浏览器线程隔离 | 4/4 (100%) | 全部合规 |
| 批量写入分批提交 | 9/9 (100%) | 全部有分批 |
| 批量写入逐条回退 | 1/9 (11%) | 仅 StatisticsWorker 完整合规 |
| if/for/函数调用中文注释 | ~30% | 大部分缺失 |
| 函数命名（私有_前缀） | ~95% | 基本合规 |
| 函数排序（自底向上） | ~80% | page.py 不合规 |
| docstring 完整性 | ~70% | page.py 和部分 Worker 缺失 |

**综合评估**：项目整体架构设计合理，Worker 开发规范的核心要求（继承、Config、步骤编排、线程隔离）均已满足。主要改进方向集中在：**批量写入安全性**（逐条回退）、**注释规范**（中文单行注释）、**性能优化**（N+1 查询、asyncio.run 在线程中的使用）和**代码重复消除**（compare.py、提取类 Worker）。
