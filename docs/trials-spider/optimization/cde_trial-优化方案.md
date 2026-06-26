# CDE 临床试验数据采集项目 — 优化方案

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| 1 | 🔴 高 | 导入与入口 | `__main__.py` 导入不存在的 `main()` 函数 | `__main__.py` | ✅ 已修复 |
| 2 | 🟡 中 | 代码质量 | `build_change_log_row` 与 `build_change_log_row_db_compare` 大量重复代码 | `utils/compare.py` | ✅ 已修复 |
| 3 | 🟡 中 | 代码质量 | `fetch_single_page_once` 与 `fetch_single_page_content` 职责重叠 | `utils/browser.py` | ✅ 已修复 |
| 4 | 🟡 中 | 代码质量 | `compare_single_file` 在 utils 中直接写库 | `utils/compare.py` | 🟡 部分完成 |
| 5 | 🟡 中 | 日志规范 | `parse_dir_html` 使用 `print` 而非 `logger` | `utils/file.py` | ✅ 已修复 |
| 6 | 🔴 高 | 异常处理 | Institution/Sponsor/Ethics 异常时未 rollback | `workers/5,7,9` | ✅ 已修复 |
| 7 | 🔴 高 | 线程/异步 | ParserWorker 在线程内调用 `asyncio.run()` | `workers/4` | ✅ 已修复 |
| 8 | 🟡 中 | Worker 结构 | ArchiveWorker 延迟导入 | `workers/11` | ✅ 已修复 |
| 9 | 🟡 中 | Worker 结构 | ScraperWorker 直接覆写 `execute()` | `workers/1` | ✅ 已修复 |
| 10 | 🔴 高 | 性能 | StatisticsWorker N+1 查询问题 | `workers/10` | ✅ 已修复 |
| 11 | 🟡 中 | Worker 结构 | 非浏览器 Worker Config 不合理继承 `BrowserConfig` | 8 个 Worker | ✅ 已修复 |
| 13 | 🟡 中 | 注释规范 | `if`/`for`/函数调用缺少单行中文注释 | 多个 Worker | ❌ 未修复 |

> 注：原问题 12（批量写入逐条回退机制）经评估不引入，已从方案中移除。当前批量写入已具备分批提交 + 异常 rollback，满足业务需求。

---

## 二、逐项修改方案

### 2.1 导入与入口

#### 编号 1：`__main__.py` 导入不存在的 `main()` 函数（🔴）

**现状**：`__main__.py` 尝试导入 `main()` 函数，但该函数不存在。

**修改方案**：修正导入路径，使其指向正确的入口函数。

**涉及文件**：`__main__.py`

**状态**：✅ 已修复

---

### 2.2 代码质量

#### 编号 2：`build_change_log_row` 重复代码（🟡）

**现状**：`build_change_log_row` 与 `build_change_log_row_db_compare` 存在大量重复代码。

**修改方案**：
- 新增 `_normalize_field_value(raw, normalized)` 私有函数，统一处理单字段的标准化存储格式（None/str/list/dict/其他）
- 新增 `_build_change_log_row_impl(registration_number, source_date, compare_date, old_data, new_data)` 公共实现，遍历 `COMPARE_FIELDS` 并委托 `_normalize_field_value`
- `build_change_log_row` 改为薄包装，仅委托 `_build_change_log_row_impl`
- 删除 `build_change_log_row_db_compare`（无外部调用，与 `build_change_log_row` 完全重复）

**涉及文件**：`utils/compare.py`

**状态**：✅ 已修复

---

#### 编号 3：浏览器抓取函数职责重叠（🟡）

**现状**：`fetch_single_page_once` 与 `fetch_single_page_content` 职责重叠。

**修改方案**：删除 `fetch_single_page_once`（无外部调用，与 `fetch_single_page_content` 职责重叠），同步更新模块 docstring。

**涉及文件**：`utils/browser.py`

**状态**：✅ 已修复

---

#### 编号 4：`compare_single_file` 在 utils 中写库（🟡）

