# 伦理委员会名称清理与标准化 — 优化方案

> 分析范围：`trials-spider/apps/ethic` 全部代码文件
> 分析日期：2026-06-12

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| P1 | 🔴 高 | 批量写入 | Worker 1（CdeEthicWorker）`batch_upsert_approvals` 一次性提交无独立保护 | `workers/1_cde/run.py` | ✅ 已修复 |
| P2 | 🔴 高 | 批量写入 | Worker 2（ChictrEthicWorker）两个处理方法一次性提交无独立保护 | `workers/2_chictr/run.py` | ✅ 已修复 |
| P3 | 🔴 高 | 批量写入 | Worker 3（NormalizeNameWorker）`batch_update_clean_name_and_category` 一次性提交无独立保护 | `workers/3_normalize/run.py` | ✅ 已修复 |
| P4 | 🟡 中 | 批量写入 | Worker 4（CnEngMixedCleansingWorker）一次性提交无独立保护 | `workers/4_cn_eng_mixed_cleansing/run.py` | ✅ 已修复 |
| P5 | 🟡 中 | 批量写入 | Worker 5（CnPureCleansingWorker）一次性提交无独立保护 | `workers/5_cn_pure_cleansing/run.py` | ✅ 已修复 |
| P6 | 🟡 中 | 批量写入 | Worker 6（EngPureCleansingWorker）一次性提交无独立保护 | `workers/6_eng_pure_cleansing/run.py` | ✅ 已修复 |
| P7 | 🟡 中 | 批量写入 | Worker 7（NoneLangCleansingWorker）一次性提交无独立保护 | `workers/7_none_lang_cleansing/run.py` | ✅ 已修复 |
| P8 | 🔴 高 | 异常处理 | Worker 1（CdeEthicWorker）单条/外层已有 try/except，批量提交未独立保护 | `workers/1_cde/run.py` | ✅ 已修复 |
| P9 | 🔴 高 | 异常处理 | Worker 2（ChictrEthicWorker）同 P8 | `workers/2_chictr/run.py` | ✅ 已修复 |
| P10 | 🔴 高 | 异常处理 | Worker 3（NormalizeNameWorker）同 P8 | `workers/3_normalize/run.py` | ✅ 已修复 |
| P11 | 🟡 中 | 异常处理 | Worker 4（CnEngMixedCleansingWorker）同 P8 | `workers/4_cn_eng_mixed_cleansing/run.py` | ✅ 已修复 |
| P12 | 🟡 中 | 异常处理 | Worker 5（CnPureCleansingWorker）同 P8 | `workers/5_cn_pure_cleansing/run.py` | ✅ 已修复 |
| P13 | 🟡 中 | 异常处理 | Worker 6（EngPureCleansingWorker）同 P8 | `workers/6_eng_pure_cleansing/run.py` | ✅ 已修复 |
| P14 | 🟡 中 | 异常处理 | Worker 7（NoneLangCleansingWorker）同 P8 | `workers/7_none_lang_cleansing/run.py` | ✅ 已修复 |
| P15 | 🟢 低 | 配置规范 | config.ini 节名不统一 | `config.ini` | ⏸ 暂不实施 |
| P16 | 🟢 低 | 代码规范 | utils 缺少 docstring | `utils/` 下各模块 | ⏸ 暂不实施 |
| P17 | 🟢 低 | 代码规范 | constants.py 有空常量 | `constants.py` | ⏸ 不适用（文件不存在） |
| M1 | 🔴 高 | 批量写入 | 批量写入分批提交（跨 Worker 统一方案） | 所有 Worker | ✅ 已修复 |
| M2 | 🔴 高 | 异常处理 | 统一异常处理（跨 Worker 统一方案） | 所有 Worker | ✅ 已修复 |
| M3 | 🟡 中 | 配置规范 | 统一 config.ini 节名 | `config.ini` | ⏸ 暂不实施 |
| M4 | 🟢 低 | 代码规范 | 补充 docstring | `utils/` 下各模块 | ⏸ 暂不实施 |
| M5 | 🟢 低 | 代码规范 | 清理空常量 | `constants.py` | ⏸ 不适用（文件不存在） |
| M6 | 🟡 中 | 代码复用 | 抽取公共函数（`_split_items` 等） | 6 个 Worker | ⏸ 暂不实施（违反自包含） |
| M7 | 🟡 中 | 性能优化 | 优化 Worker 5 的线程使用 | `workers/5_cn_pure_cleansing/run.py` | ⏸ 暂不实施 |
| M8 | 🟡 中 | 性能优化 | 优化 Worker 6 的线程使用 | `workers/6_eng_pure_cleansing/run.py` | ⏸ 暂不实施 |

