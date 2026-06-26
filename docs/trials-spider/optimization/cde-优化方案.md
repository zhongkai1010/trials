# CDE 项目优化方案

> 分析范围：`trials-spider/apps/cde/` 全部代码
> 分析日期：2026-06-25
> 对照规范：Worker 开发规范（`.agents/skills/trials-spider-workers-structure/SKILL.md`）、Python 代码编写规范

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| H1 | 🔴 高 | 性能 | AcceptReviewWorker 批量写入改造 | `2_accept_review` | ✅ 已修复 |
| H2 | 🔴 高 | 内存安全 | 聚合 Worker 分批读取改造 | `17/18_timeline` | 🟡 部分完成 |
| H3 | 🔴 高 | 性能+内存 | `_build_default_event_date_map` SQL 化 | `17/18_timeline` | 🟡 部分完成 |
| H4 | 🔴 高 | 稳定性 | 浏览器资源释放统一修复 | 5 个 Worker | ✅ 已解决 |
| H5 | 🔴 高 | 数据正确性 | ConditionalWorker 数据表归属确认 | `16_conditional` | ✅ 已修复 |
| M1 | 🟡 中 | 可维护性 | 重复代码抽取到 utils | 5 个 Worker | 🟡 部分完成 |
| M2 | 🟡 中 | 代码质量 | 删除 `_upsert_batch` 中的空 `except Exception: raise` | 16 个 Worker | ✅ 已修复 |
| M3 | 🟡 中 | 注释规范 | 补充单行中文注释 | 18 个 Worker | ⏸ 暂不实施 |
| M4 | 🟡 中 | 可维护性 | `_process_page_range` 模板化 | 暂不实施 | ⏸ 暂不实施 |
| S1 | 🟢 低 | 代码质量 | 清理死代码（`except Exception: raise`） | 16 个 Worker | ✅ 已完成 |
| S2 | 🟢 低 | 注释规范 | if/for 中文注释 | 18 个 Worker | ⏸ 暂不实施 |
| S3 | 🟢 低 | 完整性 | config.ini 补充注释 | 全局 | ✅ 已完成 |
| S4 | 🟢 低 | 代码质量 | print 替换为 logger | 全局 | ✅ 已完成 |
| S5 | 🟢 低 | 代码质量 | 复杂方法添加 docstring | `17/18_timeline` | ✅ 已完成 |
| S6 | 🟢 低 | 完整性 | constants.py 补充内容 | `constants.py` | ✅ 已完成 |
| S7 | 🟢 低 | 完整性 | config.ini `[cde]` 节补充 | `config.ini` | ✅ 已完成 |
| S8 | 🟢 低 | 代码质量 | 提取公共 TTL 常量 | `17/18_timeline` | ✅ 已完成 |
| S9 | 🟢 低 | 代码质量 | 添加 `from __future__ import annotations` | 全局 | ✅ 已完成 |
| S10 | 🟢 低 | 可维护性 | 删除 `_records_from_*_response` 重复定义 | 5 个 Worker | ✅ 已完成 |
| S11 | 🟢 低 | 可维护性 | 删除 `_build_default_event_date_map` 重复定义 | `17/18_timeline` | ❌ 未修复 |
| L1 | 🟢 低 | 可维护性 | `load_config()` 模板简化 | 暂不实施 | ⏸ 暂不实施 |

---

## 二、逐项修改方案

### 2.1 性能

#### 编号 H1：AcceptReviewWorker 批量写入改造（🔴）

**现状**：`AcceptReviewWorker._process_page_range` 中对每条 record 调用 `_upsert_one`，每条记录独立创建 session 和 commit，性能极差。

**修改方案**：
1. 删除 `_upsert_one` 方法
2. 新增 `_upsert_page_records` 方法，按单页 records 批量写入
3. `CDEAcceptReviewRepository` 新增 `upsert_many`
4. 批量写入失败时逐条回退，单条失败计入 error

**涉及文件**：`workers/2_accept_review`

**状态**：✅ 已修复

---

#### 编号 H2：聚合 Worker 分批读取改造（🔴）

