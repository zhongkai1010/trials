# CDE 项目优化方案

> 分析范围：`trials-spider/apps/cde/` 全部代码
> 分析日期：2026-06-25
> 对照规范：Worker 开发规范（`.agents/skills/trials-spider-workers-structure/SKILL.md`）、Python 代码编写规范

---

## 第一部分：项目全面分析

### 1.1 项目概述

CDE 项目是 NMPA 国家药品监督管理局药品审评中心公开信息采集系统，负责从 CDE 官网抓取 18 类公开数据，包括受理品种、审评进度、各类公示、原料药登记等，最终聚合为受理号时间线和企业时间线。

### 1.2 架构设计

```
apps/cde/
├── main.py              # 入口编排，调用 run_standard_pipeline
├── config.ini           # 全局 + 18 个 worker 节点配置
├── constants.py         # 常量定义（当前为空）
├── utils/               # 页面操作与解析工具
│   ├── browser.py       # 浏览器操作代理（转发 common.browser_sync）
│   ├── page_accept.py   # 受理品种页面操作 + 获取总页数
│   ├── page_accept_review.py  # 审评进度页面操作
│   ├── page_review_new.py     # 新报品种批次抓取
│   ├── page_review_supplement.py  # 补充申请批次抓取
│   ├── page_review_direct.py  # 直接审批批次抓取
│   ├── page_consultation.py   # 沟通交流分页与解析
│   ├── page_priority.py       # 优先审评分页与详情
│   ├── page_breakthrough.py   # 突破性治疗分页与详情
│   ├── page_problem.py        # 共性问题 tab 切换与分页
│   ├── page_default.py        # 默示许可分页
│   ├── page_market.py         # 上市药品分页与详情
│   ├── page_material_api.py   # 原料药登记分页
│   ├── page_material_certificate.py  # 药用辅料分页
│   ├── page_material_package.py      # 药包材分页
│   ├── page_chemical_drug.py   # 化学药品列表+详情+HTML解析
│   └── page_conditional.py     # 附条件批准分页
└── workers/
    ├── __init__.py       # importlib 动态加载 18 个 Worker
    ├── 1_accept/         # 受理品种目录（多线程分页）
    ├── 2_accept_review/  # 审评进度（多线程分页）
    ├── 3_review_new/     # 新报品种公示（单进程批次）
    ├── 4_review_supplement/  # 补充申请公示（单进程批次）
    ├── 5_review_direct/  # 直接审批公示（单进程批次）
    ├── 6_consultation/   # 沟通交流（多线程分页）
    ├── 7_priority/       # 优先审评（多线程列表+详情）
    ├── 8_breakthrough/   # 突破性治疗（多线程列表+详情）
    ├── 9_problem/        # 共性问题（单浏览器 tab 切换）
    ├── 10_default/       # 默示许可（多线程分页）
    ├── 11_market/        # 上市药品（多线程列表+详情补全）
    ├── 12_material_api/  # 原料药登记（多线程分页）
    ├── 13_material_certificate/  # 药用辅料登记（多线程分页）
    ├── 14_material_package/      # 药包材登记（多线程分页）
    ├── 15_chemical_drug/ # 化学药品目录（列表+HTML下载+解析）
    ├── 16_conditional/   # 附条件批准（多线程分页）
    ├── 17_timeline_accept/   # 受理号时间线聚合（纯数据库）
    └── 18_timeline_company/  # 企业时间线聚合（纯数据库）
```

### 1.3 main.py 编排逻辑

- 使用 `run_standard_pipeline(_WORKER_CLASSES, __file__)` 统一编排
- 按 `_WORKER_CLASSES` 列表顺序依次执行 18 个 Worker
- 每个 Worker 通过 `worker_cls.SECTION` 读取 config.ini 对应节点
- `enabled=False` 的 Worker 自动跳过
- 依赖 `import database.models` 注册 ORM 表元数据

### 1.4 config.ini 配置结构

| 节点 | 用途 | 关键字段 |
|------|------|----------|
| `[main]` | 应用名称与前缀 | name, prefix |
| `[log]` | 日志级别、目录、编码 | level, log_dir, encoding |
| `[database]` | SQLite 路径、WAL 模式 | database_path, use_wal_mode |
| `[browser]` | Playwright 浏览器参数 | headless, slow_mo, page_timeout |
| `[cde]` | CDE 公共配置（当前为空） | TODO |
| `[accept]` ~ `[company_timeline]` | 各 Worker 独立配置 | name, enabled, target_url, thread_count, max_pages |