**现状**：`compare_single_file` 在 utils 中直接调用 `init_db` + `get_session_local` + `CDETrialChangeLogRepository.upsert_by_row` 写库，违反 utils 层不直接写库的约定。

**修改方案**：
- ✅ 已删除 `build_change_log_row_db_compare`（与 `build_change_log_row` 完全重复）
- ✅ 新增 `compare_single_file_to_row`（纯解析版本，不写库）
- ❌ `compare_single_file` 函数仍保留，未被删除

调用方应使用 `compare_single_file_to_row`（纯解析版本）+ 自行 upsert，之后可删除 `compare_single_file`。

**涉及文件**：`utils/compare.py`

**状态**：🟡 部分完成（`build_change_log_row_db_compare` 已删除，`compare_single_file` 仍保留）

---

### 2.3 日志规范

#### 编号 5：`parse_dir_html` 使用 `print`（🟡）

**现状**：`parse_dir_html` 文件不存在时使用 `print` 输出，而非 `logger`。

**修改方案**：
- `parse_dir_html` 新增 `logger: Logger | None = None` 参数
- 文件不存在时改为 `logger.warning("文件不存在，文件路径：{}", p)`（logger 为 None 时静默返回 None）
- 新增 `from common.log import Logger` 导入
- 同步更新 `utils/compare.py` 中 `parse_dir_html` 的两处调用，传入 `logger=logger`

**涉及文件**：`utils/file.py`、`utils/compare.py`

**状态**：✅ 已修复

---

### 2.4 异常处理

#### 编号 6：Institution/Sponsor/Ethics 异常时未 rollback（🔴）

**现状**：`InstitutionWorker`、`SponsorWorker`、`EthicsWorker` 在异常时未执行 rollback，可能导致数据库状态不一致。

**修改方案**：在异常处理分支中补充 `session.rollback()` 调用。

**涉及文件**：`workers/5_institution`、`workers/7_sponsor`、`workers/9_ethics`

**状态**：✅ 已修复

---

### 2.5 线程/异步

#### 编号 7：ParserWorker 在线程内调用 `asyncio.run()`（🔴）

**现状**：`ParserWorker` 在多线程池内调用 `asyncio.run()`，可能导致事件循环冲突。

**修改方案**：改为同步调用模式，避免线程内嵌套异步事件循环。

**涉及文件**：`workers/4_parser`

**状态**：✅ 已修复

---

### 2.6 Worker 结构

#### 编号 8：ArchiveWorker 延迟导入（🟡）

**现状**：`ArchiveWorker` 在 `_execute_steps` 内部才导入 `CDETrialRepository`。

**修改方案**：将 `from database.repositories.cde_trial import CDETrialRepository` 从 `_execute_steps` 内部移到文件顶部。

**涉及文件**：`workers/11_archive`

**状态**：✅ 已修复

---

#### 编号 9：ScraperWorker 直接覆写 `execute()`（🟡）

**现状**：`ScraperWorker` 直接覆写 `execute()` 方法，绕过 `BaseWorker` 对 `STEP_ABORT_EXCEPTIONS` 的统一捕获逻辑。

**修改方案**：
- 删除 `def execute(self) -> dict[str, Any]: return asyncio.run(self._execute_async())`
- 新增 `def _execute_steps(self) -> dict[str, Any]:`，内部 `return asyncio.run(self._execute_async_steps())`
- `_execute_async` 重命名为 `_execute_async_steps`，与 `UpdateWorker` 模式一致
- 保留 `BaseWorker.execute()` 对 `STEP_ABORT_EXCEPTIONS` 的统一捕获逻辑

**涉及文件**：`workers/1_scraper`

**状态**：✅ 已修复

---

#### 编号 11：非浏览器 Worker Config 继承 BrowserConfig（🟡）

**现状**：8 个非浏览器 Worker 的 Config dataclass 继承了 `BrowserConfig`，语义不合理。

**修改方案**（共 8 个 Worker）：
1. Config dataclass 父类从 `BrowserConfig, DatabaseConfig` 改为 `DatabaseConfig`
2. 移除 `from common.browser import BrowserConfig, load_browser_config` 导入
3. `load_config()` 中移除 `browser_cfg = load_browser_config(self.config, self.logger)` 与 `**asdict(browser_cfg)`