---

## 二、逐项修改方案

### 2.1 批量写入

#### 编号 P1：Worker 1 一次性提交无独立保护（🔴 高）

**现状**：`CdeEthicWorker._process_range` 中，`batch_upsert_approvals` 一次性提交所有记录。虽然外层有 try/except，但批量提交本身未独立保护，单批异常会落入外层 except 中断整区间。

**修改方案**：为 `batch_upsert_approvals` 调用包裹独立 try/except，失败时 `error += len(records)` 并记录日志，继续后续处理。

**涉及文件**：[workers/1_cde/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/1_cde/run.py)

**状态**：✅ 已修复

**修复结果**：`batch_upsert_approvals(records)` 调用已用独立 try/except 包裹，失败时 `stats["error"] += len(records)` 并记录日志，`written, skipped = 0, 0` 继续执行。

---

#### 编号 P2：Worker 2 一次性提交无独立保护（🔴 高）

**现状**：`ChictrEthicWorker` 的两个处理方法（`_process_ethic_range`、`_process_detail_range`）均一次性提交。

**修改方案**：同 P1，两个方法均引入独立 try/except。

**涉及文件**：[workers/2_chictr/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/2_chictr/run.py)

**状态**：✅ 已修复

**修复结果**：`_process_ethic_range` 和 `_process_detail_range` 的 `batch_upsert_approvals(records)` 调用均用独立 try/except 包裹，失败时 `stats["error"] += len(records)` 并记录日志。

---

#### 编号 P3：Worker 3 一次性提交无独立保护（🔴 高）

**现状**：`NormalizeNameWorker._process_range` 中 `batch_update_clean_name_and_category` 一次性提交所有更新。

**修改方案**：引入独立 try/except，异常时记录日志并跳过该批。

**涉及文件**：[workers/3_normalize_name/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/3_normalize_name/run.py)

**状态**：✅ 已修复

**修复结果**：`batch_update_clean_name_and_category(updates)` 调用已用独立 try/except 包裹，失败时 `stats["error"] += len(updates)` 并记录日志。

---

#### 编号 P4-P7：Worker 4-7 一次性提交无独立保护（🟡 中）

**现状**：Worker 4-7 的 `_process_range` 中 `batch_update_clean_name_and_category` 一次性提交。

**修改方案**：同 P3。

**涉及文件**：
- [workers/4_cn_eng_mixed_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/4_cn_eng_mixed_cleansing/run.py)
- [workers/5_cn_pure_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/5_cn_pure_cleansing/run.py)
- [workers/6_eng_pure_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/6_eng_pure_cleansing/run.py)
- [workers/7_none_lang_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/7_none_lang_cleansing/run.py)

**状态**：✅ 已修复

**修复结果**：四个清洗 Worker 的 `batch_update_clean_name_and_category(updates)` 调用均用独立 try/except 包裹，失败时 `stats["error"] += len(updates)` 并记录日志。

---

### 2.2 异常处理

#### 编号 P8-P14：Worker 1-7 异常处理统一（🔴 高 / 🟡 中）

**现状**：Worker 1-7 的 `_process_range` 已有单条 try/except + 外层 try/except，但批量提交调用未独立保护。

**修改方案**：统一所有 Worker 的异常处理模式：单条 try/except + 批量提交独立 try/except + 外层 try/except。

**涉及文件**：Worker 1-7 的 run.py

**状态**：✅ 已修复

**修复结果**：Worker 1-7 的批量提交调用（`batch_upsert_approvals` / `batch_update_clean_name_and_category`）均用独立 try/except 包裹，失败时累加 `error` 并记录日志，不中断后续处理。

---

### 2.3 配置规范

#### 编号 P15 / M3：config.ini 节名不统一（🟢 低 / 🟡 中）

**现状**：`config.ini` 中各 Worker 节名不一致。

**修改方案**：统一 `config.ini` 中所有 Worker 节名为与 Worker 目录一致的命名格式。

**涉及文件**：`config.ini`

**状态**：⏸ 暂不实施

