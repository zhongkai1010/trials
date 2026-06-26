# ChiCTR 项目优化方案

> 本方案基于 `trials-spider/apps/chictr` 实际目录与代码现状（截至 2026-06-25）重新核对完善，旧版方案中与代码不符或描述失真的条目已修订。

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| 1 | 🔴 高 | 性能 | 批量写入缺少分批提交机制 | 7 个 Worker + 2 Repository | ❌ 未修复 |
| 2 | 🔴 高 | 注释规范 | 6_ethics / 7_disease 的 run.py 缺少中文注释 | 2 个 Worker | ✅ 已修复 |
| 3 | 🟡 中 | 代码规范 | 函数排序调整为自顶向下 | 12 个 Worker | ✅ 已修复 |
| 4 | 🟡 中 | 代码规范 | 6_ethics / 7_disease 的 load_config 与 _execute_steps 缺少 docstring | 2 个 Worker | ✅ 已修复 |
| 5 | 🟡 中 | 可维护性 | `_effective_thread_count` 方法重复定义 | 5 个 Worker | ✅ 已修复 |
| 6 | 🟡 中 | 可维护性 | thread_count 解析逻辑不一致 | 9 个 Worker | ❌ 未修复 |
| 8 | 🟡 中 | 性能 | ScraperWorker 存在重复翻页逻辑 | `1_scraper` | ❌ 未修复 |
| 9 | 🟡 中 | 性能 | ScraperWorker._process_page 逐条 insert/update | `1_scraper` | ❌ 未修复 |
| 11 | 🟡 中 | 稳定性 | ChangeScraperWorker session 生命周期过长 | `9_change_scraper` | ✅ 已修复 |
| 12 | 🟡 中 | 稳定性 | ChangeDownloadWorker session 生命周期过长 | `10_change_download` | ✅ 已修复 |
| 13 | 🟡 中 | 稳定性 | StatusCheckWorker session 生命周期过长 | `12_status_check` | ✅ 已修复 |
| 14 | 🔴 高 | 逻辑正确性 | ScraperWorker.cumulative_exists 累计逻辑错误 | `1_scraper` | ✅ 已修复 |
| 16 | 🟢 低 | 可维护性 | constants.py 中 PROJ_NOT_FOUND_MARKERS 未被使用 | `constants.py`、`12_status_check` | ❌ 未修复 |
| 17 | 🟢 低 | 可维护性 | utils/browser.py 中 open_batch_tabs 为死代码 | `utils/browser.py` | ✅ 已修复 |
| 18 | 🟢 低 | 配置 | config.ini 中 archive_dir 路径含中文 | `config.ini` | ❌ 未修复 |
| 19 | 🟢 低 | 可维护性 | NO_DATA_TEXT 等常量未集中到 constants.py | `9_change_scraper`、`12_status_check` | ❌ 未修复 |
| 20 | 🟢 低 | 可维护性 | BASE_URL 重复定义 | `1_scraper`、`utils/browser.py`、`12_status_check` | ✅ 已修复 |

> 注：缺陷 7、10、15 在旧版方案中对应其他编号或已被合并，此处按实际核对结果编号。

---

## 二、逐项修改方案

### 2.1 性能

#### 编号 1：批量写入缺少分批提交机制（🔴）

**涉及 Worker**：`3_parser`、`4_institution`、`5_investigator`、`6_ethics`、`7_disease`、`9_change_scraper`、`11_change_parser`（共 7 个）

**现状**：`3_parser` 已改为 `BATCH_SIZE=500` 批量写入，其余 6 个 Worker 仍逐条写入，未实现分批提交。`4_institution`/`5_investigator`/`6_ethics`/`7_disease` 已使用独立 `write_session`，但仍逐条 `insert`。

**修改方案**：
1. 在 `CTRTrialDetailRepository` 与 `CTRTrialChangeDetailRepository` 中新增 `batch_insert_or_replace(records: list[dict]) -> tuple[int, int]`，内部调用 `BaseRepository.batch_upsert(records, ["registration_number"])`
2. Worker 的 `_process_range` 改为先收集 `batch_records`，达到阈值（如 500）后调用 `batch_insert_or_replace`，异常时记录日志并跳过该批