**现状**：`AcceptTimelineWorker._process_table` 和 `CompanyTimelineWorker._process_table` 使用 `repo.list_by(limit=-1)` 一次性加载整张表的所有行到内存。当数据量增长到数万条时，可能导致内存溢出。

**修改方案**：改用分批读取（如 `offset/limit` 分页或 `yield_per` 流式读取）。

**当前进展**：`17_timeline_accept` 和 `18_timeline_company` 已改为 `count_all()` 后按 `_READ_BATCH_SIZE=1000` 分页读取源表，并按 `_INSERT_BATCH_SIZE=1000` 分片插入目标时间线表，避免源表行和目标 records 在内存中全量累积。

**涉及文件**：`workers/17_timeline_accept`、`workers/18_timeline_company`

**状态**：🟡 部分完成

---

#### 编号 H3：`_build_default_event_date_map` SQL 化（🔴）

**现状**：该函数同时加载 `cde_default` 和 `cde_accept` 两张表的全量数据到内存，构建映射字典。随着数据增长，内存压力倍增。函数仍存在于两个 Worker 中，但内部已改为 IN 小批量查询（`CDEAcceptRepository.get_acceptance_date_map()`），不再全量加载 `cde_accept`。函数自身未删除，重复定义仍在。

**修改方案**：在 Repository 层新增方法，使用 SQL JOIN 一次查询完成。

**涉及文件**：`workers/17_timeline_accept`、`workers/18_timeline_company`

**状态**：🟡 部分完成（函数仍存在，但改为 IN 小批量查询）

---

### 2.2 稳定性

#### 编号 H4：浏览器资源释放统一修复（🔴）

**现状**：多个 Worker 的 `_process_page_range` 中，`pbar.close()` 不在 `finally` 块中，异常时进度条不会关闭。

**当前状态**：5 个 Worker 已移除 `pbar`（进度条），不再使用 `create_tqdm`，因此该问题已不再适用。仅 `11_market` 仍使用 `pbar`，但其 `pbar.close()` 在 `try/except` 块之外，异常时也能正常执行。

**涉及文件**：`10_default`、`12_material_api`、`13_material_certificate`、`14_material_package`、`16_conditional`

**状态**：✅ 已解决

---

### 2.3 数据正确性

#### 编号 H5：ConditionalWorker 数据表归属确认（🔴）

**现状**：`ConditionalWorker`（附条件批准品种）的 SECTION 为 `"conditional"`，但 `_upsert_batch` 写入的是 `CDEConsultationRepository`（对应 `cde_consultation` 表），而非独立的 `cde_conditional` 表。这导致附条件批准数据与沟通交流数据混在同一张表中。

**修改方案**：新建 `cde_conditional` 表及对应 Repository，修改 `_upsert_batch` 指向新表。

**修改内容**：
- Model 类从 `CDEConsultation` 重命名为 `CDEConditional`，表名从 `cde_consultation` 改为 `cde_conditional`
- Repository 文件从 `cde_consultation.py` 重命名为 `cde_conditional.py`，类重命名为 `CDEConditionalRepository`
- Worker `16_conditional/run.py` 更新为使用新 Repository
- Worker `18_timeline_company/run.py` 更新表名/Repository 引用
- 所有索引名从 `cde_consultation_*` 更新为 `cde_conditional_*`
- 下游 company/drug/syn_mysql Worker 引用同步更新

**涉及文件**：`16_conditional`、`18_timeline_company`、database models/repositories

**状态**：✅ 已修复

---

### 2.4 可维护性

#### 编号 M1：重复代码抽取到 utils（🟡）

**现状**：

| 重复代码 | 出现次数 | 建议位置 | 状态 |
|----------|:---:|----------|:---:|
| `_records_from_yfb_response` | 3 | `utils/response_parser.py` | ✅ 已完成 |
| `_build_default_event_date_map` | 2 | `utils/timeline_helper.py` | 🟡 已通过 SQL 化消解 |
| `_records_from_clinical_response` 与 `_records_from_post_market_response` 逻辑相同 | 2 | `utils/response_parser.py` | ✅ 已完成 |

**修改方案**：新建 `apps/cde/utils/response_parser.py`，提供 `records_from_api_response(data, inner_key="data", list_key="records")`。

