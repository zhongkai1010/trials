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
  ├── utils/（纯业务工具模块，不直接写库）
  │   ├── browser.py    — 异步浏览器操作（跳页、抓取、获取总数）
  │   ├── check.py      — HTML 完整性校验
  │   ├── compare.py    — 数据比对（差异检测、变更日志行构建）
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
- 提供 `main()` 入口函数，供 `__main__.py` 导入

**Worker 执行顺序**：Scraper → Update → Erratum → Parser → Institution → Investigator → Sponsor → Drug → Ethics → Statistics → Archive → Unregister → Compare

### 1.4 各 Worker 职责与数据流向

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
- **容错**：累计错误达 `max_errors` 时自动重启浏览器

#### 3_erratum — 勘误补缺
- **职责**：检测 `download_dir` 中缺失的页码，重新下载补全
- **并发模型**：单协程
- **数据流**：扫描已有 HTML → 计算缺失页码 → 逐页下载补全

#### 4_parser — HTML 解析入库
- **职责**：读取 `download_dir` 下 HTML 文件，解析后 upsert 到 `cde_trial` 表
- **并发模型**：多线程（`ThreadPoolExecutor`）
- **数据流**：HTML 文件 → `parse_from_html()` → `CDETrialRepository.upsert_batch()`

#### 5_institution ~ 9_ethics — 子表提取
- **职责**：从 `cde_trial` 的 JSON 字段提取子表信息，写入对应子表
- **并发模型**：多线程 + `Lock` 串行化 commit
- **数据流**：`cde_trial` → 提取函数 → 对应 Repository.upsert()

#### 10_statistics — 统计指标计算
- **职责**：基于 `cde_trial` 及子表数据计算统计指标，写入 `cde_trial_statistic`
- **并发模型**：多线程 + `_STATISTICS_DB_WRITE_LOCK` + `retry_on_database_lock`
- **数据流**：`cde_trial` + 子表 → `_compute_statistics()` → `CDETrialStatisticRepository.upsert_row()`

#### 11_archive — 数据归档
- **职责**：重置解析状态 → 复制 HTML 到 `all` 目录 → 打包 zip → 清空下载目录
- **并发模型**：单线程

#### 12_unregister — 注销记录检测
- **职责**：逐条打开详情页，通过页面标题判断记录是否已注销
- **并发模型**：`asyncio` + Playwright（每协程独立 browser/context）
- **数据流**：CDE 网站 → 页面标题判断 → 更新 `delete_status`

#### 13_compare — 数据对比
- **职责**：对相邻日期的 zip 归档进行 HTML 级别比对，检测字段变更并写入变更日志
- **并发模型**：`ThreadPoolExecutor`（解析比对阶段多线程，写库在主线程）
- **数据流**：zip 解压 → HTML 解析 → 字段比对 → `cde_trial_change_log`

---

## 第二部分：缺陷与问题识别

### 2.1 已修复问题

| 编号 | 优先级 | 问题 | 状态 |
|------|--------|------|------|
| 1 | 🔴 | `__main__.py` 导入不存在的 `main()` 函数 | ✅ 已修复 |
| 2 | 🟡 | `build_change_log_row` 与 `build_change_log_row_db_compare` 大量重复代码 | ✅ 已修复 |
| 3 | 🟡 | `fetch_single_page_once` 与 `fetch_single_page_content` 职责重叠 | ✅ 已修复 |
| 4 | 🟡 | `compare_single_file` 在 utils 中直接写库 | ✅ 已修复 |
| 5 | 🟡 | `parse_dir_html` 使用 `print` 而非 `logger` | ✅ 已修复 |
| 6 | 🔴 | `InstitutionWorker`/`SponsorWorker`/`EthicsWorker` 异常时未 rollback | ✅ 已修复 |
| 7 | 🔴 | `ParserWorker` 在线程内调用 `asyncio.run()` | ✅ 已修复 |
| 8 | 🟡 | `ArchiveWorker` 延迟导入 | ✅ 已修复 |
| 9 | 🟡 | `ScraperWorker` 直接覆写 `execute()` | ✅ 已修复 |
| 10 | 🔴 | `StatisticsWorker` N+1 查询问题 | ✅ 已完成 |
| 11 | 🟡 | 非浏览器 Worker Config 不合理继承 `BrowserConfig` | ✅ 已修复 |

### 2.2 待修复问题