**涉及文件**：7 个 Worker、`database/repositories/ctr_trial_detail.py`、`database/repositories/ctr_trial_change_detail.py`

**状态**：❌ 未修复

---

#### 编号 8：ScraperWorker 存在重复翻页逻辑（🟡）

**现状**：`_run_sequential_pages` 中，循环体内先 `page.goto(BASE_URL + "?page=" + str(page_num))`，循环末尾又 `page.goto(BASE_URL + "?page=" + str(next_page))`，导致每页实际导航两次（第一次处理当前页，第二次预跳转下一页），且最后一页会多一次无效导航。

**修改方案**：移除循环末尾的预跳转逻辑，让循环自然翻页：

```python
for page_num in range(1, total_pages + 1):
    page.goto(f"{BASE_URL}?page={page_num}", timeout=page_timeout)
    if sleep_after_load:
        page.wait_for_timeout(int(sleep_after_load * 1000))
    # ... 处理当前页 ...
```

**涉及文件**：`workers/1_scraper/run.py`

**状态**：❌ 未修复

---

#### 编号 9：ScraperWorker._process_page 逐条 insert/update（🟡）

**现状**：`_process_page` 对每行数据逐条调用 `repo.exists_by_registration_number` + `repo.update_by_registration_number` / `repo.insert`，每条记录至少 2 次数据库操作（1 次查询 + 1 次写入），且每次写入都 `_finalize(commit=True)` 单独提交。

**修改方案**：改为批量 upsert 模式。`CTRTrialRepository` 当前未提供 `upsert_by_registration_number`，需新增：

```python
# database/repositories/ctr_trial.py
def upsert_by_registration_number(self, registration_number: str, **fields) -> bool:
    """按登记号 upsert，返回 True=新增，False=更新。"""
    ...
```

Worker 侧改为单次 upsert，消除查询步骤。

**涉及文件**：`workers/1_scraper/run.py`、`database/repositories/ctr_trial.py`

**状态**：❌ 未修复

---

### 2.2 稳定性

#### 编号 11：ChangeScraperWorker._process_range 中 session 生命周期过长（🟡）

**现状**：已将会话查询与浏览器操作分离，分三个阶段使用独立 session：查询阶段 → 浏览器操作阶段（无 session）→ 写入阶段。

**修改方案**：将查询和写入分离到不同 session，浏览器操作期间不持有 session。

**涉及文件**：`workers/9_change_scraper/run.py`

**状态**：✅ 已修复

---

#### 编号 12：ChangeDownloadWorker._process_range 同样存在 session 生命周期过长（🟡）

**现状**：与缺陷 11 相同，`session_scope` 包裹了 Playwright 浏览器操作与逐条 `set_is_download_by_id` 写入。

**修改方案**：已修复，同缺陷 11。

**涉及文件**：`workers/10_change_download/run.py`

**状态**：✅ 已修复

---

#### 编号 13：StatusCheckWorker._process_range session 生命周期过长（🟡）

**现状**：同缺陷 11，`session_scope` 包裹了 Playwright 浏览器操作与逐条 `set_delete_status` 写入。

**修改方案**：已修复，同缺陷 11。

**涉及文件**：`workers/12_status_check/run.py`

**状态**：✅ 已修复

---

### 2.3 逻辑正确性

#### 编号 14：ScraperWorker.cumulative_exists 累计逻辑错误（🔴）

**现状**：cumulative_exists 在循环外初始化，跨页正确累加，中断条件改为 `cumulative_exists >= exists_cumulative_count`。

**修改方案**：采用方案 B（按累计中断），与配置注释保持一致：

```python
cumulative_exists = 0
for page_num in range(1, total_pages + 1):
    # ... 处理当前页 ...
    cumulative_exists += page_exists
    if exists_cumulative_count > 0 and cumulative_exists >= exists_cumulative_count:
        self.logger.info("累计已存在数 {} >= 阈值 {}, 停止抓取", cumulative_exists, exists_cumulative_count)
        break
```