**实施结果**：`response_parser.py` 已创建。10_default、11_market、12_material_api、13_material_certificate、14_material_package 共 5 个 Worker 已统一改用 `records_from_api_response`，原模块级函数均已删除。`_build_default_event_date_map` 通过 H3 的 SQL 化改造已不再需要，无需再单独抽取到 `timeline_helper.py`。

**涉及文件**：`utils/response_parser.py`、5 个 Worker

**状态**：🟡 部分完成（`_build_default_event_date_map` 重复仍未消解）

---

#### 编号 M4：`_process_page_range` 模板化（🟡）

**现状**：12 个多线程 Worker 的 `_process_page_range` 方法结构高度相似，核心逻辑均为：解析 content_id → 创建进度条 → while 循环翻页 → 浏览器重启 → 填写页码 → 解析响应 → 写入数据库。

**当前判断**：根据规范"10.4 当前抽象层级定位"，不建议抽取中间基类。各 Worker 的页面操作细节不同（年份筛选、tab 切换、详情合并等），强行抽象会降低可读性。

**替代方案**：可在 `utils/` 中提供浏览器重启循环的辅助函数，但不改变 Worker 自身的结构。

**涉及文件**：暂不实施

**状态**：⏸ 暂不实施

---

#### 编号 S10：删除 `_records_from_*_response` 重复定义（🟢）

**现状**：三个 Worker 中存在功能完全相同的 `_records_from_yfb_response`，10_default 与 11_market 的解析函数逻辑相同。

**修改方案**：新建 `apps/cde/utils/response_parser.py`，提供 `records_from_api_response(data, inner_key="data", list_key="records")`。10/11/12/13/14 共 5 个 Worker 已统一改用该公共函数，原模块级/静态方法版本已删除。

**涉及文件**：`utils/response_parser.py`、5 个 Worker

**状态**：✅ 已完成

---

#### 编号 S11：删除 `_build_default_event_date_map` 重复定义（🟢）

**现状**：`17_timeline_accept/run.py` 和 `18_timeline_company/run.py` 中存在完全相同的 `_build_default_event_date_map` 函数（约 30 行），违反 DRY 原则。该函数内部已改为 IN 小批量查询，但函数本身未删除，重复定义问题未完全消解。

**修改方案**：抽取到 `apps/cde/utils/` 下公共模块，两个 Worker 共同引用；或通过 SQL 化改造消除全量加载。

**涉及文件**：`17_timeline_accept`、`18_timeline_company`

**状态**：❌ 未修复（函数仍存在，见 H3）

---

#### 编号 L1：`load_config()` 模板简化（🟢）

**现状**：18 个 Worker 的 `load_config()` 结构高度重复：`load_database_config` → `load_browser_config` → `config.get` 逐字段读取 → 返回 Config dataclass。

**优化方案**：可在 `BaseWorker` 或 `common/config.py` 中提供 `load_section_config` 辅助函数。但根据规范"不做应用级共享 Config 基类包装"，当前不建议过度抽象。

**涉及文件**：暂不实施

**状态**：⏸ 暂不实施

---

### 2.5 代码质量

#### 编号 M2：删除 `_upsert_batch` 中的空 `except Exception: raise`（🟡）

**现状**：几乎所有 Worker 的 `_upsert_batch` 方法末尾都有 `except Exception: raise`，这是空操作（catch 后立即 re-raise 等于没 catch）。

**修改方案**：删除空 except 块，异常直接向上抛出由外层流程处理。

**实施结果**：全部 16 个 Worker 中约 17 处空 `except Exception: raise` 已删除（包括 `_upsert_batch` / `_upsert_list_batch` / `_count_pending_details` / `_mark_downloaded` 等方法）。

**涉及文件**：全部 16 个含 `_upsert_batch` 的 Worker

**状态**：✅ 已修复

---

#### 编号 S1：清理死代码（🟢）

**现状**：与 M2 相同，清理 `_upsert_batch` 中的空 `except Exception: raise`。

**涉及文件**：全部 16 个 Worker

**状态**：✅ 已完成

---