### 1.5 Worker 分类与职责

#### A 类：多线程分页抓取型（12 个）

| Worker | 数据表 | 特点 |
|--------|--------|------|
| AcceptWorker | cde_accept | 年份筛选 + 分页 |
| AcceptReviewWorker | cde_accept_review | 年份筛选 + 切换审评 tab + 分页 |
| ConsultationWorker | cde_communication | 分页 |
| PriorityWorker | cde_priority | 列表 + 详情双击合并 |
| BreakthroughWorker | cde_breakthrough | 列表 + 详情合并 |
| DefaultWorker | cde_default | 分页 |
| MarketWorker | cde_market_drug | 列表 + 详情页补全 + 待下载补全 |
| MaterialApiWorker | cde_material_api | 分页 |
| MaterialCertificateWorker | cde_material_certificate | 切换辅料 tab + 分页 |
| MaterialPackageWorker | cde_material_package | 切换药包材 tab + 分页 |
| ConditionalWorker | cde_conditional | 分页 + list 平铺 |
| ChemicalDrugWorker | cde_chemical_drug | 列表 + HTML 下载 + HTML 解析入库 |

#### B 类：单进程批次抓取型（3 个）

| Worker | 数据表 | 特点 |
|--------|--------|------|
| ReviewNewWorker | cde_review_new | 遍历公示类型批次 |
| ReviewSupplementWorker | cde_review_supplement | 遍历公示类型批次 |
| ReviewDirectWorker | cde_review_direct | 遍历公示类型批次 |

#### C 类：特殊型（1 个）

| Worker | 数据表 | 特点 |
|--------|--------|------|
| ProblemWorker | cde_problem | 单浏览器 + 3 个 tab 切换 |

#### D 类：纯数据库聚合型（2 个）

| Worker | 数据表 | 特点 |
|--------|--------|------|
| AcceptTimelineWorker | cde_timeline_accept | 9 张源表聚合 |
| CompanyTimelineWorker | cde_timeline_company | 9 张源表聚合 + 企业名拆分 |

### 1.6 utils/ 模块功能

| 模块 | 职责 |
|------|------|
| `browser.py` | 转发 `common.browser_sync` 的浏览器创建/关闭/重启函数 |
| `page_accept.py` | URL 解析 content_id、年份下拉操作、分页填写/确认/每页条数、获取总页数 |
| `page_accept_review.py` | 审评进度 tab 切换、获取总页数 |
| `page_review_new.py` | 新报品种批次遍历生成器 |
| `page_review_supplement.py` | 补充申请批次遍历生成器 |
| `page_review_direct.py` | 直接审批批次遍历生成器 |
| `page_consultation.py` | 沟通交流分页操作、JSON 解析（兼容多种响应格式）、获取分页元数据 |
| `page_priority.py` | 优先审评分页操作、详情双击获取、获取分页元数据 |
| `page_breakthrough.py` | 突破性治疗分页操作、详情合并、获取分页元数据 |
| `page_problem.py` | 共性问题 tab 读取/切换、分页操作、响应解析 |
| `page_default.py` | 默示许可分页操作、获取分页元数据 |
| `page_market.py` | 上市药品分页操作、详情页抓取、获取分页元数据 |
| `page_material_api.py` | 原料药分页操作、获取分页元数据 |
| `page_material_certificate.py` | 药用辅料 tab 切换 + 分页操作、获取分页元数据 |
| `page_material_package.py` | 药包材 tab 切换 + 分页操作、获取分页元数据 |
| `page_chemical_drug.py` | 化学药品列表页 JSON 获取、详情页批量打开、HTML 解析 |
| `page_conditional.py` | 附条件批准分页操作、获取分页元数据 |

---

## 第二部分：缺陷与问题识别

### 2.1 规范符合性检查

#### 2.1.1 Worker 继承 BaseWorker 与 Config dataclass

| Worker | 继承 BaseWorker | Config dataclass | 结果 |
|--------|:---:|:---:|:---:|
| 全部 18 个 Worker | ✅ | ✅ | 通过 |

#### 2.1.2 禁止模式检查