**涉及文件**：`workers/1_scraper/run.py`

**状态**：✅ 已修复

---

### 2.4 代码规范

#### 编号 3：函数排序已调整为自顶向下（🟡）

**现状**：所有 Worker 类中方法排列顺序已统一调整为 `load_config` → `_execute_steps` → `_run_thread_fetch` → `_process_range`（及辅助方法）的自顶向下顺序，符合项目规范。

**涉及文件**：所有 12 个 Worker 的 `run.py`

**状态**：✅ 已修复

---

#### 编号 4：6_ethics / 7_disease 的 load_config 与 _execute_steps 缺少 docstring（🟡）

**现状**：`EthicsWorker.load_config()`、`DiseaseWorker.load_config()`、`EthicsWorker._execute_steps()`、`DiseaseWorker._execute_steps()`、以及二者的 `_run_thread_fetch`/`_submit` 已补充 docstring。

**涉及文件**：`workers/6_ethics/run.py`、`workers/7_disease/run.py`

**状态**：✅ 已修复

---

### 2.5 可维护性

#### 编号 5：`_effective_thread_count` 方法重复定义（🟡）

**现状**：已提升到 BaseWorker，5 个 Worker 不再重复定义。

**修改方案**：将此方法提升到 `BaseWorker`，签名改为 `_effective_thread_count(self, thread_count: int | None) -> int`，避免跨 Worker 重复。

**涉及文件**：`common/base_worker.py`、`workers/8_archive`、`workers/9_change_scraper`、`workers/10_change_download`、`workers/11_change_parser`、`workers/12_status_check`

**状态**：✅ 已修复

---

#### 编号 6：thread_count 解析逻辑不一致（🟡）

**现状**：Worker 间 `thread_count` 解析方式不统一：

| Worker | 解析方式 | thread_count 类型 |
|--------|---------|------------------|
| 1_scraper | 无 thread_count | N/A |
| 2_download | `config.getint` 直接取值 | `int` |
| 3_parser ~ 7_disease | 手动解析 `None` 字符串 | `int` |
| 8_archive ~ 12_status_check | 手动解析 `None` 字符串 | `int \| None` |

手动解析 `None` 字符串的代码在 9 个 Worker 中重复出现。

**修改方案**：在 `common/config.py` 中新增 `load_thread_count(config, section, *, allow_none=False)` 工具函数，统一解析逻辑。`allow_none=True` 时返回 `int | None`（供 `8_archive`~`12_status_check` 使用），`allow_none=False` 时返回 `int`（供 `3_parser`~`7_disease` 使用）。

**涉及文件**：`common/config.py`、9 个 Worker

**状态**：❌ 未修复

---

#### 编号 16：constants.py 中 PROJ_NOT_FOUND_MARKERS 未被使用（🟢）

**现状**：`constants.py` 定义了 `PROJ_NOT_FOUND_MARKERS = ("没有找到", "未找到", "不存在", "无此项目")`，但 `12_status_check/run.py` 自定义了 `NOT_FOUND_MARKER = "没有查询到任何符合条件的公开项目。"` 并直接使用，未引用 `PROJ_NOT_FOUND_MARKERS`。

**修改方案**：统一使用 `constants.PROJ_NOT_FOUND_MARKERS`，或将 `NOT_FOUND_MARKER` 迁移到 `constants.py` 并在 `12_status_check` 中导入。

**涉及文件**：`constants.py`、`workers/12_status_check/run.py`

**状态**：❌ 未修复

---

#### 编号 17：utils/browser.py 中 open_batch_tabs 为死代码（🟢）

**现状**：该函数已删除，不存在。

**修改方案**：确认无后续使用计划后删除 `open_batch_tabs`，避免维护负担。

**涉及文件**：`utils/browser.py`

**状态**：✅ 已修复

---

#### 编号 19：NO_DATA_TEXT 等常量未集中到 constants.py（🟢）

