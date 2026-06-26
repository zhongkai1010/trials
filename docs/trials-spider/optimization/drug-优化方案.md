# 试验用药品名称清理与标准化 — 优化方案

> 分析范围：`trials-spider/apps/drug/` 下所有关键代码文件
> 分析日期：2026-06-12

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| P1 | 🔴 高 | 批量写入 | Worker 1（CdeDrugWorker）逐条 upsert 无批量 | `workers/1_cde/run.py` | ❌ 未修复 |
| P2 | 🔴 高 | 批量写入 | Worker 2（CdeTrialDrugWorker）逐条 upsert 无批量 | `workers/2_cde_trial/run.py` | ❌ 未修复 |
| P3 | 🔴 高 | 批量写入 | Worker 3（NormalizeNameWorker）逐条 upsert 无批量 | `workers/3_normalize/run.py` | ❌ 未修复 |
| P4 | 🟡 中 | 批量写入 | Worker 4（CnEngMixedCleansingWorker）逐条 upsert 无批量 | `workers/4_cn_eng_mixed_cleansing/run.py` | ✅ 已修复 |
| P5 | 🟡 中 | 批量写入 | Worker 5（CnPureCleansingWorker）逐条 upsert 无批量 | `workers/5_cn_pure_cleansing/run.py` | ❌ 未修复 |
| P6 | 🟡 中 | 批量写入 | Worker 6（EngPureCleansingWorker）逐条 upsert 无批量 | `workers/6_eng_pure_cleansing/run.py` | ❌ 未修复 |
| P7 | 🟡 中 | 批量写入 | Worker 7（NoneLangCleansingWorker）逐条 upsert 无批量 | `workers/7_none_lang_cleansing/run.py` | ❌ 未修复 |
| P8 | 🔴 高 | 异常处理 | Worker 1（CdeDrugWorker）缺少异常处理 | `workers/1_cde/run.py` | ❌ 未修复 |
| P9 | 🔴 高 | 异常处理 | Worker 2（CdeTrialDrugWorker）缺少异常处理 | `workers/2_cde_trial/run.py` | ❌ 未修复 |
| P10 | 🔴 高 | 异常处理 | Worker 3（NormalizeNameWorker）缺少异常处理 | `workers/3_normalize/run.py` | ❌ 未修复 |
| P11 | 🟡 中 | 异常处理 | Worker 4（CnEngMixedCleansingWorker）缺少异常处理 | `workers/4_cn_eng_mixed_cleansing/run.py` | ❌ 未修复 |
| P12 | 🟡 中 | 异常处理 | Worker 5（CnPureCleansingWorker）缺少异常处理 | `workers/5_cn_pure_cleansing/run.py` | ❌ 未修复 |
| P13 | 🟡 中 | 异常处理 | Worker 6（EngPureCleansingWorker）缺少异常处理 | `workers/6_eng_pure_cleansing/run.py` | ❌ 未修复 |
| P14 | 🟡 中 | 异常处理 | Worker 7（NoneLangCleansingWorker）缺少异常处理 | `workers/7_none_lang_cleansing/run.py` | ❌ 未修复 |
| P15 | 🟢 低 | 配置规范 | config.ini 节名不统一 | `config.ini` | ❌ 未修复 |

---

## 二、逐项修改方案

### 2.1 批量写入

#### 编号 P1：Worker 1 逐条 upsert 无批量（🔴 高）

**现状**：`TrialsDrugNameRepository.upsert()` 每次调用都执行 `self._finalize(commit=True)`，即每条记录单独提交。Worker 1 处理 11 张源表，每条记录独立事务，数万次独立 commit。

**修改方案**：在 `_process_range` 中引入分批提交，每 N 条（如 500 条）显式 commit。在 `TrialsDrugNameRepository` 中新增 `upsert_batch` 方法，支持批量提交，单批失败记录日志并跳过。

**涉及文件**：`workers/1_cde/run.py`、`database/repositories/trials_drug_name.py`

**状态**：❌ 未修复