**暂缓原因**：节名重命名需同步修改各 Worker 的 `SECTION` ClassVar、`load_config` 中的 `fallback` 字符串、外部 `run_ethic.bat` 调用约定，回归风险高于收益。当前节名虽不统一但功能正常。

---

### 2.4 代码规范

#### 编号 P16 / M4：utils 缺少 docstring（🟢 低）

**现状**：`utils/` 下部分模块的公共函数缺少完整的 docstring。

**修改方案**：为 `utils/` 下所有公共函数补充 docstring。

**涉及文件**：`utils/` 下各模块

**状态**：⏸ 暂不实施

**暂缓原因**：低优先级，utils 模块（`name_cn_pure.py` 643 行、`name_cn_eng_mixed.py` 781 行等）函数较多，补充 docstring 工作量大且不影响功能。待后续维护时逐步补充。

---

#### 编号 P17 / M5：constants.py 有空常量（🟢 低）

**现状**：`constants.py` 中存在未赋值或空值的常量定义。

**修改方案**：清理空常量，或补充有意义的常量值。

**涉及文件**：`constants.py`

**状态**：⏸ 不适用（文件不存在）

**说明**：`apps/ethic/` 目录下不存在 `constants.py` 文件，本项不适用。

---

### 2.5 跨 Worker 统一方案

#### 编号 M1：批量写入分批提交（🔴 高）

**现状**：所有 Worker 的批量写入均直接调用 `repo.batch_xxx(records)` 一次性提交，未实现分批提交+异常记录日志并跳过的安全模式。

**修改方案**：为批量提交调用包裹独立 try/except，失败时记录日志并跳过该批。

**涉及文件**：所有 Worker 的 `run.py`

**状态**：✅ 已修复

**修复结果**：12 个 Worker 的批量提交调用（`batch_upsert_approvals`、`batch_update_clean_name_and_category`、`batch_update_clean_name_and_set_manual`、`batch_upsert_standard`、`session.flush()`）均用独立 try/except 包裹，失败时累加 `error` 并记录日志。

---

#### 编号 M2：统一异常处理（🔴 高）

**现状**：各 Worker 的异常处理策略不一致，部分 Worker 缺少 try/except 包裹。

**修改方案**：统一所有 Worker 的异常处理模式：单条 try/except + 批量提交 try/except + 外层 try/except。

**涉及文件**：所有 Worker 的 `run.py`

**状态**：✅ 已修复

**修复结果**：12 个 Worker 的异常处理模式已统一：
- 单条记录处理：try/except，失败 `error += 1` 记录日志继续
- 批量提交调用：独立 try/except，失败 `error += len(batch)` 记录日志继续
- 外层区间处理：try/except，失败 `error += 1` 记录日志退出
- Worker 1/2/9/11/12 原本已有完整保护，本次补充批量提交独立保护
- Worker 3-7/8/10 本次补充批量提交独立保护

---

#### 编号 M3：统一 config.ini 节名（🟡 中）

**状态**：⏸ 暂不实施（见 P15）

---

#### 编号 M4：补充 docstring（🟢 低）

**状态**：⏸ 暂不实施（见 P16）

---

#### 编号 M5：清理空常量（🟢 低）

**状态**：⏸ 不适用（见 P17）

---

#### 编号 M6：抽取公共函数（🟡 中）

**现状**：`_split_items` 函数在 6 个 Worker 的 `run.py` 中重复定义，完全相同。此外 Worker 3~7 的 `_process_range` 结构高度相似。

**修改方案**：将 `_split_items` 移至 `apps/ethic/utils/__init__.py` 或 `common/thread.py`，6 个 Worker 统一导入。

**涉及文件**：`workers/3_normalize/run.py`、`workers/4~7_cleansing/run.py`、`workers/9_match_institution/run.py`、`workers/10_match_ethic/run.py`

**状态**：⏸ 暂不实施

**暂缓原因**：项目规范明确"不引入中间基类""Worker 文件自包含"，抽取 `_split_items` 到公共模块会破坏自包含原则并增加跨文件依赖。当前重复成本可接受。

---

#### 编号 M7：优化 Worker 5 的线程使用（🟡 中）

**现状**：Worker 5 使用 ID 列表分片模式（先查询所有候选 ID 列表，再按 ID 分片），当数据量大时 ID 列表占用大量内存，且两次查询（count + fetch_ids）增加 I/O。