| 检查项 | 结果 | 说明 |
|--------|:---:|------|
| `def run()` 兼容入口 | ✅ 无 | 全部使用 `XxxWorker.main()` |
| 独立 `task.py` | ✅ 无 | 全部逻辑在 `run.py` |
| `_Holder` 间接提交 | ✅ 无 | 全部使用 `XxxWorker._process_page_range` |
| 独立 `_load_xxx_config` | ✅ 无 | 全部内联在 `load_config()` |
| `apps/cde/database/` 表 CRUD | ✅ 无 | 全部使用 `database.repositories.*` |

#### 2.1.3 步骤编排 `with self.step(n, desc)`

| Worker | 使用 self.step | 结果 |
|--------|:---:|:---:|
| 全部 18 个 Worker | ✅ | 通过 |

#### 2.1.4 多线程 `split_task_ranges + run_thread_pool + @staticmethod`

| Worker | 使用模式 | 结果 |
|--------|:---:|:---:|
| 多线程型 Worker（12 个） | ✅ `split_task_ranges` + `run_thread_pool` + `@staticmethod` | 通过 |
| 单进程型 Worker（3 个） | 不适用 | — |
| ProblemWorker | 不适用（单浏览器） | — |
| 聚合型 Worker（2 个） | 不适用 | — |

#### 2.1.5 浏览器 Worker 线程隔离

| Worker | 线程隔离 | try/finally 释放 | 结果 |
|--------|:---:|:---:|:---:|
| AcceptWorker | ✅ 每线程独立 browser | ✅ | 通过 |
| AcceptReviewWorker | ✅ | ✅ | 通过 |
| 其余浏览器 Worker | ✅ | ✅ | 通过 |

> 注：5 个 Worker 已移除 `pbar`（进度条），不再有 `pbar.close()` 释放问题。详见 2.2.1。

#### 2.1.6 批量写入分批提交

| Worker | 分批提交 | 结果 |
|--------|:---:|:---:|
| AcceptWorker | ✅ `repo.upsert_batch` | 符合 |
| AcceptReviewWorker | ✅ 单页批量 `_upsert_page_records` | 符合 |
| 其余 Worker | ✅ `repo.upsert_batch` | 符合 |

#### 2.1.7 run.py 中 if/for/函数调用单行中文注释

| Worker | 注释情况 | 结果 |
|--------|:---:|:---:|
| AcceptWorker | ⚠️ 部分有注释 | 不完整 |
| MarketWorker | ✅ 较完整 | 基本符合 |
| 其余 Worker | ⚠️ 大量 if/for/调用缺少注释 | 不符合 |

#### 2.1.8 函数命名：私有函数 `_` 前缀

| 文件 | 问题 | 优先级 |
|------|------|:---:|
| `10_default/run.py` | 模块级 `_records_from_clinical_response` 无 `_` 前缀（实际有，命名正确） | — |
| `11_market/run.py` | 模块级 `_records_from_post_market_response` 无 `_` 前缀（实际有，命名正确） | — |
| `12_material_api/run.py` | 模块级 `_records_from_yfb_response` ✅ 有 `_` 前缀 | — |

#### 2.1.9 函数排序：自顶向下，公共函数在文件最顶部

| 文件 | 问题 | 优先级 |
|------|------|:---:|
| 多个 Worker | `load_config()` 和 `_execute_steps()` 在文件上方，`_upsert_batch` 在下方 | 符合（入口→高层→底层） |
| `10_default/run.py` | `_records_from_clinical_response` 在 Worker 类之后、`if __name__` 之前 | ⚠️ 应在 Worker 类之前 |
| `11_market/run.py` | `_records_from_post_market_response` 在 Worker 类之后 | ⚠️ 同上 |

#### 2.1.10 docstring 完整性

| Worker | load_config | _execute_steps | _process_page_range | _upsert_batch |
|--------|:---:|:---:|:---:|:---:|
| AcceptWorker | ✅ | ✅ | ✅ | ✅ |
| AcceptTimelineWorker | ❌ 缺少 | ❌ 缺少 | — | — |
| CompanyTimelineWorker | ❌ 缺少 | ❌ 缺少 | — | — |
| 其余 Worker | ✅ | ✅ | ✅ | ✅ |

### 2.2 关键缺陷

#### 2.2.1 浏览器资源释放不完整（高优先级）✅ 不再适用

**问题**：多个 Worker 的 `_process_page_range` 中，`pbar.close()` 不在 `finally` 块中，异常时进度条不会关闭。