> 注：`13_compare` 保留 `target_url` 字段（仍通过 `get_target_url` 读取，用于配置展示），但不再继承 `BrowserConfig`。

**涉及文件**：`workers/5_institution`、`workers/6_investigator`、`workers/7_sponsor`、`workers/8_drug`、`workers/9_ethics`、`workers/10_statistics`、`workers/11_archive`、`workers/13_compare`

**状态**：✅ 已修复

---

### 2.7 性能

#### 编号 10：StatisticsWorker N+1 查询（🔴）

**现状**：`StatisticsWorker` 存在 N+1 查询问题，每条记录触发一次额外数据库查询。

**修改方案**：改为批量查询，一次获取所有需要的数据。

**涉及文件**：`workers/10_statistics`

**状态**：✅ 已修复

---

### 2.8 注释规范

#### 编号 13：`if`/`for`/函数调用缺少单行中文注释（🟡）

**现状**：多数 Worker 的 `_process_range` 等静态方法内，`if` 判断、`for` 循环、关键函数调用缺少单行中文注释。

| Worker | 状态 |
|--------|------|
| 1_scraper | ⚠️ 部分缺失 |
| 2_update | ⚠️ 部分缺失 |
| 3_erratum | ⚠️ 部分缺失 |
| 4_parser | ⚠️ 部分缺失 |
| 5~9 提取类 | ⚠️ 部分缺失 |
| 10_statistics | ✅ 较完善 |
| 11_archive | ⚠️ 部分缺失 |
| 12_unregister | ⚠️ 部分缺失 |
| 13_compare | ⚠️ 部分缺失 |

**修改方案**：按规范逐文件补充中文注释，说明业务意图而非翻译代码。

**涉及文件**：多个 Worker

**状态**：❌ 未修复

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| 1 | `__main__.py` 导入不存在的 `main()` | 修正导入路径 |
| 2 | `build_change_log_row` 重复代码 | 抽取 `_build_change_log_row_impl` 公共实现，删除 `build_change_log_row_db_compare` |
| 3 | 浏览器抓取函数职责重叠 | 删除死代码 `fetch_single_page_once` |
| 5 | `parse_dir_html` 使用 `print` | 改为 `logger.warning`，新增 `logger` 参数 |
| 6 | Institution/Sponsor/Ethics 异常未 rollback | 补充 `session.rollback()` |
| 7 | ParserWorker 在线程内调用 `asyncio.run()` | 改为同步调用模式 |
| 8 | ArchiveWorker 延迟导入 | 导入移到文件顶部 |
| 9 | ScraperWorker 直接覆写 `execute()` | 改为 `_execute_steps` 模式 |
| 10 | StatisticsWorker N+1 查询 | 改为批量查询 |
| 11 | 非浏览器 Worker Config 继承 BrowserConfig | 8 个 Worker 的 Config 改为继承 `DatabaseConfig` |

### 3.2 部分完成 🟡

| 编号 | 问题 | 剩余工作 |
|------|------|---------|
| 4 | `compare_single_file` 在 utils 中写库 | `build_change_log_row_db_compare` 已删除，`compare_single_file` 仍保留，需改用 `compare_single_file_to_row` 后删除 |

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| 13 | if/for/函数调用缺少单行中文注释 | 涉及多个 Worker，工作量大，暂未实施 |

### 3.4 暂不实施 ⏸

（无）

---

## 附录

### A. 项目概述

`cde_trial` 是 trials-spider 下的临床试验数据采集应用，目标网站为中国药物临床试验登记与信息公示平台（`chinadrugtrials.org.cn`）。项目采用 **13 步流水线** 架构，从网页抓取到数据解析、子表提取、统计计算、归档对比，形成完整的数据处理闭环。

### B. 架构概览