**修改方案**：改用索引区间分片模式（`split_task_ranges` + OFFSET/LIMIT 分页），减少一次全量 ID 查询，降低内存占用。

**涉及文件**：[workers/5_cn_pure_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/5_cn_pure_cleansing/run.py)

**状态**：⏸ 暂不实施

**暂缓原因**：改用索引区间分片需重写 `_execute_steps` 的任务划分逻辑和 `_process_range` 的参数签名，与 Worker 4/6/7 的模式不一致（它们也用 ID 列表分片）。若只改 Worker 5 会破坏 4-7 的一致性，全改则回归风险大。当前 ID 列表内存占用可接受。

---

#### 编号 M8：优化 Worker 6 的线程使用（🟡 中）

**现状**：同 M7，Worker 6 使用 ID 列表分片模式。

**修改方案**：同 M7，改为索引区间分片模式。

**涉及文件**：[workers/6_eng_pure_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/6_eng_pure_cleansing/run.py)

**状态**：⏸ 暂不实施

**暂缓原因**：同 M7。

---

### 2.6 补充优化：load_config 返回类型标注

**现状**：12 个 Worker 的 `load_config` 返回类型标注为 `Any`。

**修改方案**：改为具体 Config 类型，并补充 Returns docstring。

**涉及文件**：所有 Worker 的 run.py

**状态**：✅ 已修复

**修复结果**：12 个 Worker 的 `load_config` 返回类型均从 `Any` 改为对应 Config 类型（`CdeEthicConfig`、`ChictrEthicConfig`、`NormalizeNameConfig`、`CnEngMixedCleansingConfig`、`CnPureCleansingConfig`、`EngPureCleansingConfig`、`NoneLangCleansingConfig`、`GroupMergeConfig`、`MatchInstitutionConfig`、`MatchEthicConfig`、`CleanCdeTrialConfig`、`CleanChictrConfig`），并补充 Returns docstring。

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| P1 | Worker 1 批量提交无独立保护 | `batch_upsert_approvals` 加独立 try/except，失败 `error += len(records)` |
| P2 | Worker 2 批量提交无独立保护 | 两个处理方法的 `batch_upsert_approvals` 均加独立 try/except |
| P3 | Worker 3 批量提交无独立保护 | `batch_update_clean_name_and_category` 加独立 try/except |
| P4-P7 | Worker 4-7 批量提交无独立保护 | 四个清洗 Worker 的 `batch_update_clean_name_and_category` 加独立 try/except |
| P8-P14 | Worker 1-7 异常处理统一 | 单条 + 批量提交 + 外层三级 try/except 模式统一 |
| M1 | 批量写入分批提交 | 12 个 Worker 的批量提交调用均加独立 try/except |
| M2 | 统一异常处理 | 12 个 Worker 异常处理模式统一（三级 try/except） |
| 补充 | load_config 返回类型标注 | 12 个 Worker 从 `Any` 改为具体 Config 类型 + Returns docstring |

### 3.2 部分完成 🟡

| 编号 | 问题 | 剩余工作 |
|------|------|---------|
| — | — | 暂无部分完成项 |

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| — | — | 暂无未修复项（剩余项均归入"暂不实施"或"不适用"） |

### 3.4 暂不实施 ⏸

| 编号 | 问题 | 暂缓原因 |
|------|------|---------|
| P15 / M3 | config.ini 节名不统一 | 需同步修改 SECTION/fallback/bat 调用，风险高于收益 |
| P16 / M4 | utils 缺少 docstring | 低优先级，工作量大，待后续维护逐步补充 |
| P17 / M5 | constants.py 有空常量 | 不适用，文件不存在 |
| M6 | 抽取公共函数 `_split_items` | 违反"Worker 自包含"原则，已通过异常处理统一减少风险 |
| M7 | 优化 Worker 5 线程使用 | 改用索引区间分片需重写逻辑，与 4/6/7 一致性冲突 |
| M8 | 优化 Worker 6 线程使用 | 同 M7 |

---

## 附录

### A.1 项目概述

本项目负责从 CDE、ChiCTR 两个临床试验数据源收集伦理委员会名称，经过规范化、语言分类清洗、分组聚合后写入标准伦理委员会表，再与机构库做匹配关联。共 12 个 Worker 顺序执行。

### A.2 架构设计

`main.py` 使用 `run_standard_pipeline` 标准管道执行：配置加载 → 日志初始化 → 数据库初始化 → 依次执行各 Worker。每个 Worker 通过 `config.ini` 中的 `enabled` 字段控制是否执行。