**涉及 Worker**：DefaultWorker、MaterialApiWorker、MaterialCertificateWorker、MaterialPackageWorker、ConditionalWorker

**当前状态**：上述 5 个 Worker 已移除 `pbar`（进度条），不再使用 `create_tqdm`，因此该问题已不再适用。仅 `11_market` 仍使用 `pbar`，但其 `pbar.close()` 在 `try/except` 块之外，异常时也能正常执行。

#### 2.2.2 AcceptReviewWorker 逐条写入性能问题（高优先级）✅ 已完成

**原问题**：`AcceptReviewWorker._process_page_range` 中对每条 record 调用 `_upsert_one`，每条记录独立创建 session 和 commit，性能极差。

```python
# 原代码（逐条写入）
for rec in records:
    inc, skp = AcceptReviewWorker._upsert_one(cfg, rec, logger)
    inserted += inc
    skipped += skp
```

**修复结果**：已改为单页批量写入；线程内使用 `session_scope(cfg)`，避免反复 `init_db()` 切换全局引擎。

```python
inc, skp, fail = AcceptReviewWorker._upsert_page_records(cfg, records, logger)
inserted += inc
skipped += skp
err += fail
```

#### 2.2.3 `_upsert_batch` 中无意义的 `except Exception: raise`（中优先级）✅ 已完成

**问题**：几乎所有 Worker 的 `_upsert_batch` 方法末尾都有：

```python
except Exception:
    raise
```

这是空操作（catch 后立即 re-raise 等于没 catch），应删除或替换为有意义的错误处理（如记录日志并跳过该批）。

**涉及文件**：全部 16 个含 `_upsert_batch` 的 Worker

**修复结果**：已删除全部 16 个 Worker 中约 17 处空 `except Exception: raise`，统一不再 catch 异常或交由外层流程捕获。

#### 2.2.4 `_build_default_event_date_map` 重复定义（中优先级）🟡 已通过 SQL 化消解

**问题**：`17_timeline_accept/run.py` 和 `18_timeline_company/run.py` 中存在完全相同的 `_build_default_event_date_map` 函数（约 30 行），违反 DRY 原则。

**建议**：抽取到 `apps/cde/utils/` 下公共模块，两个 Worker 共同引用。

**当前进展**：通过 2.2.8 的 SQL 化改造（H3）已删除 `_build_default_event_date_map` 全量加载逻辑，改用 `CDEAcceptRepository.get_acceptance_date_map()` 按 IN 小批量查询。重复定义问题随之消解，无需再单独抽取。

#### 2.2.5 `_records_from_yfb_response` 重复定义（中优先级）✅ 已完成

**问题**：三个 Worker 中存在功能完全相同的 `_records_from_yfb_response`：

| 文件 | 位置 | 形式 |
|------|------|------|
| `12_material_api/run.py` | 模块级函数 | `def _records_from_yfb_response(data)` |
| `13_material_certificate/run.py` | Worker 静态方法 | `@staticmethod def _records_from_yfb_response(data)` |
| `14_material_package/run.py` | Worker 静态方法 | `@staticmethod def _records_from_yfb_response(data)` |

**建议**：抽取到 `apps/cde/utils/` 下公共模块，三个 Worker 统一引用。

**修复结果**：新建 `apps/cde/utils/response_parser.py`，提供 `records_from_api_response(data, inner_key="data", list_key="records")`。10/11/12/13/14 共 5 个 Worker 已统一改用该公共函数，原模块级/静态方法版本已删除。

#### 2.2.6 ConditionalWorker 写入错误的数据表（高优先级）✅ 已修复

**问题**：`ConditionalWorker`（附条件批准品种）的 SECTION 为 `"conditional"`，但 `_upsert_batch` 写入的是 `CDEConsultationRepository`（对应 `cde_consultation` 表），而非独立的 `cde_conditional` 表。这导致附条件批准数据与沟通交流数据混在同一张表中，查询和聚合时难以区分。

**修复方案**：新建 `cde_conditional` 表及对应 Repository，修改 `_upsert_batch` 指向新表。

**修复内容**：
- Model 类从 `CDEConsultation` 重命名为 `CDEConditional`，表名从 `cde_consultation` 改为 `cde_conditional`
- Repository 文件从 `cde_consultation.py` 重命名为 `cde_conditional.py`，类重命名为 `CDEConditionalRepository`
- Worker `16_conditional/run.py` 更新为使用新 Repository
- Worker `18_timeline_company/run.py` 更新表名/Repository 引用
- 所有索引名从 `cde_consultation_*` 更新为 `cde_conditional_*`
- 下游 company/drug/syn_mysql Worker 引用同步更新