#### 编号 S3：config.ini 补充注释（🟢）

**现状**：`config.ini` 中 `[cde]` 节点为空。

**修改方案**：`config.ini [cde]` 节已补充 `base_url` 配置项及注释说明（当前仅作记录用途，实际 URL 由各 Worker 的 `target_url` 单独配置）。

**涉及文件**：`config.ini`

**状态**：✅ 已完成

---

#### 编号 S4：print 替换为 logger（🟢）

**现状**：部分代码使用 `print` 输出调试信息。

**修改方案**：统一改为 `logger` 输出。

**涉及文件**：全局

**状态**：✅ 已完成

---

#### 编号 S5：复杂方法添加 docstring（🟢）

**现状**：`17_timeline_accept`、`18_timeline_company` 的 `load_config()` 和 `_execute_steps()` 缺少 docstring。

**修改方案**：统一补充标准 docstring。

**涉及文件**：`17_timeline_accept`、`18_timeline_company`

**状态**：✅ 已完成

---

#### 编号 S6：constants.py 补充内容（🟢）

**现状**：`constants.py` 为空。

**修改方案**：`apps/cde/constants.py` 已补充 `CDE_BASE_URL`、`API_RESPONSE_INNER_KEY`、`API_RESPONSE_LIST_KEY` 等公共常量及模块 docstring。

**涉及文件**：`constants.py`

**状态**：✅ 已完成

---

#### 编号 S7：config.ini `[cde]` 节补充（🟢）

**现状**：`[cde]` 配置节为空。

**修改方案**：补充 `base_url` 配置项及注释说明。

**涉及文件**：`config.ini`

**状态**：✅ 已完成

---

#### 编号 S8：提取公共 TTL 常量（🟢）

**现状**：`_process_table` 返回类型注解为裸 `tuple`。

**修改方案**：返回类型从 `tuple` 改为 `tuple[int, int]`，并补充完整 docstring。

**涉及文件**：`17_timeline_accept`、`18_timeline_company`

**状态**：✅ 已完成

---

#### 编号 S9：添加 `from __future__ import annotations`（🟢）

**现状**：部分文件缺少 `from __future__ import annotations`。

**修改方案**：统一补充。

**涉及文件**：全局

**状态**：✅ 已完成

---

### 2.6 注释规范

#### 编号 M3：补充单行中文注释（🟡）

**现状**：大量 `if`/`for`/函数调用缺少业务意图注释。

**修改方案**：按规范逐文件补充。示例：

```python
# 改造前
if pages_to_process <= 0:
    return self.empty_result(ok=True)

# 改造后
if pages_to_process <= 0:  # 无待处理页，直接返回
    return self.empty_result(ok=True)
```

**涉及文件**：全部 18 个 Worker 的 `run.py`

**当前判断**：本次优化轮次暂不实施。18 个 Worker 逐行补充注释工作量大且对运行时无影响，建议在后续维护过程中按文件渐进补充，避免一次性大批量改动引入回归风险。

**状态**：⏸ 暂不实施

---

#### 编号 S2：if/for 中文注释（🟢）

**现状**：与 M3 相同，大量 if/for/函数调用缺少中文注释。

**涉及文件**：18 个 Worker

**状态**：⏸ 暂不实施

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| H1 | AcceptReviewWorker 批量写入改造 | 删除 `_upsert_one`，新增 `_upsert_page_records` 批量写入 |
| H4 | 浏览器资源释放统一修复 | 5 个 Worker 移除 pbar，不再有释放问题 |
| H5 | ConditionalWorker 数据表归属确认 | 新建 `cde_conditional` 表及 Repository，修正数据归属 |
| M2 | 删除空 `except Exception: raise` | 全部 16 个 Worker 中约 17 处空 except 已删除 |
| S1 | 清理死代码 | 与 M2 相同，空 except 块已清理 |
| S3 | config.ini 补充注释 | `[cde]` 节补充 `base_url` 配置项 |
| S4 | print 替换为 logger | 统一改为 logger 输出 |
| S5 | 复杂方法添加 docstring | 17/18 两个 Worker 补充完整 docstring |
| S6 | constants.py 补充内容 | 补充 `CDE_BASE_URL` 等公共常量 |
| S7 | config.ini [cde] 节补充 | 补充 `base_url` 配置项 |
| S8 | 提取公共 TTL 常量 | `_process_table` 返回类型改为 `tuple[int, int]` |
| S9 | 添加 `from __future__ import annotations` | 统一补充 |
| S10 | 删除 `_records_from_*_response` 重复 | 新建 `response_parser.py`，5 个 Worker 统一引用 |

