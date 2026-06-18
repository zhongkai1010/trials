# 研究者信息清理与映射 — 优化方案

> 分析范围：`trials-spider/apps/investigator` 全部代码
> 分析日期：2026-06-12

---

## 第一部分：项目全面分析

### 1.1 项目整体架构

本项目负责从多个外部数据源（CFDI、CDE、CTR）采集研究者信息，经标准化、分类、清洗、匹配等 11 个步骤，写入 `trials_investigator_project` / `trials_investigator` 表，供下游使用。

**核心数据流：**

```
外部数据源 → 1_standard(标准研究者) → 2_cde_trial(CDE同步) → 3_ctr(CTR同步)
→ 4_institution_name(机构字段回填) → 5_normalize_name(名称规范化)
→ 6/7/8/9_分类清洗(中英混合/纯中文/纯英文/无语言)
→ 10_classify(重分类) → 11_cn_match(中文匹配)
```

### 1.2 main.py 编排逻辑

[main.py](file:///d:/projects/trials/trials-spider/apps/investigator/main.py) 通过 `run_standard_pipeline` 依次执行 11 个 Worker，每个 Worker 继承 `BaseWorker`，按 `_WORKER_CLASSES` 列表顺序执行。编排简洁，仅做导入和列表声明，无额外逻辑。

### 1.3 config.ini 配置结构

| 节点 | 用途 | 关键配置 |
|------|------|----------|
| `[main]` | 应用名与前缀 | `name`、`prefix` |
| `[log]` | 日志级别/路径/编码 | `level`、`log_dir`、`encoding` |
| `[database]` | 主库 SQLite 路径 | `database_path`、`use_wal_mode`、`busy_timeout_ms` |
| `[investigator]` | 外部数据库路径 | `cde_trial_db_path`、`cfdi_db_path`、`ctr_db_path` |
| `[standard]` ~ `[cn_match]` | 各 Worker 专属配置 | `enabled`、`thread_count`、`log_filename` 等 |

### 1.4 各 Worker 职责与处理流程

#### 1_standard — 标准研究者信息基础数据

- **职责**：从 CFDI 库按分组拉取研究者，匹配标准机构库后 upsert 到 `trials_investigator`
- **流程**：加载配置 → 查询标准机构基础数据 → 统计 CFDI 分组总数 → 按线程划分区间 → 多线程处理并 upsert → 汇总
- **多线程**：`split_task_ranges` + `run_thread_pool`，每线程独立 `session_scope` 读写
- **数据流**：CFDI 库（读）+ 机构库（读）→ 主库 `trials_investigator`（写）

#### 2_cde_trial — CDE 研究者同步

- **职责**：将 CDE 登记平台的研究者数据同步到 `trials_investigator_project`
- **流程**：加载配置 → 统计可处理记录 → 按 id 范围拆分 → 多线程按 id 窗口批量同步 → 汇总
- **多线程**：id-range 分区 + `_READ_BATCH_SIZE=1000` 窗口读取 + `batch_upsert`
- **数据流**：CDE 库（读）→ 主库 `trials_investigator_project`（写）

#### 3_ctr — CTR 研究者同步

- **职责**：将 CTR 平台的研究者数据同步到 `trials_investigator_project`
- **流程**：与 2_cde_trial 结构几乎一致，仅源表和字段映射不同
- **数据流**：CTR 库（读）→ 主库 `trials_investigator_project`（写）

#### 4_institution_name — 机构名称规范化

- **职责**：根据机构名称库回填研究者记录的 `institution_clean_name` 和行政区划字段
- **流程**：加载配置 → 统计记录 → 按 id 范围拆分 → 多线程按 id 窗口处理 → 汇总
- **数据流**：主库 `trials_investigator_project`（读写）+ 机构库（只读）

#### 5_normalize_name — 研究者名称规范化

- **职责**：对非手动记录计算 `clean_name`（繁简/全半角/噪声词）和 `category`
- **流程**：加载配置 → 统计非手动记录 → 按 id 范围拆分 → 多线程按 id 窗口处理 → 汇总
- **数据流**：主库 `trials_investigator_project`（读写）

#### 6_cn_eng_mixed_cleansing — 中英混合研究者名称清洗

- **职责**：对 `category=cn_eng_mixed` 的记录清洗 `clean_name`，按新结果刷新 `category`
- **流程**：加载配置 → 按分类统计候选 → 获取 id 边界 → id-window 多线程小批清洗写库 → 汇总
- **特点**：多线程执行，每线程独立按 id keyset 分批读取，不再全量加载到内存

#### 7_cn_pure_cleansing — 纯中文研究者名称清洗

- **职责**：对 `category=cn_pure` 的记录清洗 `clean_name`，刷新 `category`
- **流程**：加载配置 → 按 category 统计 → 全量加载到内存 → 按索引切片多线程清洗 → 汇总
- **多线程**：内存行切片 + `_run_thread_on_rows` 通用调度

#### 8_eng_pure_cleansing — 纯英文研究者名称清洗

- **职责**：对 `category=eng_pure` 的记录清洗 `clean_name`，刷新 `category`
- **流程**：与 6 结构一致，按 id-window 多线程小批清洗写库

#### 9_none_lang_cleansing — 无语言研究者名称清洗

- **职责**：对 `category=none_lang` 的记录将 `clean_name` 统一写为空串
- **流程**：与 6/8 结构一致，按 id-window 多线程小批清洗写库

#### 10_classify — 研究者名称分类

- **职责**：对全量记录按 `clean_name` 重新计算 `category`
- **流程**：加载配置 → 统计全量记录 → 按 id 范围拆分 → 多线程按 id 窗口处理 → 汇总

#### 11_cn_match — 中文研究者名称匹配

- **职责**：通过 SQL JOIN 将命中标准研究者二元键的记录标记为 `is_manual=1`
- **流程**：加载配置 → 统计标准研究者 → 确保索引 → SQL 批量匹配 → 汇总
- **特点**：纯 SQL 批量操作，无逐条处理

### 1.5 utils/ 工具模块功能

| 模块 | 对外函数 | 功能 |
|------|----------|------|
| `name.py` | `remove_trial_institution_terms`、`normalize_name` | 基础规范化：繁简转换、全半角、噪声词移除 |
| `name_cn_eng_mixed.py` | `clean_cn_eng_mixed_name` | 中英混合名称清洗：中文路径/英文路径分流 |
| `name_cn_pure.py` | `clean_cn_pure_name`、`strip_cn_pure_name`、`split_cn_pure_name` | 纯中文名称清洗：去括号/去描述/取首个/拆分 |
| `name_eng_pure.py` | `clean_eng_pure_name` | 纯英文名称清洗：去头衔/去机构/去占位 |
| `name_none_lang.py` | `clean_none_lang_name` | 无语言名称清洗：统一返回空串 |
| `name_normalize.py` | `normalize_name_row` | 规范化单行：计算 clean_name + category |
| `standard_institutions.py` | `find_sync_payload_for_institution_name` | 标准机构行精确匹配查找 |

---

## 第二部分：缺陷与问题识别

### 2.1 Worker 规范合规性检查

#### 2.1.1 BaseWorker 继承与 Config dataclass ✅

所有 11 个 Worker 均正确继承 `BaseWorker`，均有对应 `@dataclass` Config 类继承 `DatabaseConfig`。

#### 2.1.2 禁止模式检查

| 检查项 | 结果 | 说明 |
|--------|------|------|
| `def run()` 兼容入口 | ✅ 无 | 所有 Worker 均通过 `XxxWorker.main()` 入口 |
| 独立 `task.py` | ✅ 无 | 多线程逻辑均在 `run.py` 的 `@staticmethod` 中 |
| `_Holder` 间接提交 | ✅ 无 | 均使用 `XxxWorker._process_range` 直接提交 |
| 独立 `_load_xxx_config` | ✅ 无 | 配置加载均在 `load_config()` 内联 |
| `apps/*/database/` 表 CRUD | ✅ 无 | 均使用 `database.repositories.*` |

#### 2.1.3 步骤编排 `with self.step(n, desc)` ✅

所有 Worker 的 `_execute_steps` 均使用 `with self.step(n, "描述")` 编排步骤。

#### 2.1.4 多线程模式

| Worker | `split_task_ranges` | `run_thread_pool` | `@staticmethod` | 合规 |
|--------|---------------------|-------------------|-----------------|------|
| 1_standard | ✅ | ✅ | ✅ `_process_range` | ✅ |
| 2_cde_trial | ✅ | ✅ | ✅ `_process_range` + `_build_target_records` | ✅ |
| 3_ctr | ✅ | ✅ | ✅ `_process_range` + `_build_target_records` | ✅ |
| 4_institution_name | ✅ | ✅ | ✅ `_process_range` | ✅ |
| 5_normalize_name | ✅ | ✅ | ✅ `_process_range` | ✅ |
| 6_cn_eng_mixed_cleansing | ✅ id-window | ✅ `_run_thread_on_id_ranges` | ✅ `_process_id_range` | ✅ |
| 7_cn_pure_cleansing | ✅ | ✅ | ✅ `_task_clean_name` | ✅ |
| 8_eng_pure_cleansing | ✅ id-window | ✅ `_run_thread_on_id_ranges` | ✅ `_process_id_range` | ✅ |
| 9_none_lang_cleansing | ✅ id-window | ✅ `_run_thread_on_id_ranges` | ✅ `_process_id_range` | ✅ |
| 10_classify | ✅ | ✅ | ✅ `_process_range` | ✅ |
| 11_cn_match | N/A（SQL批量） | N/A | N/A | ✅ |

#### 2.1.5 浏览器线程隔离

本项目无浏览器 Worker，不适用。

#### 2.1.6 批量写入安全

| Worker | 分批提交 | 逐条回退 | 问题 |
|--------|----------|----------|------|
| 1_standard | 🟡 `commit=False` 统一提交 | 🟡 savepoint 单条隔离 | 已减少逐条 commit；batch_upsert API 待补 |
| 2_cde_trial | ✅ `_READ_BATCH_SIZE=1000` | ❌ 批量失败直接计 error | 无逐条回退 |
| 3_ctr | ✅ `_READ_BATCH_SIZE=1000` | ❌ 同上 | 无逐条回退 |
| 4_institution_name | ✅ `_BATCH_SIZE=1000` | ❌ 逐条异常计 error 但无回退写 | 部分符合 |
| 5_normalize_name | ✅ `_BATCH_SIZE=1000` | ❌ 同上 | 部分符合 |
| 6/8/9_cleansing | ❌ 单 session 逐条 | ❌ 单条失败计 error | 无分批提交 |
| 7_cn_pure_cleansing | ❌ 单 session 逐条 | ❌ 同上 | 无分批提交 |
| 10_classify | ✅ `_BATCH_SIZE=1000` | ❌ 同上 | 部分符合 |
| 11_cn_match | ✅ SQL 批量 | N/A | 纯 SQL 操作 |

#### 2.1.7 中文注释检查

| Worker | `if`/`for`/函数调用单行中文注释 | 问题 |
|--------|-------------------------------|------|
| 1_standard | ⚠️ 部分有 | `_process_range` 内部分 if/for 缺注释 |
| 2_cde_trial | ⚠️ 部分有 | `_process_range` 内关键 if 缺注释 |
| 3_ctr | ⚠️ 部分有 | 同上 |
| 4_institution_name | ⚠️ 部分有 | `_process_range` 内 if 判断缺注释 |
| 5_normalize_name | ❌ 较少 | `_process_range` 内几乎无单行注释 |
| 6_cn_eng_mixed_cleansing | ⚠️ 部分有 | `_process_rows` 内部分 if 有注释 |
| 7_cn_pure_cleansing | ⚠️ 部分有 | `_task_clean_name` 内部分 if 有注释 |
| 8_eng_pure_cleansing | ⚠️ 部分有 | `_process_rows` 内部分 if 有注释 |
| 9_none_lang_cleansing | ⚠️ 部分有 | 同上 |
| 10_classify | ❌ 几乎无 | `_process_range` 内 if/for 均无中文注释 |
| 11_cn_match | ⚠️ 部分有 | 步骤较少，基本合规 |

**典型问题示例**（10_classify）：

```python
# ❌ 缺少中文注释
if int(getattr(row, "is_manual") or 0) == 1:
    stats["skipped"] += 1
    continue
clean_name = str(getattr(row, "clean_name") or "").strip()
new_category = classify_name(clean_name)
```

应改为：

```python
if int(getattr(row, "is_manual") or 0) == 1:  # 人工记录不参与自动分类
    stats["skipped"] += 1
    continue
clean_name = str(getattr(row, "clean_name") or "").strip()  # 取清洗后名称用于分类
new_category = classify_name(clean_name)  # 重新计算语言分类
```

#### 2.1.8 函数命名规范

| 问题 | Worker | 位置 | 说明 |
|------|--------|------|------|
| ✅ 合规 | 全部 | — | 私有函数均以 `_` 开头，公共函数无 `_` 前缀 |

#### 2.1.9 函数排序规范（自底向上，公共函数在文件最底部）

| Worker | 排序合规 | 问题 |
|--------|----------|------|
| 1_standard | ⚠️ 部分 | `load_config` 在 `_execute_steps` 之前，不符合"高层函数在下" |
| 2_cde_trial | ✅ | `_build_target_records` → `_process_range` → `_run_thread_fetch` → `_execute_steps` → `load_config` |
| 3_ctr | ✅ | 同上 |
| 4_institution_name | ✅ | `_build_task_ranges` → `_process_range` → `_run_thread_fetch` → `_execute_steps` → `load_config` |
| 5_normalize_name | ✅ | `_process_range` → `_run_thread_fetch` → `_execute_steps` → `load_config` |
| 6_cn_eng_mixed_cleansing | ✅ | `_process_rows` → `_execute_steps` → `load_config` |
| 7_cn_pure_cleansing | ⚠️ 部分 | `_slice_stats` → `_task_clean_name` → `_run_thread_on_rows` → `_execute_steps` → `load_config`；`_slice_stats` 被调用但位于 `_task_clean_name` 之前，合规 |
| 8_eng_pure_cleansing | ✅ | `_process_rows` → `_execute_steps` → `load_config` |
| 9_none_lang_cleansing | ✅ | 同上 |
| 10_classify | ✅ | `_process_range` → `_run_thread_fetch` → `_execute_steps` → `load_config` |
| 11_cn_match | ✅ | 无静态辅助方法，仅 `load_config` + `_execute_steps` |

**1_standard 排序问题**：`load_config`（高层）出现在 `_execute_steps`（更高层）之前，但 `_execute_steps` 调用了 `load_config_safe()`（基类方法），实际调用链中 `load_config` 是被基类间接调用的底层方法。严格按"被调用者在上方"原则，当前排序可接受。

#### 2.1.10 docstring 完整性

| Worker | docstring 完整性 | 问题 |
|--------|-----------------|------|
| 1_standard | ✅ | 各方法均有完整 docstring + Args + Returns |
| 2_cde_trial | ⚠️ | `_build_target_records` 缺 Args/Returns |
| 3_ctr | ⚠️ | 同上 |
| 4_institution_name | ✅ | 各方法均有 docstring |
| 5_normalize_name | ⚠️ | `_process_range` docstring 过于简略，缺 Args/Returns |
| 6_cn_eng_mixed_cleansing | ✅ | 有 docstring |
| 7_cn_pure_cleansing | ✅ | 完整 |
| 8_eng_pure_cleansing | ✅ | 有 docstring |
| 9_none_lang_cleansing | ✅ | 有 docstring |
| 10_classify | ❌ | docstring 全英文，不符合中文注释规范 |
| 11_cn_match | ✅ | 完整 |

### 2.2 代码缺陷与潜在问题

#### 🔴 P0：10_classify 全英文注释

[10_classify/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/10_classify/run.py) 整个文件使用英文 docstring 和日志，违反项目"默认中文"规范：

```python
# ❌ 当前
"""Classify investigator names in trials_investigator_project."""
"""Refresh category for investigator name rows."""
"""Load [classify] config."""
"""Run classification by id-window batches instead of OFFSET pages."""
self.logger.info("  task name: {}", name)
self.logger.info("  thread_count: {}", max(1, thread_count))
```

#### 🔴 P0：6/8/9_cleansing 串行处理性能瓶颈 ✅ 已修复

6_cn_eng_mixed、8_eng_pure、9_none_lang_cleansing 三个 Worker 采用串行逐条处理模式，数据量大时效率低。其中 8_eng_pure 约 23 万条记录全量加载到内存后串行处理，是明显的性能瓶颈。

**修复结果**：三个 Worker 已改为 `count_candidates` + `get_candidate_id_bounds` 统计边界，使用 `split_task_ranges(..., start_index=min_id)` 切 id 段，并在线程内通过 `fetch_candidate_entities_id_window` keyset 小批读取处理。

#### 🔴 P0：1_standard 逐条 upsert 性能问题 🟡 部分完成

[1_standard/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/1_standard/run.py) 的 `_process_range` 原先对每条记录单独调用 `investigators_repo.upsert()`，没有使用批量写入，在大量数据时 SQLite 写锁竞争严重。

**当前进展**：已改为 `write_session.begin_nested()` + `investigators_repo.upsert(..., commit=False)`，线程结束时由 `session_scope(cfg)` 统一提交，减少逐条 commit；单条失败只回滚 savepoint，不影响同线程其他记录。尚未新增 `TrialInvestigatorRepository.batch_upsert`。

#### 🟡 P1：2_cde_trial / 3_ctr 批量写入无逐条回退

[CdeTrialWorker._process_range](file:///d:/projects/trials/trials-spider/apps/investigator/workers/2_cde_trial/run.py#L151) 和 [CtrWorker._process_range](file:///d:/projects/trials/trials-spider/apps/investigator/workers/3_ctr/run.py#L151) 中，`batch_upsert` 失败时直接将整批记录计入 `error`，没有逐条回退重试，可能导致仅因 1 条脏数据而丢失整批（最多 1000 条）有效记录。

```python
# ❌ 当前：批量失败直接丢弃整批
except Exception as exc:
    stats["error"] += len(records)
    logger.exception(...)
```

#### 🟡 P1：6/8/9_cleansing 全量加载到内存 ✅ 已修复

[6_cn_eng_mixed_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/6_cn_eng_mixed_cleansing/run.py#L63)、[8_eng_pure_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/8_eng_pure_cleansing/run.py#L63)、[9_none_lang_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/9_none_lang_cleansing/run.py#L62) 使用 `fetch_all_by_category` 一次性加载全量数据到内存。当数据量增长时（如 eng_pure 23 万条），内存占用可能成为问题。

**修复结果**：三者均已移除 `fetch_all_by_category()` 主流程，改为线程内按 id-window 小批读取候选实体。

#### 🟡 P1：7_cn_pure_cleansing 全量加载 + 内存切片

[7_cn_pure_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/7_cn_pure_cleansing/run.py#L98) 先全量加载到内存，再按索引切片分配给各线程。与 id-window 分页模式相比，内存占用更高且无法应对数据量持续增长。

#### 🟡 P1：4_institution_name 使用 `init_db` + `get_session_local`

[4_institution_name/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/4_institution_name/run.py#L70) 在步骤 2 中使用了 `init_db(cfg)` + `get_session_local()()` 模式，而其他 Worker（如 2_cde_trial、3_ctr）统一使用 `session_scope(cfg)` 模式。`init_db` 会修改全局引擎状态，在多 Worker 串行执行时可能产生副作用。

同样的问题存在于 [5_normalize_name/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/5_normalize_name/run.py#L65)。

#### 🟡 P1：5_normalize_name 进度条总量使用 id 跨度而非真实记录数

[5_normalize_name/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/5_normalize_name/run.py#L132) 中 `pbar` 的 `total` 使用 `end_id - start_id + 1`（id 跨度），但 id 可能存在空洞，导致进度条不准确。2_cde_trial 和 3_ctr 已通过 `_build_task_ranges` 解决了此问题。

#### 🟡 P1：10_classify 进度条总量同样使用 id 跨度

[10_classify/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/10_classify/run.py#L131) 同样存在进度条总量不准确的问题。

#### 🟢 P2：`find_sync_payload_for_institution_name` 线性查找性能

[standard_institutions.py](file:///d:/projects/trials/trials-spider/apps/investigator/utils/standard_institutions.py#L8) 中 `find_sync_payload_for_institution_name` 对 `inst_rows` 做线性遍历精确匹配，时间复杂度 O(n)。当标准机构行数量较大时（通常数千到数万条），在 1_standard 的每条 CFDI 记录处理时都遍历一次，性能较差。

#### 🟢 P2：6/8/9_cleansing `_process_rows` 结构高度重复

三个清洗 Worker 的 `_process_rows` 方法结构几乎一致（初始化 stats → 创建 pbar → 逐条处理 → 异常处理 → 关闭 pbar），仅清洗函数和部分判断逻辑不同。虽然按规范"不引入中间基类"，但可通过提取公共辅助函数减少重复。

#### 🟢 P2：2_cde_trial 与 3_ctr 代码高度相似

[CdeTrialWorker](file:///d:/projects/trials/trials-spider/apps/investigator/workers/2_cde_trial/run.py) 和 [CtrWorker](file:///d:/projects/trials/trials-spider/apps/investigator/workers/3_ctr/run.py) 的整体结构、`_execute_steps`、`_run_thread_fetch`、`_build_task_ranges`、`_process_range` 几乎完全相同，仅源表 Repository 和字段映射不同。当前保持独立是正确的（符合"Worker 自包含"原则），但可考虑提取公共辅助函数。

#### 🟢 P2：`_CATEGORY_*` 常量分散定义

各清洗 Worker 分别定义了 `_CATEGORY_CN_ENG_MIXED`、`_CATEGORY_CN_PURE`、`_CATEGORY_ENG_PURE`、`_CATEGORY_NONE_LANG` 等模块级常量，可统一到 `constants.py` 中管理。

---

## 第三部分：优化提效建议

### 3.1 🔴 高优先级优化

#### 3.1.1 10_classify 中文化

**问题**：全英文 docstring 和日志，违反项目规范，且与同项目其他 Worker 风格不一致。

**方案**：

```python
# 修改前
"""Classify investigator names in trials_investigator_project."""
class ClassifyWorker(BaseWorker):
    """Refresh category for investigator name rows."""
    SECTION: ClassVar[str] = "classify"
    def load_config(self) -> Any:
        """Load [classify] config."""
        ...
        self.logger.info("  task name: {}", name)
        self.logger.info("  thread_count: {}", max(1, thread_count))

# 修改后
"""研究者名称分类 run 模块."""
class ClassifyWorker(BaseWorker):
    """研究者名称分类 Worker。"""
    SECTION: ClassVar[str] = "classify"
    def load_config(self) -> Any:
        """加载 [classify] 配置。"""
        ...
        self.logger.info("  任务名称: {}", name)
        self.logger.info("  线程数: {}", max(1, thread_count))
```

同时为 `_process_range` 内的 `if`/`for` 补充中文单行注释。

#### 3.1.2 6/8/9_cleansing 改造为 id-window 多线程模式 ✅ 已完成

**问题**：串行处理 + 全量加载，性能瓶颈明显。

**实施结果**：`6_cn_eng_mixed_cleansing`、`8_eng_pure_cleansing`、`9_none_lang_cleansing` 已增加 `thread_count`、`batch_size` 配置，按 id 范围多线程处理，每个线程使用 keyset 分批读取并批量提交。

**方案**：参照 5_normalize_name / 10_classify 的 id-window 分页模式改造：

```python
# 改造后的 _execute_steps 示例（以 8_eng_pure_cleansing 为例）
def _execute_steps(self) -> dict[str, Any]:
    """按 id 窗口批量清洗 eng_pure 记录的 clean_name 并刷新 category。"""
    with self.step(1, "加载配置和初始化"):
        cfg = self.load_config_safe()
        database_path = self.require_str(cfg.database_path, "database_path")

    with self.step(2, "统计 eng_pure 记录"):
        with session_scope(cfg) as session:
            repo = TrialsInvestigatorNameRepository(session)
            total_rows = repo.count_by_category(category="eng_pure")
            id_bounds = repo.get_category_id_bounds(category="eng_pure")
        if total_rows <= 0 or id_bounds is None:
            return self.empty_result(ok=True)

    with self.step(3, "拆分 id 范围"):
        min_id, max_id = id_bounds
        task_ranges = self.split_task_ranges(
            max_id - min_id + 1, cfg.thread_count, start_index=min_id
        )

    with self.step(4, "多线程按 id 窗口清洗"):
        results = self._run_thread_fetch(cfg, task_ranges)

    with self.step(5, "汇总结果", end_division=False):
        agg = self.aggregate_thread_results(results)
        total = agg["inserted"] + agg["skipped"] + agg["error"]

    return self.make_result(total, agg["inserted"], agg["skipped"], agg["error"])
```

**前提条件**：需在 `TrialsInvestigatorNameRepository` 中新增 `get_category_id_bounds(category)` 和 `fetch_category_entities_id_window(category, min_id, max_id, after_id, limit)` 方法。

**预期收益**：
- 内存占用从 O(n) 降至 O(batch_size × thread_count)
- 多线程并行，8 线程下理论提速 4-6 倍
- 进度条更准确

#### 3.1.3 1_standard 改用批量 upsert 🟡 部分完成

**原问题**：逐条 upsert 导致 SQLite 写锁竞争严重。

**当前实现**：已使用 `commit=False` + savepoint + 外层 `session_scope` 统一提交，解决每条独立 commit 的主要性能问题；后续仍可继续补 `batch_upsert` API，把 Python 侧逐条 upsert 合并为 Repository 批量方法。

**方案**：参照 2_cde_trial 的模式，先收集批量记录再调用 `batch_upsert`：

```python
@staticmethod
def _process_range(start_idx, end_idx, thread_id, cfg, standard_institution_rows, logger, ...):
    stats = {"inserted": 0, "skipped": 0, "error": 0}
    # ... 读取 CFDI 分组记录 ...
    batch_records = []
    for row in rows or []:
        # ... 构建 upsert 记录 ...
        batch_records.append(record)

    # 分批写入，每批 500 条
    batch_size = 500
    for i in range(0, len(batch_records), batch_size):
        batch = batch_records[i:i + batch_size]
        try:
            with session_scope(cfg) as write_session:
                repo = TrialInvestigatorRepository(write_session)
                result = repo.batch_upsert(batch)
                stats["inserted"] += result["inserted"] + result["updated"]
                stats["skipped"] += result["skipped"]
        except Exception as exc:
            # 逐条回退
            for record in batch:
                try:
                    with session_scope(cfg) as write_session:
                        repo = TrialInvestigatorRepository(write_session)
                        r = repo.upsert(**record)
                        if r in ("inserted", "updated"):
                            stats["inserted"] += 1
                        else:
                            stats["skipped"] += 1
                except Exception:
                    stats["error"] += 1
                    logger.exception(...)
```

**前提条件**：需在 `TrialInvestigatorRepository` 中新增 `batch_upsert` 方法。

**预期收益**：写入性能提升 5-10 倍。

### 3.2 🟡 中优先级优化

#### 3.2.1 2_cde_trial / 3_ctr 批量写入增加逐条回退

**方案**：在 `_process_range` 的批量写入异常处理中增加逐条回退逻辑：

```python
try:
    if records:
        with session_scope(cfg) as write_session:
            names_repo = TrialsInvestigatorNameRepository(write_session)
            result = names_repo.batch_upsert(records)
        stats["inserted"] += result["inserted"] + result["updated"]
        stats["skipped"] += result["skipped"]
except Exception as exc:
    # 批量失败，回退逐条重试
    logger.warning("  批量写入失败，回退逐条重试: start_id={}", start_id)
    for record in records:
        try:
            with session_scope(cfg) as write_session:
                names_repo = TrialsInvestigatorNameRepository(write_session)
                result = names_repo.batch_upsert([record])
                stats["inserted"] += result["inserted"] + result["updated"]
                stats["skipped"] += result["skipped"]
        except Exception as inner_exc:
            stats["error"] += 1
            logger.exception("  单条写入失败: {}", inner_exc)
```

#### 3.2.2 4_institution_name / 5_normalize_name 统一使用 session_scope

**方案**：将 `init_db(cfg)` + `get_session_local()()` 替换为 `session_scope(cfg)` 模式，与其他 Worker 保持一致：

```python
# 修改前
init_db(cfg)
with get_session_local()() as session:
    repo = TrialsInvestigatorNameRepository(session)
    total_rows = repo.count_all_names()

# 修改后
with session_scope(cfg) as session:
    repo = TrialsInvestigatorNameRepository(session)
    total_rows = repo.count_all_names()
```

#### 3.2.3 5_normalize_name / 10_classify 进度条总量修正

**方案**：参照 2_cde_trial 的 `_build_task_ranges` 模式，为每个 id 区间统计真实记录数：

```python
@staticmethod
def _build_task_ranges(cfg, id_ranges):
    """为每个 id 区间统计真实记录数。"""
    task_ranges = []
    with session_scope(cfg) as session:
        repo = TrialsInvestigatorNameRepository(session)
        for start_id, end_id in id_ranges:
            range_total = repo.count_non_manual_id_range(start_id, end_id)
            if range_total > 0:
                task_ranges.append((start_id, end_id, range_total))
    return task_ranges
```

需在 Repository 中新增对应的 `count_non_manual_id_range` 方法。

#### 3.2.4 7_cn_pure_cleansing 改造为 id-window 模式

**方案**：与 3.1.2 类似，将全量加载 + 内存切片改为 id-window 分页模式。当前 `fetch_all_by_category` 全量加载后按索引切片分配给线程，改为按 id 范围分页后各线程独立读取。

需在 Repository 中新增 `get_category_id_bounds(category)` 和 `fetch_category_entities_id_window(category, ...)` 方法。

### 3.3 🟢 低优先级优化

#### 3.3.1 `find_sync_payload_for_institution_name` 改用字典查找

**方案**：在 1_standard 的步骤 2 查询标准机构数据后，构建以 `name` 为 key 的字典，将查找复杂度从 O(n) 降至 O(1)：

```python
# 在 _execute_steps 步骤2后构建索引
inst_index = {}
for r in base_rows:
    name = str(r.get("name") or "").strip()
    if name:
        inst_index[name] = r

# 在 _process_range 中使用
sync_payload = _find_sync_payload(inst_index, institution_name)
```

```python
# standard_institutions.py
def _find_sync_payload(
    inst_index: dict[str, dict[str, Any]],
    institution_name: str,
) -> dict[str, str | None] | None:
    """在标准机构索引中查找与 institution_name 完全相等的 name。"""
    needle = (institution_name or "").strip()
    if not needle:
        return None
    r = inst_index.get(needle)
    if r is None:
        return None
    clean_name = str(r.get("clean_name") or "").strip()
    return {
        "institution_clean_name": clean_name or needle or None,
        "country": str(r.get("country") or "").strip() or None,
        "province": str(r.get("province") or "").strip() or None,
        "city": str(r.get("city") or "").strip() or None,
        "district": str(r.get("district") or "").strip() or None,
        "address": str(r.get("address") or "").strip() or None,
    }
```

**预期收益**：1_standard 整体性能提升显著（查找从 O(n×m) 降至 O(m)）。

#### 3.3.2 提取清洗 Worker 公共处理函数

**方案**：在 `utils/` 下新增 `cleansing_common.py`，提取 6/7/8/9 四个清洗 Worker 共用的逐条处理逻辑：

```python
def process_cleansing_rows(
    cfg: DatabaseConfig,
    rows: list[dict[str, Any]],
    logger: Logger,
    *,
    clean_fn: Callable[[str], str],
    worker_name: str = "",
    step_label: str = "",
) -> dict[str, int]:
    """通用清洗逐条处理：对 rows 逐条调用 clean_fn，比较新旧值后写库。"""
    ...
```

各 Worker 的 `_process_rows` / `_task_clean_name` 改为调用此函数，仅传入不同的 `clean_fn`。

#### 3.3.3 统一 `_CATEGORY_*` 常量到 constants.py

**方案**：

```python
# constants.py
CATEGORY_CN_ENG_MIXED = "cn_eng_mixed"
CATEGORY_CN_PURE = "cn_pure"
CATEGORY_ENG_PURE = "eng_pure"
CATEGORY_NONE_LANG = "none_lang"
```

各 Worker 改为 `from constants import CATEGORY_CN_PURE` 等。

#### 3.3.4 6/8/9_cleansing 步骤 3 的预规范化可合并 ✅ 已完成

6_cn_eng_mixed_cleansing 和 8_eng_pure_cleansing 原步骤 3 对 `clean_name` 做预规范化（`normalize_name`），但步骤 4 的清洗函数内部也会做归一化。当前已取消独立全量预规范化步骤，将 `normalize_name` 合并到线程内 id-window 小批处理流程中，避免额外全量遍历。

---

## 附录：问题汇总表

| 编号 | 优先级 | 类别 | Worker/模块 | 问题 | 建议 |
|------|--------|------|-------------|------|------|
| 1 | 🔴高 | 规范 | 10_classify | 全英文 docstring 和日志 | 统一改为中文 |
| 2 | 🔴高 | 性能 | 6/8/9_cleansing | 串行处理 + 全量加载 ✅ 已修复 | 已改为 id-window 多线程 |
| 3 | 🔴高 | 性能 | 1_standard | 逐条 upsert 🟡 部分完成 | 已统一提交 + savepoint 隔离；batch_upsert 待补 |
| 4 | 🟡中 | 安全 | 2_cde_trial / 3_ctr | 批量写入无逐条回退 | 增加逐条回退逻辑 |
| 5 | 🟡中 | 内存 | 6/8/9_cleansing | 全量加载到内存 ✅ 已修复 | 已配合 #2 改为分页 |
| 6 | 🟡中 | 内存 | 7_cn_pure_cleansing | 全量加载 + 内存切片 | 改为 id-window 模式 |
| 7 | 🟡中 | 一致性 | 4_institution_name / 5_normalize_name | 使用 init_db + get_session_local | 统一为 session_scope |
| 8 | 🟡中 | 体验 | 5_normalize_name / 10_classify | 进度条总量使用 id 跨度 | 改为真实记录数 |
| 9 | 🟡中 | 规范 | 多个 Worker | if/for 缺少单行中文注释 | 补充业务意图注释 |
| 10 | 🟡中 | 规范 | 2_cde_trial / 3_ctr | `_build_target_records` docstring 不完整 | 补充 Args/Returns |
| 11 | 🟢低 | 性能 | standard_institutions | 线性查找 O(n) | 改用字典索引 O(1) |
| 12 | 🟢低 | 复用 | 6/7/8/9_cleansing | `_process_rows` 结构重复 | 提取公共辅助函数 |
| 13 | 🟢低 | 复用 | 2_cde_trial / 3_ctr | 整体结构高度相似 | 可提取公共辅助函数 |
| 14 | 🟢低 | 维护 | 多个 Worker | `_CATEGORY_*` 常量分散 | 统一到 constants.py |
| 15 | 🟢低 | 冗余 | 6/8_cleansing | 步骤 3 预规范化与清洗函数内部归一重复 | 评估合并 |