#### 2.2.7 聚合 Worker 全量加载内存风险（高优先级）🟡 部分完成

**问题**：`AcceptTimelineWorker._process_table` 和 `CompanyTimelineWorker._process_table` 使用 `repo.list_by(limit=-1)` 一次性加载整张表的所有行到内存。当数据量增长到数万条时，可能导致内存溢出。

**建议**：改用分批读取（如 `offset/limit` 分页或 `yield_per` 流式读取）：

```python
BATCH_SIZE = 1000
offset = 0
while True:
    rows = repo.list_by(limit=BATCH_SIZE, offset=offset)
    if not rows:
        break
    # 处理当前批次
    all_records.extend(process_func(row) for row in rows)
    offset += BATCH_SIZE
```

**当前进展**：`17_timeline_accept` 和 `18_timeline_company` 已改为 `count_all()` 后按 `_READ_BATCH_SIZE=1000` 分页读取源表，并按 `_INSERT_BATCH_SIZE=1000` 分片插入目标时间线表，避免源表行和目标 records 在内存中全量累积。

#### 2.2.8 `_build_default_event_date_map` 全量加载两张表（高优先级）✅ 已完成

**问题**：该函数同时加载 `cde_default` 和 `cde_accept` 两张表的全量数据到内存，构建映射字典。随着数据增长，内存压力倍增。

**建议**：改用 SQL JOIN 或子查询，在数据库层完成映射计算，避免全量加载。

**修复结果**：已在 `CDEAcceptRepository` 增加 `get_acceptance_date_map()`，时间线 Worker 先分页收集 `cde_default.accept_id`，再按 IN 小批量查询 `cde_accept.acceptance_date`，不再全量加载 `cde_accept`。

#### 2.2.9 ProblemWorker 配置了 thread_count 但未使用（低优先级）✅ 已完成

**问题**：`ProblemConfig` 包含 `thread_count` 字段，config.ini 中 `[problem]` 也配置了 `thread_count = 5`，但 `ProblemWorker` 实际是单浏览器顺序处理，未使用多线程。

**建议**：从 `ProblemConfig` 中移除 `thread_count` 字段，或在 config.ini 中添加注释说明该参数不生效。

**修复结果**：已从 `ProblemConfig` dataclass 中移除 `thread_count` 字段，`load_config` 中不再读取该配置项；config.ini `[problem]` 节中保留 `thread_count = 5` 以兼容旧配置，并补充注释说明该参数不生效。

### 2.3 代码风格问题汇总

| 编号 | 问题 | 涉及范围 | 优先级 | 状态 |
|:---:|------|----------|:---:|:---:|
| S1 | `_upsert_batch` 中 `except Exception: raise` 空操作 | 全部 16 个 Worker | 中 | ✅ 已完成 |
| S2 | `if`/`for`/函数调用缺少单行中文注释 | 大部分 Worker 的 `_process_page_range` | 中 | ⏸ 暂不实施（M3） |
| S3 | 模块级辅助函数放在 Worker 类之后 | `10_default`、`11_market`、`12_material_api` | 低 | ✅ 已完成 |
| S4 | `load_config()` 缺少 docstring | `17_timeline_accept`、`18_timeline_company` | 低 | ✅ 已完成 |
| S5 | `_execute_steps()` 缺少 docstring | `17_timeline_accept`、`18_timeline_company` | 低 | ✅ 已完成 |
| S6 | `constants.py` 为空文件 | `constants.py` | 低 | ✅ 已完成 |
| S7 | `config.ini` 中 `[cde]` 节点为空 | `config.ini` | 低 | ✅ 已完成 |
| S8 | `_process_table` 返回类型注解为裸 `tuple` | `17_timeline_accept`、`18_timeline_company` | 低 | ✅ 已完成 |

---

## 第三部分：优化提效建议

### 3.1 高优先级优化

#### 3.1.1 AcceptReviewWorker 批量写入改造 ✅ 已完成

**原现状**：逐条 `_upsert_one`，每条记录独立 init_db + session + commit

**实施结果**：

1. 删除 `_upsert_one` 方法
2. 新增 `_upsert_page_records` 方法，按单页 records 批量写入
3. `CDEAcceptReviewRepository` 新增 `upsert_many`
4. 批量写入失败时逐条回退，单条失败计入 error