---

#### 编号 P2：Worker 2 逐条 upsert 无批量（🔴 高）

**现状**：同 P1，Worker 2 从 `cde_trial_drug` 表读取数据，一行可产出 0~4 条 upsert 记录，逐条 commit。

**修改方案**：同 P1，在 Worker 2 的 `_process_range` 中收集 upsert 记录，每 500 条批量提交。

**涉及文件**：`workers/2_cde_trial/run.py`

**状态**：❌ 未修复

---

#### 编号 P3：Worker 3 逐条 upsert 无批量（🔴 高）

**现状**：Worker 3 对 `trials_drug_name` 中 `is_manual=0` 的记录调用 `normalize_name` 写入 `clean_name`，再调用 `classify_name` 刷新 `category`。依赖 `session_scope` 自动提交，中途异常全部回滚。

**修改方案**：在 `_process_range` 循环中每 N 条显式 commit，异常时对当前批次逐条回退。

**涉及文件**：`workers/3_normalize/run.py`

**状态**：❌ 未修复

---

#### 编号 P4：Worker 4 逐条 upsert 无批量（🟡 中）

**现状**：Worker 4 按 `category=cn_eng_mixed` 筛选记录，调用 `clean_cn_eng_mixed_name` 清洗。依赖 `session_scope` 自动提交。

**修改方案**：已改为分批提交，每 500 条 commit 一次。

**涉及文件**：`workers/4_cn_eng_mixed_cleansing/run.py`

**状态**：✅ 已修复

---

#### 编号 P5：Worker 5 逐条 upsert 无批量（🟡 中）

**现状**：Worker 5 按 `category=cn_pure` 筛选记录，调用 `clean_cn_pure_name` 清洗（当前仅做 `strip()`，标注 TODO）。依赖 `session_scope` 自动提交。

**修改方案**：在 `_process_range` 循环中引入分批提交，每 N 条（如 500 条）显式 commit，异常时对当前批次逐条回退。

**涉及文件**：`workers/5_cn_pure_cleansing/run.py`

**状态**：❌ 未修复

---

#### 编号 P6：Worker 6 逐条 upsert 无批量（🟡 中）

**现状**：Worker 6 按 `category=eng_pure` 筛选记录，调用 `clean_eng_pure_name` 清洗（当前仅做 `strip()`，标注 TODO）。依赖 `session_scope` 自动提交。

**修改方案**：同 P5。

**涉及文件**：`workers/6_eng_pure_cleansing/run.py`

**状态**：❌ 未修复

---

#### 编号 P7：Worker 7 逐条 upsert 无批量（🟡 中）

**现状**：Worker 7 按 `category=none_lang` 筛选记录，调用 `clean_none_lang_name` 清洗（当前仅做 `strip()`，标注 TODO）。依赖 `session_scope` 自动提交。

**修改方案**：同 P5。

**涉及文件**：`workers/7_none_lang_cleansing/run.py`

**状态**：❌ 未修复

---

### 2.2 异常处理

#### 编号 P8：Worker 1 缺少异常处理（🔴 高）

**现状**：`_process_range` 中每条记录调用 `repo.upsert()`，无 try/except 包裹。单条异常会导致整个线程任务中断。

**修改方案**：在 `_process_range` 循环中对每条记录包裹 try/except，异常时记录日志并跳过该条，继续处理后续记录。

**涉及文件**：`workers/1_cde/run.py`

**状态**：❌ 未修复

---

#### 编号 P9：Worker 2 缺少异常处理（🔴 高）

**现状**：同 P8，`_process_range` 中无 try/except 包裹，单条异常导致线程中断。

**修改方案**：同 P8。

**涉及文件**：`workers/2_cde_trial/run.py`

**状态**：❌ 未修复

---

#### 编号 P10：Worker 3 缺少异常处理（🔴 高）

**现状**：`_process_range` 中 ORM 实体修改后依赖 `session_scope` 退出时统一 commit。如果循环中途异常，整个 session 回滚，已处理的记录全部丢失。