#### 问题 13：`if`/`for`/函数调用缺少单行中文注释

**优先级**：🟡 中

多数 Worker 的 `_process_range` 等静态方法内，`if` 判断、`for` 循环、关键函数调用缺少单行中文注释。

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

---

### 2.3 问题汇总表

| 编号 | 优先级 | 问题 | 位置 | 状态 |
|------|--------|------|------|------|
| 1 | 🔴 | `__main__.py` 导入不存在的 `main()` 函数 | `__main__.py` | ✅ 已修复 |
| 2 | 🟡 | `build_change_log_row` 重复代码 | `utils/compare.py` | ✅ 已修复 |
| 3 | 🟡 | 浏览器抓取函数职责重叠 | `utils/browser.py` | ✅ 已修复 |
| 4 | 🟡 | `compare_single_file` 在 utils 中写库 | `utils/compare.py` | ✅ 已修复 |
| 5 | 🟡 | `parse_dir_html` 使用 `print` | `utils/file.py` | ✅ 已修复 |
| 6 | 🔴 | Institution/Sponsor/Ethics 异常时未 rollback | workers/5,7,9 | ✅ 已修复 |
| 7 | 🔴 | ParserWorker 在线程内调用 `asyncio.run()` | workers/4 | ✅ 已修复 |
| 8 | 🟡 | ArchiveWorker 延迟导入 | workers/11 | ✅ 已修复 |
| 9 | 🟡 | ScraperWorker 直接覆写 `execute()` | workers/1 | ✅ 已修复 |
| 10 | 🔴 | StatisticsWorker N+1 查询 | workers/10 | ✅ 已完成 |
| 11 | 🟡 | 非浏览器 Worker Config 继承 BrowserConfig | 8 个 Worker | ✅ 已修复 |
| 13 | 🟡 | if/for/函数调用缺少单行中文注释 | 多个 Worker | 待修复 |

> 注：原问题 12（批量写入逐条回退机制）经评估不引入，已从方案中移除。当前批量写入已具备分批提交 + 异常 rollback，满足业务需求。

---

## 第三部分：优化建议优先级排序

| 优先级 | 编号 | 优化项 | 预期收益 | 改动范围 | 状态 |
|--------|------|--------|---------|---------|------|
| 🔴 高 | 1,6,7,10 | 已全部完成 | - | - | ✅ |
| 🟡 中 | 2 | 消除 compare.py 重复代码 | 抽取 `_build_change_log_row_impl` 公共实现 | 1 文件 | ✅ 已完成 |
| 🟡 中 | 3 | 统一 browser.py 抓取函数 | 删除死代码 `fetch_single_page_once` | 1 文件 | ✅ 已完成 |
| 🟡 中 | 4 | 移除 compare.py 直接数据库依赖 | 删除 `compare_single_file`，utils 不写库 | 1 文件 | ✅ 已完成 |
| 🟡 中 | 5 | 修复 parse_dir_html 的 print | 改为 `logger.warning` | 1 文件 | ✅ 已完成 |
| 🟡 中 | 8 | 修复 ArchiveWorker 延迟导入 | 导入移到文件顶部 | 1 文件 | ✅ 已完成 |
| 🟡 中 | 9 | ScraperWorker 改为 `_execute_steps` 模式 | 保留 `STEP_ABORT_EXCEPTIONS` 捕获 | 1 文件 | ✅ 已完成 |
| 🟡 中 | 11 | 移除非浏览器 Worker 的 BrowserConfig | Config 语义清晰 | 8 文件 | ✅ 已完成 |
| 🟡 中 | 13 | 补充 if/for/函数调用中文注释 | 规范合规 | 多文件 | 待修复 |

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
| 异常处理 rollback | 6/6 (100%) | 全部已补齐 |
| Config 继承合理性 | 13/13 (100%) | 非浏览器 Worker 已移除 BrowserConfig |
| utils 不直接写库 | 全部合规 | `compare_single_file` 已删除 |
| if/for/函数调用中文注释 | ~30% | 大部分缺失 |
| 函数命名（私有_前缀） | ~95% | 基本合规 |
| 函数排序（自顶向下） | ~80% | 基本合规 |
| docstring 完整性 | ~70% | 部分 Worker 缺失 |

**综合评估**：所有高优先级问题已修复，中优先级问题（2/3/4/5/8/9/11）已全部修复。项目整体架构设计合理，核心 Worker 规范（继承、Config、步骤编排、线程隔离、Config 继承合理性、utils 抽象边界）均已满足。剩余改进方向集中在：**注释规范**（中文单行注释、docstring）。