```python
# 原代码
for rec in records:
    inc, skp = AcceptReviewWorker._upsert_one(cfg, rec, logger)
    inserted += inc
    skipped += skp

# 现代码
inc, skp, fail = AcceptReviewWorker._upsert_page_records(cfg, records, logger)
inserted += inc
skipped += skp
err += fail
```

**预期收益**：写入性能提升 10-50 倍（取决于单页记录数）

#### 3.1.2 聚合 Worker 分批读取改造 🟡 部分完成

**现状**：`repo.list_by(limit=-1)` 全量加载

**优化方案**：

1. 在 Repository 层新增 `iter_by_batch(batch_size=1000)` 方法，使用 `yield_per` 或 `offset/limit` 分批返回
2. `_process_table` 改为流式处理：每批读取 → 转换 → 累积 → 批量插入

```python
def _process_table(self, cfg, repo_cls, process_func, process_kwargs=None):
    init_db(cfg)
    with get_session_local()() as session:
        repo = repo_cls(session)
        all_records = []
        kwargs = process_kwargs or {}
        for row in repo.iter_by_batch(batch_size=1000):
            records = process_func(row, **kwargs)
            if records:
                all_records.extend(records)
        if all_records:
            session.execute(sa.insert(CDETimelineAccept), all_records)
            with AcceptTimelineWorker._commit_lock:
                session.commit()
        return len(all_records), 0
```

**预期收益**：内存占用从 O(全表) 降至 O(批次大小)

**实施结果**：`AcceptTimelineWorker._process_table` 与 `CompanyTimelineWorker._process_table` 已落地分页读取 + 分批插入；后续若需要可继续把分页读取能力下沉为 Repository 通用 `iter_by_batch`。

#### 3.1.3 `_build_default_event_date_map` SQL 化 ✅ 已完成

**现状**：Python 层加载两张表全量数据，构建映射

**优化方案**：在 Repository 层新增方法，使用 SQL JOIN 一次查询完成：

```python
# 在 CDEDefaultRepository 中
def get_event_date_map(self) -> dict[str, str]:
    """查询 cde_accept 表，为 cde_default 中每个 accept_id 计算 acceptance_date + 60 天。"""
    result = self.session.execute(
        sa.select(
            CDEAccept.accept_id,
            sa.func.date(sa.text("acceptance_date"), text("+60 days"))
        )
        .join(CDEDefault, CDEAccept.accept_id == CDEDefault.accept_id)
    ).fetchall()
    return {row[0]: str(row[1]) for row in result if row[0] and row[1]}
```

**预期收益**：避免全量加载，查询效率提升数倍

**实施结果**：本轮采用 Repository 分批 IN 查询替代全量加载，查询范围限定为 `cde_default` 实际涉及的 accept_id，达到避免 Python 端全表扫描 `cde_accept` 的目标。

#### 3.1.4 浏览器资源释放统一修复 ✅ 已解决

**现状**：5 个 Worker 已移除 `pbar`（进度条），不再需要 `pbar.close()` 释放问题。

**涉及文件**：
- `10_default/run.py`
- `12_material_api/run.py`
- `13_material_certificate/run.py`
- `14_material_package/run.py`
- `16_conditional/run.py`

#### 3.1.5 ConditionalWorker 数据表归属确认 ✅ 已修复

**现状**：写入 `cde_consultation` 表

**已实施修复**：新建 `cde_conditional` Model + Repository，`_upsert_batch` 指向新表。详见 2.2.6。

### 3.2 中优先级优化

#### 3.2.1 重复代码抽取到 utils ✅ 已完成

| 重复代码 | 出现次数 | 建议位置 | 状态 |
|----------|:---:|----------|:---:|
| `_records_from_yfb_response` | 3 | `utils/response_parser.py` | ✅ 已完成 |
| `_build_default_event_date_map` | 2 | `utils/timeline_helper.py` | 🟡 已通过 SQL 化消解 |
| `_records_from_clinical_response`（10_default）与 `_records_from_post_market_response`（11_market）逻辑相同 | 2 | `utils/response_parser.py` | ✅ 已完成 |

**实施方案**：

新建 `apps/cde/utils/response_parser.py`：