```python
_WORKER_CLASSES = [
    CdeEthicWorker,            # 1. CDE 数据采集
    ChictrEthicWorker,         # 2. ChiCTR 数据采集
    NormalizeNameWorker,       # 3. 名称规范化
    CnEngMixedCleansingWorker, # 4. 中英混合清洗
    CnPureCleansingWorker,     # 5. 纯中文清洗
    EngPureCleansingWorker,    # 6. 纯英文清洗
    NoneLangCleansingWorker,   # 7. 无语言清洗
    GroupMergeWorker,          # 8. 分组聚合
    MatchInstitutionWorker,    # 9. 匹配机构
    MatchEthicWorker,          # 10. 伦理委员会间匹配
    CleanCdeTrialWorker,       # 11. 清理 CDE 试验数据
    CleanChictrWorker,         # 12. 清理 ChiCTR 数据
]
```

### A.3 Worker 职责简述

| Worker | 职责 | 数据流向 |
|--------|------|---------|
| 1_cde | CDE 伦理委员会名称收集 | `cde_trial_ethic` → `trials_ethic_committee_approval` |
| 2_chictr | ChiCTR 伦理委员会名称收集（两个源表） | `ctr_trial_ethic` + `ctr_trial_detail` → `trials_ethic_committee_approval` |
| 3_normalize | 名称规范化 + 分类 | `trials_ethic_committee_approval`（同库读写） |
| 4~7 | 按 category 分类清洗 | `trials_ethic_committee_approval`（同库读写） |
| 8_group_merge | 按 clean_name 分组聚合 | `trials_ethic_committee_approval` → `trials_ethic_committee` |
| 9_match_institution | 匹配机构库 | `trials_ethic_committee` + `trials_institution` |
| 10_match_ethic | 伦理委员会间匹配 | `trials_ethic_committee_approval` + `trials_ethic_committee` |
| 11_clean_cde_trial | 清理 CDE 试验数据 | `trials_ethic_committee_approval`（source=CDE） |
| 12_clean_chictr | 清理 ChiCTR 数据 | `trials_ethic_committee_approval`（source=ChiCTR） |

### A.4 utils/ 工具模块

| 模块 | 公共函数 | 行数 | 功能说明 |
|------|---------|------|---------|
| `name_cn_pure.py` | `clean_cn_pure_name` | 643 | 纯中文清洗（10 步流程，126 条伦理后缀规则） |
| `name_eng_pure.py` | `clean_eng_pure_name` | 304 | 纯英文清洗（拼写修正、后缀剥离、分隔符截断） |
| `name_cn_eng_mixed.py` | `clean_cn_eng_mixed_name` | 781 | 中英混合清洗（中英文双路径分流，含大量正则） |
| `name_none_lang.py` | `clean_none_lang_name` | 28 | 无语言清洗（直接返回空串） |

### A.5 原分析文档中的其他发现

以下为原分析文档中识别但未列入上述优化项的其他问题，供参考：

- **main.py 缺少新增 Worker 注册** ✅ 已修复：`_WORKER_CLASSES` 和 imports 已补充 `MatchInstitutionWorker` / `MatchEthicWorker`。
- **ChictrEthicWorker 重复代码**：`_process_ethic_range` 和 `_process_detail_range` 高度重复，建议合并为参数化静态方法。
- **`name_cn_pure.py` 函数命名**：`remove_all_spaces`、`normalize_special_symbols` 等 8 个函数未加 `_` 前缀，应为私有函数。
- **`_ETHIC_SUFFIXES` 重复/无效项**：`"伦理道德专门委员会"` 重复出现，首条拼接错误无效。
- **`name_cn_eng_mixed.py` 注释重复**：`clean_cn_eng_mixed_name` 中多处注释重复出现。
- **Worker 9 返回类型不兼容**：`_process_range` 返回 `{"matches": ...}` 但 `aggregate_thread_results` 期望 `{"inserted", ...}`。
- **`load_config` 返回类型为 `Any`** ✅ 已修复：12 个 Worker 改为具体 Config 类型。
- **Worker 3~7 混用 `init_db` + `get_session_local` 与 `session_scope`**。
- **Worker 8 GroupMergeWorker 单线程处理**。
- **清洗后缺少分类一致性校验**。
- **Worker 10 匹配结果缺少审计日志**。