```
main.py（入口，编排 13 个 Worker）
  │
  ├── run_standard_pipeline() → 依次执行各 Worker
  │
  ├── config.ini（统一配置：main/log/browser/database/cde + 各 Worker 节）
  │
  ├── constants.py（应用常量：字段列表、正则、状态键名）
  │
  ├── utils/（纯业务工具模块，不直接写库）
  │   ├── browser.py    — 异步浏览器操作
  │   ├── check.py      — HTML 完整性校验
  │   ├── compare.py    — 数据比对
  │   ├── extract.py    — 子表数据提取
  │   ├── file.py       — 文件操作
  │   ├── page.py       — HTML 解析
  │   └── test_drug_parse.py — 试验药物解析
  │
  └── workers/（13 个 Worker，按编号顺序执行）
      1_scraper → 2_update → 3_erratum → 4_parser → 5_institution → 6_investigator
      → 7_sponsor → 8_drug → 9_ethics → 10_statistics → 11_archive → 12_unregister → 13_compare
```

### C. Worker 规范合规性总评

| 检查项 | 合规率 | 说明 |
|--------|--------|------|
| 继承 BaseWorker + Config dataclass | 13/13 (100%) | 全部合规 |
| 无禁止模式 | 5/5 (100%) | 全部合规 |
| 步骤编排 `with self.step` | 13/13 (100%) | 全部合规 |
| 多线程 `split_task_ranges` + `run_thread_pool` + `@staticmethod` | 12/13 (92%) | Compare Worker 未使用 |
| 浏览器线程隔离 | 4/4 (100%) | 全部合规 |
| 批量写入分批提交 | 9/9 (100%) | 全部有分批 |
| 异常处理 rollback | 6/6 (100%) | 全部已补齐 |
| Config 继承合理性 | 13/13 (100%) | 非浏览器 Worker 已移除 BrowserConfig |
| utils 不直接写库 | 🟡 部分合规 | `compare_single_file` 仍保留 |
| if/for/函数调用中文注释 | ~30% | 大部分缺失 |
| 函数命名（私有_前缀） | ~95% | 基本合规 |
| 函数排序（自顶向下） | ~80% | 基本合规 |
| docstring 完整性 | ~70% | 部分 Worker 缺失 |

### D. 本次修复详情（2026-06-25）

#### 问题 2：消除 compare.py 重复代码

**修改文件**：`utils/compare.py`

- 新增 `_normalize_field_value(raw, normalized)` 私有函数
- 新增 `_build_change_log_row_impl(...)` 公共实现
- `build_change_log_row` 改为薄包装
- 删除 `build_change_log_row_db_compare`

#### 问题 3：统一 browser.py 抓取函数

**修改文件**：`utils/browser.py`

- 删除 `fetch_single_page_once`
- 同步更新模块 docstring

#### 问题 4：移除 compare.py 直接数据库依赖 🟡 部分修复

**修改文件**：`utils/compare.py`

- ✅ 已删除 `build_change_log_row_db_compare`
- ✅ 新增 `compare_single_file_to_row`（纯解析版本）
- ❌ `compare_single_file` 仍保留

#### 问题 5：修复 parse_dir_html 的 print

**修改文件**：`utils/file.py`、`utils/compare.py`

- `parse_dir_html` 新增 `logger` 参数
- 文件不存在时改为 `logger.warning`
- 同步更新两处调用

#### 问题 8：修复 ArchiveWorker 延迟导入

**修改文件**：`workers/11_archive/run.py`

- 将 `CDETrialRepository` 导入移到文件顶部
- 同步移除 `BrowserConfig` 继承

#### 问题 9：ScraperWorker 改为 `_execute_steps` 模式

**修改文件**：`workers/1_scraper/run.py`

- 删除 `def execute()` 覆写
- 新增 `def _execute_steps()`
- `_execute_async` 重命名为 `_execute_async_steps`

#### 问题 11：移除非浏览器 Worker 的 BrowserConfig

**修改文件**（共 8 个）：`workers/5~11`、`workers/13`

- Config 父类从 `BrowserConfig, DatabaseConfig` 改为 `DatabaseConfig`
- 移除 `BrowserConfig` 导入
- 移除 `load_browser_config` 调用