---

## 附录：本次修复详情（2026-06-25）

### 问题 2：消除 compare.py 重复代码

**修改文件**：[utils/compare.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/compare.py)

- 新增 `_normalize_field_value(raw, normalized)` 私有函数，统一处理单字段的标准化存储格式（None/str/list/dict/其他）
- 新增 `_build_change_log_row_impl(registration_number, source_date, compare_date, old_data, new_data)` 公共实现，遍历 `COMPARE_FIELDS` 并委托 `_normalize_field_value`
- `build_change_log_row` 改为薄包装，仅委托 `_build_change_log_row_impl`
- 删除 `build_change_log_row_db_compare`（无外部调用，与 `build_change_log_row` 完全重复）

### 问题 3：统一 browser.py 抓取函数

**修改文件**：[utils/browser.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/browser.py)

- 删除 `fetch_single_page_once`（无外部调用，与 `fetch_single_page_content` 职责重叠）
- 同步更新模块 docstring，移除对 `fetch_single_page_once` 的引用

### 问题 4：移除 compare.py 直接数据库依赖

**修改文件**：[utils/compare.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/compare.py)

- 删除 `compare_single_file` 函数（在 utils 中直接 `init_db` + `get_session_local` + `CDETrialChangeLogRepository.upsert_by_row` 写库）
- 移除模块顶部的 `from database import get_session_local, init_db`、`from database.repositories.cde_trial_change_log import CDETrialChangeLogRepository`、`from database.types import DatabaseConfig` 导入
- 更新模块 docstring，明确"本模块为纯业务逻辑层，不直接写库"
- 调用方应使用已有的 `compare_single_file_to_row`（纯解析版本）+ 自行 upsert

### 问题 5：修复 parse_dir_html 的 print

**修改文件**：[utils/file.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/file.py)

- `parse_dir_html` 新增 `logger: Logger | None = None` 参数
- 文件不存在时改为 `logger.warning("文件不存在，文件路径：{}", p)`（logger 为 None 时静默返回 None）
- 新增 `from common.log import Logger` 导入
- 同步更新 [utils/compare.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/compare.py) 中 `parse_dir_html` 的两处调用，传入 `logger=logger`

### 问题 8：修复 ArchiveWorker 延迟导入

**修改文件**：[workers/11_archive/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/11_archive/run.py)

- 将 `from database.repositories.cde_trial import CDETrialRepository` 从 `_execute_steps` 内部移到文件顶部
- 同步移除 `BrowserConfig` 继承（见问题 11）

### 问题 9：ScraperWorker 改为 `_execute_steps` 模式

**修改文件**：[workers/1_scraper/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/1_scraper/run.py)

- 删除 `def execute(self) -> dict[str, Any]: return asyncio.run(self._execute_async())`
- 新增 `def _execute_steps(self) -> dict[str, Any]:`，内部 `return asyncio.run(self._execute_async_steps())`
- `_execute_async` 重命名为 `_execute_async_steps`，与 `UpdateWorker` 模式一致
- 保留 `BaseWorker.execute()` 对 `STEP_ABORT_EXCEPTIONS` 的统一捕获逻辑

### 问题 11：移除非浏览器 Worker 的 BrowserConfig

**修改文件**（共 8 个）：

- [workers/5_institution/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/5_institution/run.py)
- [workers/6_investigator/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/6_investigator/run.py)
- [workers/7_sponsor/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/7_sponsor/run.py)
- [workers/8_drug/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/8_drug/run.py)
- [workers/9_ethics/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/9_ethics/run.py)
- [workers/10_statistics/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/10_statistics/run.py)
- [workers/11_archive/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/11_archive/run.py)
- [workers/13_compare/run.py](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/13_compare/run.py)

每个文件的修改：

1. Config dataclass 父类从 `BrowserConfig, DatabaseConfig` 改为 `DatabaseConfig`
2. 移除 `from common.browser import BrowserConfig, load_browser_config` 导入
3. `load_config()` 中移除 `browser_cfg = load_browser_config(self.config, self.logger)` 与 `**asdict(browser_cfg)`

> 注：`13_compare` 保留 `target_url` 字段（仍通过 `get_target_url` 读取，用于配置展示），但不再继承 `BrowserConfig`。
