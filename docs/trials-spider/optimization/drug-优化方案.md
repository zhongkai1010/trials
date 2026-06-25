# 试验用药品名称清理与标准化 — 优化方案

> 分析范围：`trials-spider/apps/drug/` 下所有关键代码文件
> 分析日期：2026-06-12

---

## 第一部分：项目全面分析

### 1.1 整体处理逻辑与架构设计

本项目实现了一条完整的药品名称数据清洗流水线，从多数据源采集原始药品名称，经过规范化、分类清洗、聚合，最终通过 API 匹配正式通用名。整体架构遵循 **采集 → 规范化 → 分类清洗 → 聚合标准表 → API 匹配** 的五阶段流水线模式。

```
┌─────────────┐    ┌─────────────┐    ┌──────────────┐
│ 1_cde       │    │ 2_cde_trial │    │              │
│ (CDE药品)   │    │ (CDE临床试验)│    │              │
└──────┬──────┘    └──────┬──────┘    │              │
       │                  │           │              │
       ▼                  ▼           │              │
  trials_drug_name (原始名称表)       │              │
       │                             │              │
       ▼                             │              │
┌──────────────┐                     │              │
│ 3_normalize  │ 规范化 clean_name   │              │
└──────┬───────┘                     │              │
       │                             │              │
       ├─► 4_cn_eng_mixed_cleansing  │              │
       ├─► 5_cn_pure_cleansing       │ 分类清洗     │
       ├─► 6_eng_pure_cleansing      │              │
       └─► 7_none_lang_cleansing     │              │
       │                             │              │
       ▼                             │              │
┌──────────────┐                     │              │
│ 8_group_merge│ 聚合写入标准表      │              │
└──────┬───────┘                     │              │
       │                             │              │
       ▼                             ▼              │
  trials_drug (标准药品表) ──────────►│              │
       │                                            │
       ▼                                            │
┌──────────────┐                                    │
│ 9_cn_match  │ ◄── API 匹配正式通用名             │
└──────────────┘
```

**核心数据表**：

| 表名               | 职责                                                       | 写入 Worker        |
| ------------------ | ---------------------------------------------------------- | ------------------ |
| `trials_drug_name` | 原始药品名称汇总，按 `(name, third_party_id, source)` 唯一 | 1_cde、2_cde_trial |
| `trials_drug`      | 标准药品表，按 `(name, clean_name)` 唯一，含 aliases       | 8_group_merge      |

### 1.2 main.py 编排逻辑