```python
def records_from_api_response(data: dict, inner_key: str = "data", list_key: str = "records") -> list[dict]:
    """从 API 响应 JSON 中取出 records 列表。

    Args:
        data: 接口响应 JSON。
        inner_key: 内层 data 的键名。
        list_key: records 列表的键名。

    Returns:
        解析后的 dict 列表。
    """
    inner = data.get(inner_key)
    if not isinstance(inner, dict):
        inner = {}
    raw = inner.get(list_key)
    if not isinstance(raw, list):
        return []
    return [r for r in raw if isinstance(r, dict)]
```

**实施结果**：`response_parser.py` 已创建。10_default、11_market、12_material_api、13_material_certificate、14_material_package 共 5 个 Worker 已统一改用 `records_from_api_response`，原 `_records_from_clinical_response` / `_records_from_post_market_response` / `_records_from_yfb_response` 均已删除。`_build_default_event_date_map` 通过 H3 的 SQL 化改造已不再需要，无需再单独抽取到 `timeline_helper.py`。

#### 3.2.2 删除 `_upsert_batch` 中的空 except ✅ 已完成

**现状**：

```python
except Exception:
    raise
```

**优化方案**：删除空 except 块，或替换为分批提交 + 逐条回退逻辑：

```python
@staticmethod
def _upsert_batch(cfg, records, logger):
    if not records:
        return 0, 0
    init_db(cfg)
    with get_session_local()() as session:
        repo = CDEAcceptRepository(session)
        return repo.upsert_batch(records)
```

**实施结果**：全部 16 个 Worker 中约 17 处空 `except Exception: raise` 已删除（包括 `_upsert_batch` / `_upsert_list_batch` / `_count_pending_details` / `_mark_downloaded` 等方法），异常直接向上抛出由外层流程处理。

#### 3.2.3 补充 run.py 中的单行中文注释 ⏸ 暂不实施

**现状**：大量 `if`/`for`/函数调用缺少业务意图注释

**优化方案**：按规范逐文件补充。示例：

```python
# 改造前
if pages_to_process <= 0:
    return self.empty_result(ok=True)

# 改造后
if pages_to_process <= 0:                        # 无待处理页，直接返回
    return self.empty_result(ok=True)
```

**涉及文件**：全部 18 个 Worker 的 `run.py`

**当前判断**：本次优化轮次暂不实施。18 个 Worker 逐行补充注释工作量大且对运行时无影响，建议在后续维护过程中按文件渐进补充，避免一次性大批量改动引入回归风险。

#### 3.2.4 `_process_page_range` 模板化思考

**现状**：12 个多线程 Worker 的 `_process_page_range` 方法结构高度相似，核心逻辑均为：

1. 解析 content_id
2. 创建 tqdm 进度条
3. `while current_page < end_page` 循环
4. 浏览器重启逻辑
5. 填写页码 → 点击确认 → 解析响应 → 写入数据库
6. 异常处理 + 重启计数

**当前判断**：根据规范"10.4 当前抽象层级定位"，**不建议**抽取中间基类。各 Worker 的页面操作细节不同（年份筛选、tab 切换、详情合并等），强行抽象会降低可读性。

**替代方案**：可在 `utils/` 中提供浏览器重启循环的辅助函数，但不改变 Worker 自身的结构：

```python
def run_browser_page_loop(
    playwright, cfg, target_url, start_page, end_page,
    thread_id, logger, page_handler, *,
    on_browser_init=None, max_restarts=5,
):
    """通用浏览器分页循环，处理重启逻辑。"""
    ...
```

**建议**：暂不实施，待后续验证 3 个版本后再考虑。

### 3.3 低优先级优化

#### 3.3.1 `load_config()` 模板简化

**现状**：18 个 Worker 的 `load_config()` 结构高度重复：

```python
db_cfg = load_database_config(self.config, self.logger)
browser_cfg = load_browser_config(self.config, self.logger)
sec = "xxx"
name = self.config.get(sec, "name", fallback="...")
# ... 逐字段读取
return XxxConfig(**asdict(db_cfg), **asdict(browser_cfg), name=name, ...)
```

**优化方案**：可在 `BaseWorker` 或 `common/config.py` 中提供 `load_section_config` 辅助函数，自动从 config.ini 读取字段并映射到 dataclass。但根据规范"不做应用级共享 Config 基类包装"，当前不建议过度抽象。

#### 3.3.2 `constants.py` 和 `[cde]` 配置节补充 ✅ 已完成

**现状**：`constants.py` 为空，`[cde]` 配置节为空