**现状**：`9_change_scraper` 在 `run.py` 顶部定义了 `NO_DATA_TEXT`、`VERSION_DATE_PATTERN`；`12_status_check` 定义了 `DELETE_STATUS_EXISTS`、`DELETE_STATUS_NOT_FOUND`、`SEARCH_PROJ_BASE_URL`、`NOT_FOUND_MARKER`。这些常量散落在各 Worker 中，未集中到 `constants.py`。

**修改方案**：将业务常量统一迁移到 `constants.py`，Worker 中通过导入使用。

**涉及文件**：`constants.py`、`workers/9_change_scraper/run.py`、`workers/12_status_check/run.py`

**状态**：❌ 未修复

---

#### 编号 20：BASE_URL 重复定义（🟢）

**现状**：三个文件中的 URL 常量各有不同用途，已统一从 constants.py 导入，不构成重复定义。

**修改方案**：在 `constants.py` 中统一定义 `SEARCH_PROJ_BASE_URL`，各文件导入使用。

**涉及文件**：`constants.py`、`workers/1_scraper/run.py`、`utils/browser.py`、`workers/12_status_check/run.py`

**状态**：✅ 已修复

---

### 2.6 注释规范

#### 编号 2：6_ethics / 7_disease 的 run.py 缺少中文注释（🔴）

**现状**：两个 Worker 的 `_process_range` 方法中已包含大量中文注释（如"起始大于结束，返回空结果""拆包并去除首尾空白""登记号为空记为错误""有伦理委员会名称才写入子表"等）。其余 10 个 Worker 已通过 `# region` 区块和少量行内注释覆盖主要分支，但仍有零散未注释的关键判断。

**修改方案**：优先补齐这两个 Worker 的注释，重点覆盖空值/边界判断、循环体、关键函数调用、异常处理分支、字段拆包。完成后统一巡检其余 10 个 Worker 的零散未注释分支。

**涉及文件**：`workers/6_ethics/run.py`、`workers/7_disease/run.py`

**状态**：✅ 已修复

---

### 2.7 配置

#### 编号 18：config.ini 中 archive_dir 路径含中文（🟢）

**现状**：`archive_dir = D:\中国临床试验注册中心`，路径包含中文字符，可能导致编码问题。

**修改方案**：将归档目录改为纯英文路径，如 `D:\projects\trials\data\ctr_archive`。

**涉及文件**：`config.ini`

**状态**：❌ 未修复

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| 2 | 6_ethics/7_disease 缺少中文注释 | 两个 Worker 的 `_process_range` 已补充大量中文注释 |
| 3 | 函数排序 | 12 个 Worker 统一调整为自顶向下排序 |
| 4 | 6_ethics/7_disease 缺少 docstring | `load_config`、`_execute_steps`、`_run_thread_fetch`、`_submit` 已补充 docstring |
| 5 | `_effective_thread_count` 重复定义 | 提升到 BaseWorker，5 个 Worker 不再重复定义 |
| 11 | ChangeScraperWorker session 过长 | 查询、浏览器操作、写入分离为三个阶段 |
| 12 | ChangeDownloadWorker session 过长 | 同缺陷 11 |
| 13 | StatusCheckWorker session 过长 | 同缺陷 11 |
| 14 | cumulative_exists 累计逻辑错误 | 改为按累计中断，与配置注释一致 |
| 17 | open_batch_tabs 为死代码 | 已删除 |
| 20 | BASE_URL 重复定义 | 统一从 constants.py 导入 |

### 3.2 部分完成 🟡

（无）

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| 1 | 批量写入缺少分批提交 | 6 个 Worker 仍逐条写入，需新增 Repository 批量方法 |
| 6 | thread_count 解析逻辑不一致 | 9 个 Worker 重复解析代码，需抽取公共函数 |
| 8 | ScraperWorker 重复翻页 | 循环内每页导航两次，浪费请求 |
| 9 | ScraperWorker 逐条 insert/update | 每条至少 2 次 DB 操作，需改为批量 upsert |
| 16 | PROJ_NOT_FOUND_MARKERS 未被使用 | 12_status_check 自定义了 NOT_FOUND_MARKER 而未引用常量 |
| 18 | archive_dir 路径含中文 | 可能导致编码问题 |
| 19 | 常量未集中到 constants.py | NO_DATA_TEXT、NOT_FOUND_MARKER 等散落在各 Worker |