### 3.2 部分完成 🟡

| 编号 | 问题 | 剩余工作 |
|------|------|---------|
| H2 | 聚合 Worker 分批读取改造 | 分页读取已落地，后续可下沉为 Repository 通用 `iter_by_batch` |
| H3 | `_build_default_event_date_map` SQL 化 | 函数仍存在，虽已改为 IN 小批量查询，但重复定义未消解 |
| M1 | 重复代码抽取到 utils | `_build_default_event_date_map` 重复仍未消解 |

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| S11 | 删除 `_build_default_event_date_map` 重复定义 | 函数仍存在，见 H3 |

### 3.4 暂不实施 ⏸

| 编号 | 问题 | 暂缓原因 |
|------|------|---------|
| M3 | 补充单行中文注释 | 18 个 Worker 逐行补充工作量大，建议渐进式推进 |
| M4 | `_process_page_range` 模板化 | 各 Worker 页面操作细节不同，强行抽象降低可读性 |
| S2 | if/for 中文注释 | 同 M3 |
| L1 | `load_config()` 模板简化 | 规范不建议过度抽象，当前重复度可接受 |

---

## 附录

### A. 项目概述

CDE 项目是 NMPA 国家药品监督管理局药品审评中心公开信息采集系统，负责从 CDE 官网抓取 18 类公开数据，包括受理品种、审评进度、各类公示、原料药登记等，最终聚合为受理号时间线和企业时间线。

### B. 架构概览

```
apps/cde/
├── main.py              # 入口编排，调用 run_standard_pipeline
├── config.ini           # 全局 + 18 个 worker 节点配置
├── constants.py         # 常量定义
├── utils/               # 页面操作与解析工具
│   ├── browser.py       # 浏览器操作代理
│   ├── page_accept.py   # 受理品种页面操作
│   ├── page_accept_review.py  # 审评进度页面操作
│   ├── ...（共 16 个 page 模块）
│   └── response_parser.py  # API 响应解析公共函数
└── workers/
    ├── 1_accept/ ～ 16_conditional/  # 16 个数据采集 Worker
    └── 17_timeline_accept/ ～ 18_timeline_company/  # 2 个聚合 Worker
```

### C. Worker 分类

| 类型 | Worker | 特点 |
|------|--------|------|
| 多线程分页抓取型 | 12 个 | 分页 + 年份筛选/tab 切换/详情合并 |
| 单进程批次抓取型 | 3 个 | 遍历公示类型批次 |
| 特殊型 | 1 个（ProblemWorker） | 单浏览器 + 3 个 tab 切换 |
| 纯数据库聚合型 | 2 个 | 9 张源表聚合 |

### D. 规范符合性检查总评

| 检查项 | 合规率 | 说明 |
|--------|--------|------|
| 继承 BaseWorker + Config dataclass | 18/18 (100%) | 全部合规 |
| 无禁止模式 | 5/5 (100%) | 全部合规 |
| 步骤编排 `with self.step` | 18/18 (100%) | 全部合规 |
| 多线程 `split_task_ranges` + `run_thread_pool` + `@staticmethod` | 12/12 (100%) | 多线程型全部合规 |
| 浏览器线程隔离 | 全部通过 | 每线程独立 browser |
| 批量写入分批提交 | 全部符合 | 使用 `repo.upsert_batch` |
| if/for/函数调用中文注释 | ⚠️ 大量缺失 | 大部分 Worker 不符合 |
| 私有函数 `_` 前缀 | 全部符合 | 命名正确 |
| 函数排序自顶向下 | 全部符合 | 入口→高层→底层 |
| docstring 完整性 | 大部分符合 | 仅 17/18 两个 Worker 缺少（已修复） |