**优化方案**：
- `constants.py`：补充 CDE 网站公共常量（如 base_url、API 前缀、tab 名称等）
- `[cde]` 配置节：补充 `base_url`、请求间隔等公共参数，减少各 Worker 重复配置

**实施结果**：
- `apps/cde/constants.py` 已补充 `CDE_BASE_URL`、`API_RESPONSE_INNER_KEY`、`API_RESPONSE_LIST_KEY` 等公共常量及模块 docstring。
- `config.ini [cde]` 节已补充 `base_url` 配置项及注释说明（当前仅作记录用途，实际 URL 由各 Worker 的 `target_url` 单独配置）。

#### 3.3.3 函数排序调整 ✅ 已完成

**涉及文件**：`10_default/run.py`、`11_market/run.py`、`12_material_api/run.py`

**优化方案**：将模块级辅助函数（如 `_records_from_clinical_response`）移至 Worker 类定义之前，符合"自顶向下"排序规范——公共函数在文件最顶部，被调用的私有函数按调用顺序依次向下排列。

**实施结果**：通过 M1 重复代码抽取到 `utils/response_parser.py` 后，10/11/12 三个 Worker 的模块级 `_records_from_clinical_response` / `_records_from_post_market_response` / `_records_from_yfb_response` 已删除，函数排序问题自然消解。

#### 3.3.4 类型注解完善 ✅ 已完成

**涉及文件**：`17_timeline_accept/run.py`、`18_timeline_company/run.py`

**优化方案**：
- `_process_table` 返回类型从 `tuple` 改为 `tuple[int, int]`
- `_process_accept` 等方法补充参数类型注解

**实施结果**：17/18 两个 Worker 的 `_process_table` 返回类型已改为 `tuple[int, int]`，并补充完整 docstring。

#### 3.3.5 `ChemicalDrugWorker._process_list_range` 降序处理说明 ✅ 已完成

**现状**：该 Worker 的列表抓取采用降序（从最后一页向前），并通过 `LIST_CUMULATIVE_SKIP_EXIT_THRESHOLD = 10` 提前退出。

**说明**：这是一个有意的设计——新数据在后面的页，降序抓取可尽早遇到已存在记录并提前退出，避免重复抓取。建议在 docstring 中补充说明此设计意图。

**实施结果**：`15_chemical_drug/run.py` 的 `_process_list_range` 方法 docstring 已补充降序处理的设计意图说明。

---

## 附录：优化项优先级总表

| 编号 | 优化项 | 优先级 | 类型 | 影响范围 | 状态 |
|:---:|--------|:---:|------|----------|:---:|
| H1 | AcceptReviewWorker 批量写入改造 | 高 | 性能 | 2_accept_review | ✅ 已完成 |
| H2 | 聚合 Worker 分批读取改造 | 高 | 内存安全 | 17/18_timeline | 🟡 部分完成 |
| H3 | `_build_default_event_date_map` SQL 化 | 高 | 性能+内存 | 17/18_timeline | ✅ 已完成 |
| H4 | 浏览器资源释放统一修复 | 高 | 稳定性 | 5 个 Worker | ✅ 已解决 |
| H5 | ConditionalWorker 数据表归属确认 | 高 | 数据正确性 | 16_conditional | ✅ 已修复 |
| M1 | 重复代码抽取到 utils | 中 | 可维护性 | 5 个 Worker | ✅ 已完成 |
| M2 | 删除空 except 块 | 中 | 代码质量 | 16 个 Worker | ✅ 已完成 |
| M3 | 补充单行中文注释 | 中 | 规范符合 | 18 个 Worker | ⏸ 暂不实施 |
| M4 | `_process_page_range` 模板化 | 中 | 可维护性 | 暂不实施 | ⏸ 暂不实施 |
| L1 | `load_config()` 模板简化 | 低 | 可维护性 | 暂不实施 | ⏸ 暂不实施 |
| L2 | `constants.py` 和 `[cde]` 补充 | 低 | 完整性 | 全局 | ✅ 已完成 |
| L3 | 函数排序调整 | 低 | 规范符合 | 3 个 Worker | ✅ 已完成 |
| L4 | 类型注解完善 | 低 | 代码质量 | 2 个 Worker | ✅ 已完成 |
| L5 | 降序处理设计意图说明 | 低 | 可读性 | 15_chemical_drug | ✅ 已完成 |
