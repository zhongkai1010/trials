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
| 6 | 🔴 | `InstitutionWorker`/`SponsorWorker`/`EthicsWorker` 异常时未 rollback | ✅ 已修复 |
| 7 | 🔴 | `ParserWorker` 在线程内调用 `asyncio.run()` | ✅ 已修复 |
| 10 | 🔴 | `StatisticsWorker` N+1 查询问题 | ✅ 已完成 |

### 2.2 待修复问题

#### 问题 2：`build_change_log_row` 与 `build_change_log_row_db_compare` 大量重复代码

**优先级**：🟡 中

**位置**：[compare.py:268-407](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/compare.py#L268)

两个函数的核心逻辑几乎完全相同（字段遍历、标准化比较、old/new 值处理），仅参数和少数字段不同。约 140 行重复代码。

**建议**：抽取公共的 `_build_change_log_row_impl()` 内部函数，两个公共函数委托调用。

---

#### 问题 3：`fetch_single_page_once` 与 `fetch_single_page_content` 职责重叠

**优先级**：🟡 中

**位置**：[browser.py:113-231](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/browser.py#L113)

`fetch_single_page_once` 和 `fetch_single_page_content` 都执行"跳转页面 → 获取注册号 → 获取 HTML → 校验完整性"的流程，但返回值不同、错误处理策略不同。

**建议**：统一为一个核心函数，通过参数控制返回值格式和重试行为。

---

#### 问题 4：`compare_single_file` 在 utils 中直接写库

**优先级**：🟡 中

**位置**：[compare.py:587-630](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/compare.py#L587)

`compare_single_file` 在 `utils/compare.py` 中直接调用 `init_db()` + `get_session_local()` + `CDETrialChangeLogRepository` 写库。`utils/` 模块应为纯业务逻辑，不应包含数据库写入操作。

> 已有 `compare_single_file_to_row` 作为纯解析版本，返回行数据供调用方自行 upsert。

**建议**：移除此函数，或将其移到 Worker 层。

---

#### 问题 5：`parse_dir_html` 使用 `print` 而非 `logger`

**优先级**：🟡 中

**位置**：[file.py:74](file:///d:/projects/trials/trials-spider/apps/cde_trial/utils/file.py#L74)

```python
print(f"文件不存在，文件路径：{p}")
```

应使用 `logger.warning` 替代 `print`，保持日志输出统一。

---

#### 问题 8：`ArchiveWorker` 延迟导入

**优先级**：🟡 中

**位置**：[11_archive/run.py:113-115](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/11_archive/run.py#L113)

```python
with get_session_local()() as session:
    from database.repositories.cde_trial import CDETrialRepository
```

在函数内部延迟导入 `CDETrialRepository`，不符合 Python 导入规范。

**建议**：将导入移到文件顶部。

---

#### 问题 9：`ScraperWorker` 直接覆写 `execute()`

**优先级**：🟡 中

**位置**：[1_scraper/run.py:110-111](file:///d:/projects/trials/trials-spider/apps/cde_trial/workers/1_scraper/run.py#L110)

```python
def execute(self) -> dict[str, Any]:
    return asyncio.run(self._execute_async())
```

ScraperWorker 覆写了 `execute()` 方法（因为需要 `asyncio.run`），而不是使用推荐的 `_execute_steps()` 模式。虽然功能正确，但绕过了 `BaseWorker.execute()` 中的 `STEP_ABORT_EXCEPTIONS` 捕获逻辑。

> 注：`UpdateWorker` 已正确使用 `_execute_steps` 模式（`_execute_steps` 内部调用 `asyncio.run`）。

**建议**：参照 `UpdateWorker` 模式，改为 `_execute_steps` + `_execute_async_steps`。

---

#### 问题 11：非浏览器 Worker Config 不合理继承 `BrowserConfig`

**优先级**：🟡 中

当前 8 个非浏览器 Worker（5_institution、6_investigator、7_sponsor、8_drug、9_ethics、10_statistics、11_archive、13_compare）的 Config 均继承了 `BrowserConfig`，但这些 Worker 完全不使用浏览器。这导致 Config 中包含大量无用的浏览器配置字段。

**建议**：非浏览器 Worker 的 Config 仅继承 `DatabaseConfig`，移除 `BrowserConfig` 继承；同时移除 `load_config()` 中的 `browser_cfg = load_browser_config(...)` 和 `**asdict(browser_cfg)`。

---

#### 问题 12：批量写入缺少逐条回退机制

**优先级**：🟡 中

多数 Worker 在批量提交失败时直接跳过或仅记录错误，未实现"逐条回退"机制。规范要求单批异常时对该批记录逐条重试，确保仅脏数据丢失而非整批。

| Worker | 分批提交 | 逐条回退 | 评估 |
|--------|---------|---------|------|
| 1_scraper | ✅ | ❌ | 不符合 |
| 4_parser | ✅ | ❌ | 不符合 |
| 5_institution | ✅ + Lock | ❌ | 不符合 |
| 6_investigator | ✅ + Lock | ❌ | 不符合 |
| 7_sponsor | ✅ + Lock | ❌ | 不符合 |
| 8_drug | ✅ + Lock | ❌ | 不符合 |
| 9_ethics | ✅ + Lock | ❌ | 不符合 |
| 10_statistics | ✅ + Lock + retry | ❌ | 不符合 |
| 13_compare | ✅ 逐条 upsert | ❌ | 不符合 |

---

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
| 2 | 🟡 | `build_change_log_row` 重复代码 | `utils/compare.py` | 待修复 |
| 3 | 🟡 | 浏览器抓取函数职责重叠 | `utils/browser.py` | 待修复 |
| 4 | 🟡 | `compare_single_file` 在 utils 中写库 | `utils/compare.py` | 待修复 |
| 5 | 🟡 | `parse_dir_html` 使用 `print` | `utils/file.py` | 待修复 |
| 6 | 🔴 | Institution/Sponsor/Ethics 异常时未 rollback | workers/5,7,9 | ✅ 已修复 |
| 7 | 🔴 | ParserWorker 在线程内调用 `asyncio.run()` | workers/4 | ✅ 已修复 |
| 8 | 🟡 | ArchiveWorker 延迟导入 | workers/11 | 待修复 |
| 9 | 🟡 | ScraperWorker 直接覆写 `execute()` | workers/1 | 待修复 |
| 10 | 🔴 | StatisticsWorker N+1 查询 | workers/10 | ✅ 已完成 |
| 11 | 🟡 | 非浏览器 Worker Config 继承 BrowserConfig | 8 个 Worker | 待修复 |
| 12 | 🟡 | 批量写入缺少逐条回退机制 | 多个 Worker | 待修复 |
| 13 | 🟡 | if/for/函数调用缺少单行中文注释 | 多个 Worker | 待修复 |

---

## 第三部分：优化建议优先级排序

| 优先级 | 编号 | 优化项 | 预期收益 | 改动范围 |
|--------|------|--------|---------|---------|
| 🔴 高 | - | 已全部完成 | - | - |
| 🟡 中 | 11 | 移除非浏览器 Worker 的 BrowserConfig | Config 语义清晰 | 8 文件 |
| 🟡 中 | 12 | 实现批量写入逐条回退 | 数据写入可靠性 | 多文件 |
| 🟡 中 | 2 | 消除 compare.py 重复代码 | 减少 140 行重复 | 1 文件 |
| 🟡 中 | 4 | 移除 compare.py 直接数据库依赖 | 抽象边界清晰 | 1 文件 |
| 🟡 中 | 9 | ScraperWorker 改为 `_execute_steps` 模式 | 规范合规 | 1 文件 |
| 🟡 中 | 8 | 修复 ArchiveWorker 延迟导入 | 代码规范 | 1 文件 |
| 🟡 中 | 5 | 修复 parse_dir_html 的 print | 日志统一 | 1 文件 |
| 🟡 中 | 13 | 补充 if/for/函数调用中文注释 | 规范合规 | 多文件 |
| 🟢 低 | 3 | 统一 browser.py 抓取函数 | 减少逻辑重叠 | 1 文件 |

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
| 批量写入逐条回退 | 0/9 (0%) | 全部缺失 |
| 异常处理 rollback | 6/6 (100%) | 全部已补齐 |
| if/for/函数调用中文注释 | ~30% | 大部分缺失 |
| 函数命名（私有_前缀） | ~95% | 基本合规 |
| 函数排序（自顶向下） | ~80% | 基本合规 |
| docstring 完整性 | ~70% | 部分 Worker 缺失 |

**综合评估**：所有高优先级问题已修复。项目整体架构设计合理，核心 Worker 规范（继承、Config、步骤编排、线程隔离）均已满足。剩余改进方向集中在：**Config 继承清理**（移除 BrowserConfig）、**批量写入安全性**（逐条回退）、**注释规范**（中文单行注释、docstring）和**代码重复消除**（compare.py、browser.py）。