**修改方案**：在循环中每 N 条显式 commit，异常时对当前批次逐条回退。对单条记录包裹 try/except。

**涉及文件**：`workers/3_normalize/run.py`

**状态**：❌ 未修复

---

#### 编号 P11：Worker 4 缺少异常处理（🟡 中）

**现状**：`_process_range` 中对每条记录调用 `_clean_one_entity`，无单条异常捕获。依赖 `session_scope` 统一提交。

**修改方案**：在循环中对每条记录包裹 try/except，异常时记录日志并跳过；每 N 条显式 commit。

**涉及文件**：`workers/4_cn_eng_mixed_cleansing/run.py`

**状态**：❌ 未修复

---

#### 编号 P12：Worker 5 缺少异常处理（🟡 中）

**现状**：同 P11。

**修改方案**：同 P11。

**涉及文件**：`workers/5_cn_pure_cleansing/run.py`

**状态**：❌ 未修复

---

#### 编号 P13：Worker 6 缺少异常处理（🟡 中）

**现状**：同 P11。

**修改方案**：同 P11。

**涉及文件**：`workers/6_eng_pure_cleansing/run.py`

**状态**：❌ 未修复

---

#### 编号 P14：Worker 7 缺少异常处理（🟡 中）

**现状**：同 P11。

**修改方案**：同 P11。

**涉及文件**：`workers/7_none_lang_cleansing/run.py`

**状态**：❌ 未修复

---

### 2.3 配置规范

#### 编号 P15：config.ini 节名不统一（🟢 低）

**现状**：`config.ini` 中各 Worker 节名不一致，部分使用下划线命名，部分使用连字符，与 Worker 目录命名不统一。

**修改方案**：统一 `config.ini` 中所有 Worker 节名为与 Worker 目录一致的命名格式。

**涉及文件**：`config.ini`

**状态**：❌ 未修复

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| P4 | Worker 4 逐条 upsert 无批量 | 已改为分批提交，每 500 条 commit 一次 |

### 3.2 部分完成 🟡

（暂无）

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| P1 | Worker 1 逐条 upsert 无批量 | 待实现分批提交 |
| P2 | Worker 2 逐条 upsert 无批量 | 待实现分批提交 |
| P3 | Worker 3 逐条 upsert 无批量 | 待实现分批提交 |
| P5 | Worker 5 逐条 upsert 无批量 | 待实现分批提交 |
| P6 | Worker 6 逐条 upsert 无批量 | 待实现分批提交 |
| P7 | Worker 7 逐条 upsert 无批量 | 待实现分批提交 |
| P8 | Worker 1 缺少异常处理 | 待添加 try/except |
| P9 | Worker 2 缺少异常处理 | 待添加 try/except |
| P10 | Worker 3 缺少异常处理 | 待添加 try/except + 分批提交 |
| P11 | Worker 4 缺少异常处理 | 待添加 try/except |
| P12 | Worker 5 缺少异常处理 | 待添加 try/except |
| P13 | Worker 6 缺少异常处理 | 待添加 try/except |
| P14 | Worker 7 缺少异常处理 | 待添加 try/except |
| P15 | config.ini 节名不统一 | 待统一命名规范 |

### 3.4 暂不实施 ⏸

（暂无）

---

## 附录

### A.1 项目概述

本项目实现了一条完整的药品名称数据清洗流水线，从多数据源采集原始药品名称，经过规范化、分类清洗、聚合，最终通过 API 匹配正式通用名。整体架构遵循 **采集 → 规范化 → 分类清洗 → 聚合标准表 → API 匹配** 的五阶段流水线模式。

**核心数据表**：

| 表名 | 职责 | 写入 Worker |
|------|------|------------|
| `trials_drug_name` | 原始药品名称汇总，按 `(name, third_party_id, source)` 唯一 | 1_cde、2_cde_trial |
| `trials_drug` | 标准药品表，按 `(name, clean_name)` 唯一，含 aliases | 8_group_merge |