[main.py](file:///d:/projects/trials/trials-spider/apps/drug/main.py) 采用 `run_standard_pipeline` 统一调度，按 `_WORKER_CLASSES` 列表顺序依次执行 9 个 Worker。每个 Worker 通过 `config.ini` 的 `enabled` 字段控制是否执行。

```python
_WORKER_CLASSES = [
    CdeDrugWorker,           # 1. CDE 药品名称收集
    CdeTrialDrugWorker,      # 2. CDE 临床试验药品名称收集
    NormalizeNameWorker,     # 3. 药品名称规范化
    CnEngMixedCleansingWorker,  # 4. 中英混合清洗
    CnPureCleansingWorker,   # 5. 纯中文清洗
    EngPureCleansingWorker,  # 6. 纯英文清洗
    NoneLangCleansingWorker, # 7. 无语言信息清洗
    GroupMergeWorker,        # 8. 分组聚合标准表
    CnMatchWorker,           # 9. 中文 API 匹配
]
```

### 1.3 config.ini 配置结构

配置文件分为公共节和 Worker 专属节：

| 节名                              | 用途                                             |
| --------------------------------- | ------------------------------------------------ |
| `[main]`                          | 应用名称与前缀                                   |
| `[log]`                           | 日志级别、目录、编码等                           |
| `[database]`                      | 主库路径、WAL 模式、超时                         |
| `[cde]` / `[cde_trial]`           | 源库路径 + 线程数                                |
| `[normalize_name]` ~ `[cn_match]` | 各 Worker 独立配置（线程数、噪声词、API 密钥等） |

每个 Worker 节标配 `name`、`enabled`、`log_filename`，按需增加 `thread_count`、`cde_db_path`、`noise_keywords`、`api_key` 等字段。

### 1.4 各 Worker 职责与处理流程

#### Worker 1：CdeDrugWorker（CDE 药品名称收集）

- **职责**：从 `spider-cde.db` 的 11 张 CDE 业务表按药品维度写入 `trials_drug_name`
- **流程**：加载配置 → 逐表同步（每表一步）→ 汇总
- **数据流向**：`spider-cde.db`（只读）→ `trials-spider-drug.db`
- **多线程**：按 ID 区间分片，每线程独立读源库 + 写目标库
- **特殊逻辑**：`cde_default` 表需预计算默示许可事件日期（acceptance_date + 60 天）
- **源表映射**：每张表有独立的 `_build_xxx_records` 静态方法，将 ORM 行转为 upsert 记录

#### Worker 2：CdeTrialDrugWorker（CDE 临床试验药品名称收集）

- **职责**：从 `spider-cde-trial.db` 的 `cde_trial_drug` 表（关联 `cde_trial` 主表）写入 `trials_drug_name`
- **流程**：加载配置 → 统计总数 → 划分区间 → 多线程处理 → 汇总
- **数据流向**：`spider-cde-trial.db`（只读）→ `trials-spider-drug.db`
- **特殊逻辑**：一行 `cde_trial_drug` 可产出 0~4 条 upsert 记录（drug_name、generic_name_cn、generic_name_en、product_name 四字段去重）

#### Worker 3：NormalizeNameWorker（药品名称规范化）

- **职责**：对 `trials_drug_name` 中 `is_manual=0` 的记录调用 `normalize_name` 写入 `clean_name`，再调用 `classify_name` 刷新 `category`
- **流程**：加载配置 → 统计非手动记录总数 → 划分区间 → 多线程处理 → 汇总
- **数据流向**：`trials-spider-drug.db` → `trials-spider-drug.db`（同库读写）

#### Worker 4~7：分类清洗 Worker（中英混合 / 纯中文 / 纯英文 / 无语言信息）

- **职责**：按 `category` 筛选记录，调用对应的 `utils` 清洗函数处理 `clean_name`
- **流程**：加载配置 → 按 category 统计候选数 → 划分区间 → 多线程处理 → 汇总
- **数据流向**：`trials-spider-drug.db`（同库读写）
- **清洗模式**：ORM 实体修改（`setattr`），依赖 `session_scope` 自动提交

#### Worker 8：GroupMergeWorker（分组聚合标准表）

- **职责**：按 `clean_name` 分组聚合，写入 `trials_drug`，并回写 `aliases`
- **流程**：加载配置 → 拉取所有候选记录 → 内存分组 → 逐组 upsert → 汇总
- **数据流向**：`trials_drug_name` → `trials_drug`
- **单线程**：无 `thread_count` 配置，全量内存分组后逐条写入

#### Worker 9：CnMatchWorker（药品中文匹配）

- **职责**：通过第三方大模型 API 匹配正式药品通用名
- **流程**：加载配置 → 预加载标准药品索引 → 创建 API 客户端 → 统计候选数 → 划分区间 → 多线程处理 → 汇总
- **数据流向**：`trials_drug`（只读索引）+ `trials_drug_name`（读写）+ 外部 API
- **匹配策略**：先查本地 `standard_index`，命中则直接回写；未命中则调用 API

### 1.5 utils/ 工具模块功能

| 模块                   | 公共函数                                                                                                                     | 功能说明                                 | 当前状态  |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- | --------- |
| `name_cn_eng_mixed.py` | `clean_cn_eng_mixed_name`                                                                                                    | 中英混合名称清洗                         | ✅ 已实现 |
| `name_cn_pure.py`      | `clean_cn_pure_name`                                                                                                         | 纯中文名称清洗                           | ✅ 已实现 |
| `name_eng_pure.py`     | `clean_eng_pure_name`                                                                                                        | 纯英文名称清洗                           | ✅ 已实现 |
| `name_none_lang.py`    | `clean_none_lang_name`                                                                                                       | 无语言信息名称清洗                       | ✅ 已实现 |
| `cn_match.py`          | `create_cn_match_api_client` / `call_drug_cn_match_api` / `build_standard_index_for_cn_match` / `apply_drug_cn_match_result` | API 客户端创建、调用、索引构建、结果回写 | ✅ 已实现 |

---

## 第二部分：缺陷与问题识别

### 2.1 规范合规性检查总表

| 检查项                                                    | Worker 1 | Worker 2 | Worker 3 | Worker 4~7 | Worker 8 | Worker 9 |
| --------------------------------------------------------- | -------- | -------- | -------- | ---------- | -------- | -------- |
| 继承 BaseWorker                                           | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| Config dataclass                                          | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| 禁止 `def run()`                                          | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| 禁止 `task.py`                                            | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| 禁止 `_Holder`                                            | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| 禁止独立 `_load_xxx_config`                               | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| 禁止 `apps/*/database/`                                   | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| `with self.step()` 编排                                   | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| `split_task_ranges` + `run_thread_pool` + `@staticmethod` | ✅       | ✅       | ✅       | ✅         | N/A      | ✅       |
| 批量写入分批提交，异常跳过                                | ❌       | ❌       | ❌       | ❌         | ❌       | ❌       |
| `if`/`for`/函数调用单行中文注释                           | ❌       | ❌       | ❌       | ❌         | ❌       | ❌       |
| 私有函数 `_` 前缀                                         | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| 公共函数无 `_` 前缀                                       | ✅       | ✅       | ✅       | ✅         | ✅       | ✅       |
| 函数排序：自顶向下                                        | ❌       | ❌       | ❌       | ❌         | ❌       | ❌       |
| 公共函数在文件最顶部                                      | ❌       | ❌       | ❌       | ❌         | ❌       | ❌       |
| docstring 完整                                            | 部分     | 部分     | ✅       | ❌         | 部分     | 部分     |

### 2.2 缺陷与问题详细分析

#### 🔴 高优先级

##### 问题 1：Worker 1 和 Worker 2 存在大量重复代码

`CdeDrugWorker` 和 `CdeTrialDrugWorker` 中以下方法完全相同：

| 重复方法                | Worker 1 位置                                                                                             | Worker 2 位置                                                                                                         |
| ----------------------- | --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `_is_valid_drug_name()` | [1_cde/run.py:393-407](file:///d:/projects/trials/trials-spider/apps/drug/workers/1_cde/run.py#L393-L407) | [2_cde_trial/run.py:277-291](file:///d:/projects/trials/trials-spider/apps/drug/workers/2_cde_trial/run.py#L277-L291) |
| `_str_or_none()`        | [1_cde/run.py:409-422](file:///d:/projects/trials/trials-spider/apps/drug/workers/1_cde/run.py#L409-L422) | [2_cde_trial/run.py:293-306](file:///d:/projects/trials/trials-spider/apps/drug/workers/2_cde_trial/run.py#L293-L306) |
| `_join_summary()`       | [1_cde/run.py:424-435](file:///d:/projects/trials/trials-spider/apps/drug/workers/1_cde/run.py#L424-L435) | [2_cde_trial/run.py:308-319](file:///d:/projects/trials/trials-spider/apps/drug/workers/2_cde_trial/run.py#L308-L319) |

**修改建议**：抽取到 `utils/` 下的共享模块（如 `utils/drug_record_helpers.py`），两个 Worker 统一引用。

##### 问题 2：所有 Worker 缺少 `if`/`for`/函数调用的单行中文注释

根据 Worker 开发规范，`run.py` 中的 `if` 判断、`for` 循环、函数调用**必须**加单行中文注释说明业务意图。当前所有 Worker 的 `_process_range` 和 `_execute_steps` 方法中几乎没有任何单行注释。

**典型缺失示例**（Worker 4 `_process_range`）：

```python
# 当前代码（无注释）
for row in entities:
    outcome = CnEngMixedCleansingWorker._clean_one_entity(row, logger)
    stats[outcome] += 1
    with _lock:
        pbar.update(1)
```

**应改为**：

```python
for row in entities:                                    # 逐条处理当前分片内的候选记录
    outcome = CnEngMixedCleansingWorker._clean_one_entity(row, logger)  # 调用清洗函数
    stats[outcome] += 1
    with _lock:                                         # 线程安全更新进度条
        pbar.update(1)
```

**影响范围**：10 个 Worker 的 `run.py` 文件均需补充。

##### 问题 3：所有 Worker 均未实现分批提交的批量写入安全策略

根据规范，批量写入必须防止因单批异常导致整批数据丢失。当前实现存在两类问题：

**类型 A — 逐条 commit（Worker 1、2、9、10）**：

`TrialsDrugNameRepository.upsert()` 每次调用都执行 `self._finalize(commit=True)`，即每条记录单独提交。这在批量场景下性能极差（每次 commit 都触发磁盘 I/O + SQLite 锁）。

```python
# 当前：每条记录单独 commit
result = repo.upsert(name=rec["name"], ...)  # 内部 commit=True
```

**类型 B — 依赖 session_scope 自动提交（Worker 3~8）**：

ORM 实体修改后依赖 `session_scope` 退出时自动 commit。如果循环中途异常，整个 session 回滚，已处理的记录全部丢失。

```python
# 当前：所有修改在 session_scope 退出时统一 commit
with session_scope(cfg) as session:
    for row in entities:
        setattr(row, "clean_name", new_clean_name)  # 仅修改内存
# session_scope 退出时统一 commit，中途异常则全部回滚
```

**修改建议**：

- 类型 A：在 `_process_range` 中引入分批提交，每 N 条（如 500 条）显式 commit
- 类型 B：在循环中每 N 条显式 commit，异常时对当前批次逐条回退

##### 问题 4：Worker 1 的 `_build_default_event_date_map` 全量加载存在内存风险 ✅ 已修复

[1_cde/run.py:757-789](file:///d:/projects/trials/trials-spider/apps/drug/workers/1_cde/run.py#L757-L789) 中，`_build_default_event_date_map` 将 `CDEDefault` 和 `CDEAccept` 两张表全量加载到内存：

```python
default_rows = session.query(CDEDefault).all()      # 全量加载
accept_rows = session.query(CDEAccept).all()         # 全量加载
```

当表数据量达到数十万甚至百万级时，可能导致内存溢出。

**修改建议**：使用 `yield_per()` 流式读取，或仅查询需要的字段（`accept_id`、`acceptance_date`）而非全量 ORM 对象。

**修复结果**：已改为只查询 `CDEDefault.accept_id` 字段，并复用 `CDEAcceptRepository.get_acceptance_date_map()` 按 accept_id 分批查询受理日期，不再全量加载 `CDEAccept` ORM 对象。

#### 🟡 中优先级

##### 问题 5：函数排序不符合"自顶向下"规范

根据 Python 代码编写规范，函数应按调用链正序排列——对外暴露的公共函数放最上方，被调用的私有函数按调用顺序依次向下排列。

**当前排序（以 Worker 1 为例）**：

```
load_config()          ← 公共函数，应在最底部
_execute_steps()       ← 高层编排
_sync_source_table()   ← 中层
_run_thread_collect()  ← 中层
_process_range()       ← 低层线程处理
_is_valid_drug_name()  ← 底层工具
_str_or_none()         ← 底层工具
_join_summary()        ← 底层工具
_make_drug_record()    ← 底层工具
_build_xxx_records()   ← 底层构建器
```

**应改为**：

```
_is_valid_drug_name()  ← 底层工具（最上方）
_str_or_none()
_join_summary()
_make_drug_record()
_build_xxx_records()   ← 底层构建器
_process_range()       ← 低层线程处理
_sync_source_table()   ← 中层
_run_thread_collect()  ← 中层
_execute_steps()       ← 高层编排
load_config()          ← 公共函数（最底部）
```

**影响范围**：所有 10 个 Worker 的 `run.py` 均需调整。

##### 问题 6：Worker 4~8 的 `load_config()` 缺少 docstring

Worker 4（[4_cn_eng_mixed_cleansing/run.py:44](file:///d:/projects/trials/trials-spider/apps/drug/workers/4_cn_eng_mixed_cleansing/run.py#L44)）、Worker 5、6、7 的 `load_config()` 方法均无 docstring。Worker 8 的 `load_config()` 也无 docstring。

```python
# 当前（Worker 4）
def load_config(self) -> Any:
    db_cfg = load_database_config(self.config, self.logger)
    ...

# 应改为
def load_config(self) -> Any:
    """加载 [cn_eng_mixed_cleansing] 配置节点.

    Returns:
        CnEngMixedCleansingConfig 实例
    """
    db_cfg = load_database_config(self.config, self.logger)
    ...
```

##### 问题 7：四个 utils 清洗模块为 TODO 占位

`name_cn_pure.py`、`name_cn_eng_mixed.py`、`name_eng_pure.py`、`name_none_lang.py` 四个模块的清洗函数仅执行 `strip()`，标注 `TODO: 后续补充具体清洗逻辑`。这意味着 Worker 4~7 的清洗流程实质上是空操作，整个分类清洗阶段未产生实际效果。

```python
# name_cn_pure.py 当前实现
def clean_cn_pure_name(text: str | None) -> str:
    """TODO: 后续补充具体清洗逻辑."""
    if not text:
        return ""
    return text.strip()
```

**修改建议**：按业务优先级逐步补充清洗规则，优先实现 `cn_pure`（数据量最大、规则最明确）。

##### 问题 8：Worker 1 每张源表都重新 `init_db()`

[1_cde/run.py:210](file:///d:/projects/trials/trials-spider/apps/drug/workers/1_cde/run.py#L210) 中，`_sync_source_table` 每次调用都执行 `init_db(DatabaseConfig(database_path=cde_db_path))`。11 张源表意味着 `init_db` 被调用 11 次（加上线程内的 `session_scope` 可能更多次）。虽然 `init_db` 内部可能有幂等保护，但重复初始化仍是不必要的开销。

**修改建议**：在 `_execute_steps` 的步骤 1 中统一 `init_db` 一次，后续直接使用 `session_scope`。

##### 问题 9：`apply_drug_cn_match_result` 本地命中时设置 `is_manual=1` 语义不当

[cn_match.py:131](file:///d:/projects/trials/trials-spider/apps/drug/utils/cn_match.py#L131) 中，当记录在本地 `standard_index` 命中时，`is_manual` 被设为 `1`。但 `is_manual=1` 的语义是"手动录入/确认"，本地索引自动匹配不应等同于人工确认。这会导致后续 Worker（如 Worker 8 去噪声）跳过这些记录。

```python
# 当前
return repo.update_match_result(
    record_id,
    new_clean_name=...,
    is_manual=1,     # 本地命中也标记为手动？
)
```

**修改建议**：区分 `is_manual` 和匹配状态，可新增 `match_status` 字段或使用不同的 `is_manual` 值表示"自动匹配确认"。

##### 问题 10：Worker 8（GroupMergeWorker）单线程全量内存处理

[8_group_merge/run.py:62](file:///d:/projects/trials/trials-spider/apps/drug/workers/8_group_merge/run.py#L62) 中，`fetch_all_candidates()` 一次性加载所有候选记录到内存，然后在 Python 中分组聚合。当数据量增大时存在内存和性能风险。

**修改建议**：考虑使用 SQL `GROUP BY` 在数据库层面完成分组，减少内存占用和 Python 端计算量。

#### 🟢 低优先级

##### 问题 11：Worker 子目录 `__init__.py` 未导出 Worker 和 Config

根据规范，每个 Worker 子目录的 `__init__.py` 应导出 Worker 类和 Config 类：

```python
# 规范要求
from .run import CdeDrugWorker, CdeDrugConfig
__all__ = ["CdeDrugWorker", "CdeDrugConfig"]
```

当前所有 Worker 子目录的 `__init__.py` 均为空文件。

##### 问题 12：Worker 子目录缺少 `main.py` 单独运行入口

根据规范，每个 Worker 目录应有 `main.py` 作为单独运行入口。当前所有 Worker 均缺少此文件，只能通过 `if __name__ == "__main__": XxxWorker.main()` 在 `run.py` 底部运行。

##### 问题 13：Worker 1 的 OFFSET 分页在大偏移量时性能下降

[1_cde/run.py:335](file:///d:/projects/trials/trials-spider/apps/drug/workers/1_cde/run.py#L335) 使用 `OFFSET + LIMIT` 分页。SQLite 的 OFFSET 需要扫描并跳过前面所有行，当偏移量大时性能显著下降。

```python
rows = read_session.query(model_cls).order_by(model_cls.id).offset(start_idx).limit(limit).all()
```

**修改建议**：对大表考虑使用 keyset pagination（`WHERE id > last_id LIMIT N`）。

##### 问题 14：`cn_match.py` 中 `_extract_json_from_chat_completion` 使用 `getattr` 链而非类型化访问

[cn_match.py:33-47](file:///d:/projects/trials/trials-spider/apps/drug/utils/cn_match.py#L33-L47) 中，API 响应解析使用多层 `getattr`，可读性较差。OpenAI SDK 的响应对象已有类型定义，可直接使用属性访问。

##### 问题 15：`TrialDrugRepository.upsert()` 每次调用都执行 `commit=True`

[trials_drug.py:58](file:///d:/projects/trials/trials-spider/database/repositories/trials_drug.py#L58) 中，`upsert` 方法每次都 `self._finalize(commit=True)`，与 `TrialsDrugNameRepository` 同样存在逐条提交的性能问题。

---

## 第三部分：优化提效建议

### 3.1 性能瓶颈优化

#### 🔴 高优先级：批量写入性能优化

**现状**：Worker 1 每条记录调用 `repo.upsert(commit=True)`，每次 commit 触发 SQLite 磁盘刷写 + WAL 锁。11 张源表 × 数万条记录 = 数万次独立事务。

**优化方案**：

1. 在 `TrialsDrugNameRepository` 中新增 `upsert_batch` 方法，支持批量提交：

```python
def upsert_batch(self, records: list[dict], batch_size: int = 500) -> tuple[int, int]:
    """批量 upsert，每 batch_size 条提交一次.

    Args:
        records: 待写入记录列表
        batch_size: 每批提交条数

    Returns:
        (成功数, 失败数)
    """
    written, failed = 0, 0
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        try:
            for rec in batch:
                self.upsert(**rec, _commit=False)   # 内部不 commit
            self.session.commit()                    # 批量提交
            written += len(batch)
        except Exception:
            self.session.rollback()
            logger.warning("  批次写入失败，跳过 %d 条", len(batch))
            failed += len(batch)
    return written, failed
```

2. 在 Worker 的 `_process_range` 中收集 upsert 记录，每 500 条批量提交。

**预期收益**：写入性能提升 5~10 倍（减少磁盘 I/O 和锁竞争）。

#### 🔴 高优先级：Worker 4~8 的 ORM 实体批量提交

**现状**：Worker 4~8 修改 ORM 实体属性后依赖 `session_scope` 退出时统一 commit，中途异常全部回滚。

**优化方案**：在 `_process_range` 循环中引入分批提交：

```python
BATCH_SIZE = 500
for i, row in enumerate(entities):
    outcome = XxxWorker._clean_one_entity(row, logger)
    stats[outcome] += 1
    with _lock:
        pbar.update(1)
    if (i + 1) % BATCH_SIZE == 0:                   # 每 500 条提交一次
        try:
            session.commit()
        except Exception:
            session.rollback()
            logger.warning("  批次提交失败，跳过该批")
            stats["error"] += BATCH_SIZE
```

**预期收益**：避免大批量回滚，降低内存占用（已提交的实体可被 GC 回收）。

#### 🟡 中优先级：Worker 8 的 SQL 分组替代内存分组

**现状**：`fetch_all_candidates()` 全量加载到 Python 内存，用 `defaultdict` 分组。

**优化方案**：使用 SQL 直接完成分组：

```python
from sqlalchemy import func, literal_column

def fetch_grouped_candidates(self) -> list[dict]:
    """按 clean_name 分组，返回标准名和原始名称列表."""
    rows = (
        self.session.query(
            self.model.clean_name,
            func.group_concat(self.model.name, "|").label("raw_names"),
        )
        .filter(
            self.model.is_manual == 0,
            self.model.clean_name.isnot(None),
            self.model.clean_name != "",
        )
        .group_by(self.model.clean_name)
        .all()
    )
    return [{"clean_name": r.clean_name, "raw_names": r.raw_names} for r in rows]
```

**预期收益**：减少 Python 端内存占用，利用 SQLite 的 `GROUP BY` 效率。

### 3.2 代码复用与去重

#### 🔴 高优先级：抽取 Worker 1/2 共享工具函数

**方案**：创建 `utils/drug_record_helpers.py`，包含：

```python
"""药品记录组装共享工具函数."""

def is_valid_drug_name(raw: str) -> bool:
    """判断药品名称是否有效（非空、非占位符、非多连字符）."""
    ...

def str_or_none(value: Any) -> str | None:
    """将值转为非空字符串，否则返回 None."""
    ...

def join_summary(parts: list[Any]) -> str:
    """将非空字段拼接为事件摘要."""
    ...
```

Worker 1 和 Worker 2 的对应静态方法改为调用共享函数：

```python
@staticmethod
def _is_valid_drug_name(raw: str) -> bool:
    return is_valid_drug_name(raw)
```

或直接在 `_make_drug_record` 等方法中调用共享函数。

### 3.3 代码规范修复

#### 🔴 高优先级：补充 `if`/`for`/函数调用单行中文注释

**影响范围**：9 个 Worker 的 `run.py` 文件。

**关键注释位置**：

| Worker        | 需注释的关键位置                                       |
| ------------- | ------------------------------------------------------ |
| 1_cde         | `_process_range` 的 for 循环、upsert 调用、if 判断     |
| 2_cde_trial   | `_process_range` 的 for 循环、join 查询、upsert 调用   |
| 3_normalize   | `_process_range` 的 for 循环、normalize/classify 调用  |
| 4~7           | `_process_range` 的 for 循环、`_clean_one_entity` 调用 |
| 8_group_merge | 分组循环、upsert 调用                                  |
| 9_cn_match    | 本地索引命中判断、API 调用、回写逻辑                   |

#### 🟡 中优先级：调整函数排序为自顶向下

**方案**：对每个 Worker 的 `run.py` 重新排列方法顺序。以 Worker 5（CnPureCleansingWorker）为例：

**当前顺序**：

```
load_config → _execute_steps → _run_thread_fetch → _clean_one_entity → _process_range
```

**调整后**：

```
_clean_one_entity → _process_range → _run_thread_fetch → _execute_steps → load_config
```

### 3.4 业务逻辑完善

#### 🟡 中优先级：补充四个 TODO 清洗模块

按业务价值排序：

| 优先级 | 模块                   | 理由                                                         |
| ------ | ---------------------- | ------------------------------------------------------------ |
| 1      | `name_cn_pure.py`      | 纯中文名称占比最大，清洗规则最明确（去括号内容、统一简称等） |
| 2      | `name_cn_eng_mixed.py` | 中英混合名称清洗需求明确（分离中英文、统一格式）             |
| 3      | `name_eng_pure.py`     | 纯英文名称规则相对简单（大小写统一、去多余空格）             |
| 4      | `name_none_lang.py`    | 无语言信息名称通常需要先分类再清洗                           |

**建议实现路径**：

1. 先在 `common/` 层完善 `name_normalize.py` 的通用规则
2. 再在 `utils/` 层实现各分类的专属规则
3. 每完成一个模块，运行全量 Pipeline 验证结果

#### 🟡 中优先级：修复 `is_manual` 语义问题

**方案**：在 `trials_drug_name` 表新增 `match_status` 字段，区分：

| 值  | 含义             |
| --- | ---------------- |
| `0` | 未匹配           |
| `1` | 本地索引自动匹配 |
| `2` | API 匹配         |
| `3` | 人工确认         |

`is_manual` 仅在人工操作时设为 `1`，自动匹配通过 `match_status` 标记。

### 3.5 架构改进建议

#### 🟢 低优先级：Worker 8 引入多线程

当前 `GroupMergeWorker` 为单线程处理。当数据量增大时，可考虑：

1. **阶段一**（当前）：SQL 分组 + 单线程 upsert（简单可靠）
2. **阶段二**（数据量 > 10 万组）：按 `clean_name` 首字母分片，多线程 upsert

#### 🟢 低优先级：Worker 9 的 API 调用增加限流与重试

当前 `call_drug_cn_match_api` 无限流和重试机制。建议：

1. 增加 `tenacity` 或手写重试（指数退避，最多 3 次）
2. 增加线程级速率限制（如每线程每秒最多 N 次调用）
3. API 返回空结果时记录到日志，便于后续分析匹配失败原因

#### 🟢 低优先级：统一 Worker 4~8 的结构模板

Worker 4~7 的代码结构几乎完全相同（仅 `_CATEGORY`、清洗函数、Config 类名不同）。虽然规范不建议抽取中间基类，但可以考虑：

1. 在 `utils/` 中提供一个"分类清洗 Worker 构建辅助"纯函数，负责通用的步骤编排
2. 各 Worker 仍保持独立文件，但通过调用辅助函数减少重复代码

---

## 修改优先级总览

| 优先级 | 问题                                               | 预期收益            | 工作量 |
| ------ | -------------------------------------------------- | ------------------- | ------ |
| 🔴 高  | 批量写入性能优化（分批提交+逐条回退）              | 性能提升 5~10 倍    | 中     |
| 🔴 高  | 抽取 Worker 1/2 共享工具函数                       | 消除重复代码 ~60 行 | 小     |
| 🔴 高  | 补充 `if`/`for` 单行中文注释                       | 代码可读性          | 中     |
| 🔴 高  | `_build_default_event_date_map` 内存优化 ✅ 已完成 | 避免大表 OOM        | 小     |
| 🟡 中  | 函数排序调整为自顶向下                             | 代码规范性          | 中     |
| 🟡 中  | 补充 `load_config()` docstring                     | 代码规范性          | 小     |
| 🟡 中  | 补充四个 TODO 清洗模块                             | 业务完整性          | 大     |
| 🟡 中  | 修复 `is_manual` 语义问题                          | 数据准确性          | 中     |
| 🟡 中  | Worker 8 SQL 分组替代内存分组                      | 内存优化            | 小     |
| 🟡 中  | `init_db` 重复调用优化                             | 减少不必要开销      | 小     |
| 🟢 低  | Worker 子目录 `__init__.py` 导出                   | 规范性              | 小     |
| 🟢 低  | Worker 子目录 `main.py` 入口                       | 便利性              | 小     |
| 🟢 低  | OFFSET 分页改为 keyset 分页                        | 大表性能            | 小     |
| 🟢 低  | API 调用限流与重试                                 | 稳定性              | 小     |
| 🟢 低  | Worker 8 多线程化                                  | 大数据量性能        | 中     |