### 3.4 暂不实施 ⏸

（无）

---

## 附录

### A. 项目概述

ChiCTR（中国临床试验注册中心）数据采集项目，位于 `trials-spider/apps/chictr`，负责从 [chictr.org.cn](https://www.chictr.org.cn) 采集临床试验注册数据，包括列表抓取、详情下载、HTML 解析、子表拆分、历史版本采集及试验状态检查等完整流程。

### B. 架构概览

项目采用 **BaseWorker 流水线架构**，由 `main.py` 编排 12 个顺序执行的 Worker：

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

### C. Worker 职责

| # | Worker | 职责 | 多线程 | 浏览器 |
|---|--------|------|:---:|:---:|
| 1 | ScraperWorker | 翻页抓取列表表格 | 否 | 是 |
| 2 | DownloadWorker | 下载详情页 HTML | 是(20) | 是 |
| 3 | ParserWorker | 解析详情页 HTML | 是(20) | 否 |
| 4 | InstitutionWorker | 拆解机构信息 | 是(20) | 否 |
| 5 | InvestigatorWorker | 拆解研究者信息 | 是(20) | 否 |
| 6 | EthicsWorker | 拆解伦理委员会信息 | 是(20) | 否 |
| 7 | DiseaseWorker | 拆解目标疾病信息 | 是(20) | 否 |
| 8 | ArchiveWorker | 归档 HTML 文件 | 是(20) | 否 |
| 9 | ChangeScraperWorker | 解析历史版本列表 | 是(10) | 是 |
| 10 | ChangeDownloadWorker | 下载历史版本详情 | 是(10) | 是 |
| 11 | ChangeParserWorker | 解析历史版本详情 | 是(20) | 否 |
| 12 | StatusCheckWorker | 检查试验是否存在 | 是(10) | 是 |

### D. 规范合规性检查总表

| 检查项 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|--------|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| 继承 BaseWorker | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Config dataclass | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 无禁止模式 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| with self.step | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 多线程规范 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 浏览器线程隔离 | ✅ | ✅ | N/A | N/A | N/A | N/A | N/A | N/A | ✅ | ✅ | N/A | ✅ |
| 批量写入分批提交 | ❌ | N/A | ❌ | ❌ | ❌ | ❌ | ❌ | N/A | ❌ | N/A | ❌ | N/A |
| 中文注释 | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ❌ | ❌ | ⚠️ | ⚠️ | ⚠️ | ⚠️ | ⚠️ |
| 私有函数 _ 前缀 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 函数排序自顶向下 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| docstring 完整 | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ |

### E. 与旧方案的主要差异

| 项 | 旧方案 | 本方案（基于实际代码核对） |
|----|--------|--------------------------|
| 批量写入缺陷涉及 Worker 数 | 9 个 | 7 个（`2_download` 已批量更新，`8_archive` 不写库） |
| 中文注释覆盖率 | 全部 ❌ | `6_ethics`/`7_disease` 为 ❌，其余 10 个为 ⚠️ |
| 函数排序 | 全部 ⚠️ | 全部 ✅（已调整为自顶向下） |
| docstring 完整性 | 全部 ⚠️ | 仅 `6_ethics`/`7_disease` 为 ❌，其余已补齐 |
| `cumulative_exists` 逻辑 | 列为中优先级 | 提升为高优先级（语义与配置注释不符） |
| `PROJ_NOT_FOUND_MARKERS` 未使用 | 未识别 | 新增缺陷 16 |
| `open_batch_tabs` 死代码 | 未识别 | 新增缺陷 17 |
| 常量散落与重复定义 | 未识别 | 新增缺陷 19、20 |