### A.2 架构设计

`main.py` 采用 `run_standard_pipeline` 统一调度，按 `_WORKER_CLASSES` 列表顺序依次执行 9 个 Worker。每个 Worker 通过 `config.ini` 的 `enabled` 字段控制是否执行。

```python
_WORKER_CLASSES = [
    CdeDrugWorker,              # 1. CDE 药品名称收集
    CdeTrialDrugWorker,         # 2. CDE 临床试验药品名称收集
    NormalizeNameWorker,        # 3. 药品名称规范化
    CnEngMixedCleansingWorker,  # 4. 中英混合清洗
    CnPureCleansingWorker,      # 5. 纯中文清洗
    EngPureCleansingWorker,     # 6. 纯英文清洗
    NoneLangCleansingWorker,    # 7. 无语言信息清洗
    GroupMergeWorker,           # 8. 分组聚合标准表
    CnMatchWorker,              # 9. 中文 API 匹配
]
```

### A.3 Worker 职责简述

| Worker | 职责 | 数据流向 |
|--------|------|---------|
| 1_cde | CDE 药品名称收集（11 张源表） | `spider-cde.db` → `trials_drug_name` |
| 2_cde_trial | CDE 临床试验药品名称收集 | `spider-cde-trial.db` → `trials_drug_name` |
| 3_normalize | 药品名称规范化 + 分类 | `trials_drug_name`（同库读写） |
| 4~7 | 按 category 分类清洗 | `trials_drug_name`（同库读写） |
| 8_group_merge | 按 clean_name 分组聚合写入标准表 | `trials_drug_name` → `trials_drug` |
| 9_cn_match | 通过大模型 API 匹配正式通用名 | `trials_drug` + `trials_drug_name` + 外部 API |

### A.4 utils/ 工具模块

| 模块 | 公共函数 | 功能说明 |
|------|---------|---------|
| `name_cn_eng_mixed.py` | `clean_cn_eng_mixed_name` | 中英混合名称清洗 |
| `name_cn_pure.py` | `clean_cn_pure_name` | 纯中文名称清洗 |
| `name_eng_pure.py` | `clean_eng_pure_name` | 纯英文名称清洗 |
| `name_none_lang.py` | `clean_none_lang_name` | 无语言信息名称清洗 |
| `cn_match.py` | `create_cn_match_api_client` / `call_drug_cn_match_api` 等 | API 客户端创建、调用、索引构建、结果回写 |

### A.5 原分析文档中的其他发现

以下为原分析文档中识别但未列入上述优化项的其他问题，供参考：

- **Worker 1/2 重复代码**：`_is_valid_drug_name`、`_str_or_none`、`_join_summary` 三个方法在两个 Worker 中完全相同，建议抽取到 `utils/` 共享模块。
- **缺少 `if`/`for` 单行中文注释**：所有 Worker 的 `_process_range` 和 `_execute_steps` 方法中几乎没有任何单行注释。
- **函数排序不符合"自顶向下"规范**：所有 Worker 的 `run.py` 均需调整方法顺序。
- **Worker 4~8 的 `load_config()` 缺少 docstring**。
- **四个 utils 清洗模块为 TODO 占位**：`name_cn_pure.py`、`name_cn_eng_mixed.py`、`name_eng_pure.py`、`name_none_lang.py` 仅执行 `strip()`。
- **Worker 1 每张源表都重新 `init_db()`**：11 张源表意味着 11 次重复初始化。
- **`is_manual` 语义问题**：本地索引自动匹配不应标记为 `is_manual=1`。
- **Worker 8 单线程全量内存处理**：存在内存和性能风险。
- **Worker 子目录 `__init__.py` 未导出 Worker 和 Config**。
- **Worker 子目录缺少 `main.py` 单独运行入口**。
- **OFFSET 分页在大偏移量时性能下降**。
- **`cn_match.py` 使用 `getattr` 链而非类型化访问**。
- **`TrialDrugRepository.upsert()` 每次调用都执行 `commit=True`**。