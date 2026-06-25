# 伦理委员会名称清理与标准化 — 优化方案

> 分析范围：`trials-spider/apps/ethic` 全部代码文件
> 分析日期：2026-06-12

---

## 第一部分：项目全面分析

### 1.1 项目整体架构

本项目负责从 CDE、ChiCTR 两个临床试验数据源收集伦理委员会名称，经过规范化、语言分类清洗、分组聚合后写入标准伦理委员会表，再与机构库做匹配关联。

**整体处理流水线（12 个 Worker 顺序执行）：**

```
数据采集          规范化           分类清洗                      聚合          匹配            清理            清理
┌──────┐      ┌──────────┐   ┌─────────────────┐      ┌──────────┐   ┌──────────────┐   ┌────────────────┐
│1_cde │──┐   │3_normalize│   │4_cn_eng_mixed   │      │8_group   │   │9_match_inst  │   │11_clean_cde    │   │11_clean_cde    │
└──────┘  ├──▶│  _name    │──▶│5_cn_pure        │──▶──▶│  _merge  │──▶│10_match_ethic│──▶│  _trial        │──▶│  _trial        │
┌──────┐  │   └──────────┘   │6_eng_pure       │      └──────────┘   └──────────────┘   │12_clean_chictr │
│2_chictr│─┘                  │7_none_lang      │                                         │12_clean_chictr │                                         └────────────────┘
└──────┘                     └─────────────────┘                                         └────────────────┘
```

### 1.2 main.py 编排逻辑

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

使用 `run_standard_pipeline` 标准管道执行：配置加载 → 日志初始化 → 数据库初始化 → 依次执行各 Worker。每个 Worker 通过 `config.ini` 中的 `enabled` 字段控制是否执行。

**注意**：`main.py` 的 `_WORKER_CLASSES` 列表缺少 `MatchInstitutionWorker` 和 `MatchEthicWorker`，但 `workers/__init__.py` 已注册，说明后两个 Worker 是后续新增的。✅ **已修复**：`_WORKER_CLASSES` 和 imports 已补充 `MatchInstitutionWorker` / `MatchEthicWorker`，docstring 更新为"12 个 Worker"。

### 1.3 config.ini 配置结构

| 节点                       | 用途           | 关键配置项                                                         |
| -------------------------- | -------------- | ------------------------------------------------------------------ |
| `[main]`                   | 应用元信息     | name, prefix                                                       |
| `[log]`                    | 日志配置       | level, log_dir, log_filename, console, file, append_mode, colorize |
| `[database]`               | 主数据库       | database_path, create_if_not_exists, use_wal_mode, busy_timeout_ms |
| `[ethic]`                  | 数据源路径     | cde_trial_db_path, ctr_db_path                                     |
| `[cde]` ~ `[clean_chictr]` | 各 Worker 配置 | name, enabled, log_filename, thread_count, 特有字段                |

### 1.4 各 Worker 职责与数据流

#### Worker 1: CdeEthicWorker（CDE 伦理委员会名称收集）

- **数据流**：`cde_trial_ethic`（CDE 试验库）→ `trials_ethic_committee_approval`（汇总库）
- **职责**：从 CDE 临床试验数据库读取伦理委员会审查数据，写入审批汇总表
- **处理流程**：加载配置 → 统计总数 → 划分任务范围 → 多线程处理 → 汇总
- **多线程**：20 线程，按索引区间分片，每线程独立读 CDE 库 + 写汇总库
- **写入方式**：`batch_upsert_approvals`，按 `(name, registration_number, source)` 去重，`is_manual=1` 不覆盖

#### Worker 2: ChictrEthicWorker（ChiCTR 伦理委员会名称收集）

- **数据流**：`ctr_trial_ethic` + `ctr_trial_detail`（CTR 库）→ `trials_ethic_committee_approval`
- **职责**：从 ChiCTR 数据库两个表分别读取伦理委员会数据，写入审批汇总表
- **处理流程**：加载配置 → 处理 ethic 表（统计→划分→多线程）→ 处理 detail 表（统计→划分→多线程）→ 汇总
- **多线程**：20 线程，两阶段分别调度
- **特点**：唯一一个处理两个源表的多阶段 Worker

#### Worker 3: NormalizeNameWorker（名称规范化）

- **数据流**：`trials_ethic_committee_approval`（非手动记录）→ 更新 `clean_name` 和 `category`
- **职责**：对原始名称做规范化处理（`normalize_name`），再对 `clean_name` 调用 `classify_name` 刷新分类
- **处理流程**：加载配置 → 统计非手动记录总数 → 获取 ID 列表 → 按 ID 列表分片 → 多线程处理 → 汇总
- **多线程**：20 线程，按 ID 列表分片（非索引区间分片）
- **写入方式**：`batch_update_clean_name_and_category`

#### Worker 4~7: 分类清洗 Worker（CnEngMixed / CnPure / EngPure / NoneLang）

- **数据流**：`trials_ethic_committee_approval`（按 category 筛选）→ 更新 `clean_name` 和 `category`
- **职责**：按语言分类对 `clean_name` 做后处理清洗
- **处理流程**：加载配置 → 统计指定 category 的非手动记录 → 获取 ID 列表 → 分片 → 多线程清洗 → 汇总
- **清洗函数**：
  - `clean_cn_eng_mixed_name`：中英混合名称清洗
  - `clean_cn_pure_name`：纯中文名称清洗
  - `clean_eng_pure_name`：纯英文名称清洗
  - `clean_none_lang_name`：无语言信息名称清洗（直接返回空串）
- **写入方式**：`batch_update_clean_name_and_category`

#### Worker 8: GroupMergeWorker（分组聚合）

- **数据流**：`trials_ethic_committee_approval` → `trials_ethic_committee`
- **职责**：按 `clean_name` 分组，将已清洗的记录聚合写入标准伦理委员会表
- **处理流程**：加载配置 → 获取所有候选记录 → 按 `clean_name` 分组聚合 → 写入标准表 → 汇总
- **特点**：单线程处理，无多线程
- **写入方式**：`batch_upsert_standard`

#### Worker 9: MatchInstitutionWorker（匹配机构）

- **数据流**：`trials_ethic_committee` + `trials_institution`（机构库）→ 更新 `trials_ethic_committee`
- **职责**：用伦理委员会 `clean_name` 匹配机构 `clean_name` 或 `aliases`，匹配成功则同步名称和地址
- **处理流程**：加载配置 → 统计非手动记录 → 构建机构匹配索引 → 划分任务 → 多线程匹配 → 合并写入 → 汇总
- **多线程**：20 线程，匹配结果汇总后统一写入
- **特点**：跨库操作（伦理库 + 机构库），匹配索引为只读共享数据

#### Worker 10: MatchEthicWorker（伦理委员会间匹配）

- **数据流**：`trials_ethic_committee_approval` + `trials_ethic_committee` → 更新 `trials_ethic_committee_approval`
- **职责**：将审批表中的记录与标准表的 aliases 进行匹配，匹配成功则更新 `clean_name`
- **处理流程**：加载配置 → 统计非手动记录 → 构建别名映射 → 划分任务 → 多线程匹配更新 → 汇总
- **多线程**：20 线程，每线程独立读写
- **写入方式**：`batch_update_clean_name_and_set_manual`

#### Worker 11: CleanCdeTrialWorker（清理 CDE 试验数据）

- **数据流**：`trials_ethic_committee_approval`（source=CDE）→ 更新 `clean_name`
- **职责**：对 CDE 来源的伦理委员会记录做后处理清理
- **处理流程**：加载配置 → 统计 CDE 来源记录 → 获取 ID 列表 → 分片 → 多线程清理 → 汇总

#### Worker 12: CleanChictrWorker（清理 ChiCTR 数据）

- **数据流**：`trials_ethic_committee_approval`（source=ChiCTR）→ 更新 `clean_name`
- **职责**：对 ChiCTR 来源的伦理委员会记录做后处理清理
- **处理流程**：加载配置 → 统计 ChiCTR 来源记录 → 获取 ID 列表 → 分片 → 多线程清理 → 汇总

### 1.5 utils/ 工具模块分析

#### name_cn_pure.py（纯中文清洗，643 行）

- **公共函数**：`clean_cn_pure_name` — 统一入口
- **清洗流程**：去空白 → 规范符号 → 截断临床试验机构尾缀 → 剥离伦理后缀 → 剥离职能残留 → 按中心/医院提取主体 → 括号截断 → 重复医院去重 → 最终校验
- **规则数据**：`_ETHIC_SUFFIXES`（126 条）、`_FUNCTIONAL_SUFFIXES`（16 条）、`_CLINICAL_TRIAL_CENTER_KEYWORDS`（12 条）、`_INVALID_STANDALONE_NAMES`、`_INSTITUTION_MARKERS`
- **特点**：规则丰富、注释详尽，docstring 含示例

#### name_eng_pure.py（纯英文清洗，304 行）

- **公共函数**：`clean_eng_pure_name` — 统一入口
- **清洗流程**：归一化 → 拼写修正 → 去尾部括号 → 剥离乱序前缀 → 剥离伦理后缀 → 按分隔符截断 → 再次剥离 → 校验占位值
- **规则数据**：`_ETHIC_SUFFIXES`、`_ETHIC_PREFIXES`、`_ETHIC_SEPARATORS`、`_TYPO_REPLACEMENTS`、`_INVALID_VALUES`
- **特点**：复用 `common.str_utils` 的 `collapse_whitespace`、`fullwidth_to_halfwidth`、`to_lowercase`

#### name_cn_eng_mixed.py（中英混合清洗，781 行）

- **公共函数**：`clean_cn_eng_mixed_name` — 统一入口
- **清洗流程**：折叠空白 → 试验题目/乱码识别 → 无汉字走英文路径 → 修复断裂关键词 → 去首部乱码 → 去伦理/试验后缀 → 去中间噪声 → 去尾部括号与英文 → 选机构片段 → 按锚点截断 → 处理孤括号 → 数字/o 规范化 → 再次去后缀
- **规则数据**：`_ETHIC_NOISE_SUFFIXES`（56 条）、`_MIDDLE_TRIAL_NOISE`（7 条）、`_TRIAL_TITLE_PREFIXES`（23 条）、`_INSTITUTION_MARKERS`
- **特点**：最复杂的清洗模块，中英文双路径分流，含大量正则

#### name_none_lang.py（无语言清洗，28 行）

- **公共函数**：`clean_none_lang_name` — 直接返回空串
- **特点**：极简实现，`category=none_lang` 的记录统一清空 `clean_name`

---

## 第二部分：缺陷与问题识别

### 2.1 Worker 规范合规性检查

#### ✅ 已符合规范的方面

| 检查项                                                           | 状态 | 说明                                                            |
| ---------------------------------------------------------------- | ---- | --------------------------------------------------------------- |
| 继承 BaseWorker                                                  | ✅   | 所有 Worker 均继承 `BaseWorker`                                 |
| Config dataclass                                                 | ✅   | 每个 Worker 均有对应 `@dataclass` Config，继承 `DatabaseConfig` |
| 无 `def run()` 兼容入口                                          | ✅   | 无旧式兼容入口                                                  |
| 无独立 `task.py`                                                 | ✅   | 所有 Worker 逻辑均在 `run.py`                                   |
| 无 `_Holder` 间接提交                                            | ✅   | 均使用 `XxxWorker._process_range` 直接提交                      |
| 无 `apps/*/database/`                                            | ✅   | 全部使用 `database.repositories`                                |
| 步骤编排 `with self.step(n, desc)`                               | ✅   | 所有 Worker 均使用 `self.step` 编排                             |
| 多线程 `split_task_ranges` + `run_thread_pool` + `@staticmethod` | ✅   | 多线程 Worker 均遵循此模式                                      |
| SECTION 命名                                                     | ✅   | 与 `config.ini` 节点一致                                        |
| `workers/__init__.py` 注册                                       | ✅   | 完整注册，含 `__all__`                                          |
| Worker `__init__.py` 导出                                        | ✅   | 每个 Worker 子包均导出 Worker 和 Config                         |
| 无中间基类                                                       | ✅   | 未引入 `CategoryCleansingWorker` 等中间基类                     |

#### ❌ 不符合规范的方面

| #   | 检查项                                                            | 严重度 | 涉及 Worker                                                                                     | 问题描述                                                                                                                                                                                                                                                                                                                        |
| --- | ----------------------------------------------------------------- | ------ | ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | main.py 缺少新增 Worker                                           | 🔴高   | main.py                                                                                         | `_WORKER_CLASSES` 列表缺少 `MatchInstitutionWorker` 和 `MatchEthicWorker`，导致通过 `main.py` 运行时后两个 Worker 不会执行 ✅ 已修复                                                                                                                                                                                            |
| 2   | 批量写入缺少分批提交，异常跳过                                    | 🔴高   | 1_cde, 2_chictr, 3_normalize, 4~7_cleansing, 8_group_merge, 9_match_institution, 10_match_ethic | 所有 Worker 的批量写入均直接调用 `repo.batch_xxx(records)` 一次性提交，未实现分批提交+异常记录日志并跳过的安全模式。单批异常会导致整批数据丢失                                                                                                                                                                                  |
| 3   | `_split_items` 重复定义                                           | 🟡中   | 3_normalize, 4~7_cleansing, 9_match_institution, 10_match_ethic                                 | 同一函数 `_split_items` 在 6 个 Worker 的 `run.py` 中重复定义，完全相同                                                                                                                                                                                                                                                         |
| 4   | run.py 中 if/for 缺少单行中文注释                                 | 🟡中   | 1_cde, 2_chictr                                                                                 | `_process_range` 中的 `if not name:`、`for row in rows:` 等关键判断缺少业务意图注释                                                                                                                                                                                                                                             |
| 5   | 函数排序不符合自顶向下规范                                        | 🟡中   | 1_cde, 2_chictr                                                                                 | `load_config`（高层）在 `_execute_steps`（更高层）之前，但 `_process_range`（底层）在 `_run_thread_fetch`（中层）之后，整体排序混乱                                                                                                                                                                                             |
| 6   | 残留的 `# endregion` / `# region` 标记                            | 🟡中   | 2_chictr                                                                                        | `_process_ethic_range` 方法中有孤立的 `# endregion` 和 `# region 3. 提交并统计`、`# region 4. 关闭进度条`，与实际代码结构不匹配                                                                                                                                                                                                 |
| 7   | utils 函数命名不符合私有前缀规范                                  | 🟡中   | name_cn_pure.py                                                                                 | `remove_all_spaces`、`normalize_special_symbols`、`truncate_before_clinical_trial_center`、`apply_separator_center`、`apply_separator_hospital`、`remove_repeated_hospital_suffix`、`normalize_duplicate_hospital_token`、`truncate_at_first_parenthesis` 等函数无 `_` 前缀，但仅供 `clean_cn_pure_name` 内部调用，应为私有函数 |
| 8   | utils 函数排序不符合自顶向下规范                                  | 🟡中   | name_cn_pure.py, name_cn_eng_mixed.py                                                           | 公共函数 `clean_cn_pure_name` / `clean_cn_eng_mixed_name` 不在文件最顶部，部分辅助函数排在其前                                                                                                                                                                                                                                  |
| 9   | `load_config` 返回类型标注为 `Any`                                | 🟢低   | 所有 Worker                                                                                     | `load_config()` 返回类型标注为 `Any`，应标注为具体 Config 类型                                                                                                                                                                                                                                                                  |
| 10  | NormalizeNameWorker 使用 `init_db` + `get_session_local`          | 🟢低   | 3_normalize                                                                                     | 与其他 Worker 的 `session_scope` 模式不一致，混用两种数据库会话管理方式                                                                                                                                                                                                                                                         |
| 11  | Worker 4~7 混用 `init_db` + `get_session_local` + `session_scope` | 🟢低   | 4~7_cleansing                                                                                   | 统计和获取 ID 时用 `get_session_local()`，处理时用 `session_scope(cfg)`，两种会话管理混用                                                                                                                                                                                                                                       |

### 2.2 代码缺陷与潜在问题

#### 🔴 高优先级

| #   | 问题                                                                         | 涉及文件                                                                                                   | 详细描述                                                                                                                                                                           |
| --- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P1  | main.py 未注册新增 Worker                                                    | [main.py](file:///d:/projects/trials/trials-spider/apps/ethic/main.py)                                     | `_WORKER_CLASSES` 列表仅含 8 个 Worker，缺少 `MatchInstitutionWorker` 和 `MatchEthicWorker`。通过 `python main.py` 运行时，Worker 9 和 10 不会执行 ✅ 已修复                       |
| P2  | 批量写入无容错保护                                                           | 所有 Worker 的 `_process_range`                                                                            | 当 `repo.batch_upsert_approvals(records)` 或 `repo.batch_update_clean_name_and_category(updates)` 抛出异常时，整批数据全部丢失。规范要求分批提交，异常记录日志并跳过               |
| P3  | ChictrEthicWorker `_process_ethic_range` 和 `_process_detail_range` 高度重复 | [2_chictr/run.py](file:///d:/projects/trials/trials-spider/apps/ethic/workers/2_chictr/run.py)             | 两个方法的核心逻辑几乎完全相同（读行 → 构建记录 → 批量写入），仅字段映射略有差异。重复代码增加维护成本                                                                             |
| P4  | CdeEthicWorker `_process_range` 中 `records` 列表在异常后仍会提交            | [1_cde/run.py:144-179](file:///d:/projects/trials/trials-spider/apps/ethic/workers/1_cde/run.py#L144-L179) | `for row in rows` 循环中，单条异常被 catch 后 `stats["error"]` 增加，但 `records` 列表可能包含部分已构建的记录。如果后续 `batch_upsert_approvals` 也失败，这些部分记录的状态不确定 |

#### 🟡 中优先级

| #   | 问题                                                                                          | 涉及文件                                                                                                                               | 详细描述                                                                                                                                                                                                                       |
| --- | --------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| P5  | `_split_items` 在 6 个文件中重复定义                                                          | 3_normalize, 4~7_cleansing, 9_match_institution, 10_match_ethic                                                                        | 完全相同的函数，应提取到公共位置                                                                                                                                                                                               |
| P6  | Worker 3~7 的 `_process_range` 结构高度相似                                                   | 3_normalize, 4~7_cleansing                                                                                                             | 五个 Worker 的 `_process_range` 方法结构几乎相同：获取 ID → 读取行 → 清洗 → 收集更新 → 批量写入。仅清洗函数和 category 不同                                                                                                    |
| P7  | `name_cn_pure.py` 公共函数未加 `_` 前缀                                                       | [name_cn_pure.py](file:///d:/projects/trials/trials-spider/apps/ethic/utils/name_cn_pure.py)                                           | `remove_all_spaces`、`normalize_special_symbols` 等 8 个函数仅供 `clean_cn_pure_name` 内部调用，按规范应加 `_` 前缀                                                                                                            |
| P8  | `name_cn_pure.py` 中 `_ETHIC_SUFFIXES` 有重复项                                               | [name_cn_pure.py:100](file:///d:/projects/trials/trials-spider/apps/ethic/utils/name_cn_pure.py#L100)                                  | `"伦理道德专门委员会"` 在第 79 行和第 100 行重复出现                                                                                                                                                                           |
| P9  | `name_cn_pure.py` 中 `_ETHIC_SUFFIXES` 有无效项                                               | [name_cn_pure.py:21](file:///d:/projects/trials/trials-spider/apps/ethic/utils/name_cn_pure.py#L21)                                    | 首条 `"药物临床试验药物临床试验临床科研及新技术临床科研"` 明显是拼接错误，不可能匹配任何正常名称                                                                                                                               |
| P10 | `name_cn_eng_mixed.py` 清洗入口注释重复                                                       | [name_cn_eng_mixed.py:760-778](file:///d:/projects/trials/trials-spider/apps/ethic/utils/name_cn_eng_mixed.py#L760-L778)               | `clean_cn_eng_mixed_name` 中多处注释 `# 括号外按锚点截断，处理孤括号与逗号` 重复出现 3 次，但实际操作不同（截断、去孤括号、逗号），注释应分别描述                                                                              |
| P11 | `name_cn_eng_mixed.py` 中 `_ETHIC_NOISE_SUFFIXES` 有重复项                                    | [name_cn_eng_mixed.py:112-119](file:///d:/projects/trials/trials-spider/apps/ethic/utils/name_cn_eng_mixed.py#L112-L119)               | `"药物(器械)临床试验伦理委员会"` 在第 112 行和第 119 行重复                                                                                                                                                                    |
| P12 | Worker 9 `MatchInstitutionWorker._process_range` 返回类型与 `aggregate_thread_results` 不兼容 | [9_match_institution/run.py:255](file:///d:/projects/trials/trials-spider/apps/ethic/workers/9_match_institution/run.py#L255)          | 返回 `{"matches": [...], "skipped": N, "error": N, "inserted": 0}`，但 `aggregate_thread_results` 期望 `{"inserted", "skipped", "error"}`。虽然 Worker 9 手动汇总了结果，但 `inserted` 始终为 0，语义上 `matches` 才是"命中数" |
| P13 | Worker 9 多线程匹配后统一写入，存在并发写入风险                                               | [9_match_institution/run.py:130-152](file:///d:/projects/trials/trials-spider/apps/ethic/workers/9_match_institution/run.py#L130-L152) | 多线程收集匹配结果后，在主线程统一调用 `apply_institution_matches_with_merge`。虽然避免了并发写入，但如果匹配结果量大，单次写入可能超时或锁表                                                                                  |

#### 🟢 低优先级

| #   | 问题                                                                          | 涉及文件                                                                                                        | 详细描述                                                                                                                                                            |
| --- | ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P14 | `load_config` 返回类型为 `Any`                                                | 所有 Worker                                                                                                     | 应标注为具体 Config 类型（如 `CdeEthicConfig`），提升类型安全性                                                                                                     |
| P15 | Worker 3~7 混用 `init_db` + `get_session_local` 与 `session_scope`            | 3_normalize, 4~7_cleansing                                                                                      | 统计/获取 ID 时用 `init_db(cfg)` + `get_session_local()()`，处理时用 `session_scope(cfg)`，应统一为 `session_scope`                                                 |
| P16 | `name_cn_pure.py` 中 `clean_cn_pure_name` 注释与实际步骤不完全对应            | [name_cn_pure.py:622-643](file:///d:/projects/trials/trials-spider/apps/ethic/utils/name_cn_pure.py#L622-L643)  | 注释 `# 重复医院去重` 出现两次（第 635 行和第 638 行），但第 635 行实际是 `apply_separator_hospital`（按医院截断），第 638 行才是 `remove_repeated_hospital_suffix` |
| P17 | `name_cn_eng_mixed.py` 中 `_convert_multi_digits_to_chinese` 内部定义嵌套函数 | [name_cn_eng_mixed.py:588](file:///d:/projects/trials/trials-spider/apps/ethic/utils/name_cn_eng_mixed.py#L588) | `_replace` 定义在 `_convert_multi_digits_to_chinese` 内部，按规范应提取为模块级私有函数 `_replace_digit_match`                                                      |

### 2.3 修改建议汇总

#### 🔴 高优先级修改

**M1：main.py 补充缺失的 Worker 注册 ✅ 已修复**

```python
# main.py — 当前
from workers import (
    CdeEthicWorker,
    ChictrEthicWorker,
    CnEngMixedCleansingWorker,
    CnPureCleansingWorker,
    EngPureCleansingWorker,
    GroupMergeWorker,
    NoneLangCleansingWorker,
    NormalizeNameWorker,
)

_WORKER_CLASSES = [
    CdeEthicWorker,
    ChictrEthicWorker,
    NormalizeNameWorker,
    CnEngMixedCleansingWorker,
    CnPureCleansingWorker,
    EngPureCleansingWorker,
    NoneLangCleansingWorker,
    GroupMergeWorker,
]

# main.py — 修改后
from workers import (
    CdeEthicWorker,
    ChictrEthicWorker,
    CleanCdeTrialWorker,
    CleanChictrWorker,
    CnEngMixedCleansingWorker,
    CnPureCleansingWorker,
    EngPureCleansingWorker,
    GroupMergeWorker,
    MatchEthicWorker,
    MatchInstitutionWorker,
    NoneLangCleansingWorker,
    NormalizeNameWorker,
)

_WORKER_CLASSES = [
    CdeEthicWorker,
    ChictrEthicWorker,
    NormalizeNameWorker,
    CnEngMixedCleansingWorker,
    CnPureCleansingWorker,
    EngPureCleansingWorker,
    NoneLangCleansingWorker,
    GroupMergeWorker,
    MatchInstitutionWorker,
    MatchEthicWorker,
    CleanCdeTrialWorker,
    CleanChictrWorker,
]
```

**M2：所有 Worker 的批量写入增加分批提交，异常记录日志并跳过**

以 `1_cde` 为例，当前代码：

```python
written, skipped = repo.batch_upsert_approvals(records)
stats["inserted"] += written
stats["skipped"] += skipped
```

修改为：

```python
@staticmethod
def _safe_batch_upsert(repo, records, logger, batch_size=500):
    """分批 upsert，单批失败记录日志并跳过该批。"""
    total_written, total_skipped = 0, 0
    for i in range(0, len(records), batch_size):
        batch = records[i : i + batch_size]
        try:
            written, skipped = repo.batch_upsert_approvals(batch)
            total_written += written
            total_skipped += skipped
        except Exception:
            logger.warning("  批次 [{0}:{1}] 写入失败，跳过该批", i, i + len(batch))
    return total_written, total_skipped
```

**M3：ChictrEthicWorker 消除重复代码**

将 `_process_ethic_range` 和 `_process_detail_range` 合并为一个参数化的静态方法：

```python
@staticmethod
def _process_source_range(
    start_idx: int,
    end_idx: int,
    thread_id: int,
    cfg: ChictrEthicConfig,
    logger: Logger,
    position: int,
    source_type: str,  # "ethic" 或 "detail"
) -> dict[str, int]:
    ...
```

#### 🟡 中优先级修改

**M4：提取 `_split_items` 到公共位置**

将 `_split_items` 移至 `apps/ethic/utils/__init__.py` 或 `common/thread.py`，6 个 Worker 统一导入。

**M5：`name_cn_pure.py` 函数命名规范化**

将仅供内部调用的函数加 `_` 前缀：

| 当前命名                                | 修改后                                   |
| --------------------------------------- | ---------------------------------------- |
| `remove_all_spaces`                     | `_remove_all_spaces`                     |
| `normalize_special_symbols`             | `_normalize_special_symbols`             |
| `truncate_before_clinical_trial_center` | `_truncate_before_clinical_trial_center` |
| `apply_separator_center`                | `_apply_separator_center`                |
| `apply_separator_hospital`              | `_apply_separator_hospital`              |
| `remove_repeated_hospital_suffix`       | `_remove_repeated_hospital_suffix`       |
| `normalize_duplicate_hospital_token`    | `_normalize_duplicate_hospital_token`    |
| `truncate_at_first_parenthesis`         | `_truncate_at_first_parenthesis`         |

**M6：清理 `_ETHIC_SUFFIXES` 中的重复和无效项**

- 删除 `name_cn_pure.py` 中重复的 `"伦理道德专门委员会"`
- 删除 `name_cn_pure.py` 中无效的拼接项 `"药物临床试验药物临床试验临床科研及新技术临床科研"`
- 删除 `name_cn_eng_mixed.py` 中重复的 `"药物(器械)临床试验伦理委员会"`

**M7：修正 `clean_cn_pure_name` 和 `clean_cn_eng_mixed_name` 中的注释**

将重复的注释替换为准确描述当前步骤的注释。

**M8：清理 `2_chictr/run.py` 中残留的 `# region` / `# endregion` 标记**

删除与代码结构不匹配的孤立标记。

---

## 第三部分：优化提效建议

### 3.1 性能优化

#### 🟡 O1：Worker 3~7 的 ID 列表分片改为索引区间分片

**现状**：Worker 3~7 先查询所有候选 ID 列表（`fetch_candidate_ids` / `fetch_all_non_manual_ids`），再用 `_split_items` 按 ID 列表分片。当数据量大时，ID 列表本身占用大量内存，且两次查询（count + fetch_ids）增加 I/O。

**优化方案**：改用与 Worker 1/2 相同的索引区间分片模式：

```python
# 当前方式（两次查询 + 内存分片）
total_rows = repo.count_candidates(category=_CATEGORY, is_manual=0)
candidate_ids = repo.fetch_candidate_ids(category=_CATEGORY, is_manual=0)
task_ranges = _split_items(candidate_ids, cfg.thread_count)

# 优化后（一次查询 + 索引分片）
total_rows = repo.count_candidates(category=_CATEGORY, is_manual=0)
task_ranges = self.split_task_ranges(total_rows, cfg.thread_count)
# _process_range 中按 offset+limit 分页读取
rows = repo.fetch_range_by_category(start_idx, total, category=_CATEGORY, is_manual=0)
```

**收益**：减少一次全量 ID 查询，降低内存占用，尤其当候选记录达数十万条时效果显著。

#### 🟡 O2：Worker 8 GroupMergeWorker 增加多线程支持

**现状**：`GroupMergeWorker` 是唯一一个单线程处理的 Worker，所有候选记录一次性读入内存后分组聚合。

**优化方案**：当候选记录量大时，可将写入阶段改为多线程：

```python
# 分组后按组分片写入
group_items = list(groups.items())
task_ranges = self.split_task_ranges(len(group_items), cfg.thread_count)
results = self._run_thread_fetch(cfg, task_ranges)
```

**收益**：写入标准表阶段可并行化，减少总耗时。

#### 🟢 O3：Worker 9 机构匹配索引预构建优化

**现状**：每次运行都从机构库全量构建匹配索引 `build_match_index()`。

**优化方案**：若机构库数据变化不频繁，可考虑将匹配索引缓存到本地文件（pickle/JSON），仅在机构库更新后重建。

**收益**：减少跨库查询时间，但需增加缓存失效机制，复杂度较高，优先级低。

### 3.2 冗余代码消除

#### 🔴 O4：提取分类清洗 Worker 的公共模式

**现状**：Worker 4~7 的 `_execute_steps` 和 `_process_range` 结构高度相似，仅以下差异：

- `_CATEGORY` 常量不同
- 清洗函数不同（`clean_cn_eng_mixed_name` / `clean_cn_pure_name` / `clean_eng_pure_name` / `clean_none_lang_name`）
- Worker 名称和日志描述不同

**优化方案**：按规范 10.1（Worker 文件自包含）和 10.5（代码重复 vs 过度抽象的权衡），当前阶段**不建议**抽取中间基类。但可以：

1. 将 `_split_items` 提取到公共位置（M4）
2. 在每个 Worker 内部保持独立实现，但确保注释和结构一致
3. 当这些 Worker 稳定运行 ≥ 3 个版本后，再考虑是否抽象

**当前建议**：保持独立，仅消除 `_split_items` 重复。

#### 🟡 O5：统一数据库会话管理模式

**现状**：项目中存在两种会话管理模式混用：

```python
# 模式 A：init_db + get_session_local（Worker 3~7 的统计阶段）
init_db(cfg)
with get_session_local()() as session:
    total_rows = repo.count_candidates(...)

# 模式 B：session_scope（Worker 1~2 的全流程，Worker 3~7 的处理阶段）
with session_scope(cfg) as session:
    repo = SomeRepository(session)
```

**优化方案**：统一使用 `session_scope(cfg)`，移除 `init_db` + `get_session_local` 的混用：

```python
# 统一为 session_scope
with session_scope(cfg) as session:
    total_rows = TrialsEthicCommitteeApprovalRepository(session).count_candidates(...)
```

**收益**：代码风格统一，减少 `init_db` 的隐式全局状态依赖。

### 3.3 可复用性提升

#### 🟡 O6：清洗规则数据结构化

**现状**：`_ETHIC_SUFFIXES` 等规则以硬编码 tuple 形式写在代码中，新增/修改规则需要改代码。

**优化方案**：将规则数据外置为 JSON/YAML 配置文件，清洗函数从配置加载规则：

```
utils/
├── rules/
│   ├── cn_pure_suffixes.json
│   ├── cn_eng_mixed_suffixes.json
│   └── eng_pure_suffixes.json
├── name_cn_pure.py
├── name_cn_eng_mixed.py
└── name_eng_pure.py
```

**收益**：规则维护无需改代码，便于非开发人员调整。但需权衡：当前规则与清洗逻辑耦合较深（如长度降序、带空格的 token），外置后仍需在加载时排序。

**当前建议**：暂不外置，待规则稳定后再考虑。

#### 🟢 O7：清洗函数增加单元测试覆盖

**现状**：`utils/` 下的清洗函数虽有详尽的 docstring 示例，但未见对应的单元测试文件。

**优化方案**：为每个清洗模块创建测试文件，覆盖 docstring 中的示例和边界情况：

```
tests/
├── test_name_cn_pure.py
├── test_name_cn_eng_mixed.py
├── test_name_eng_pure.py
└── test_name_none_lang.py
```

**收益**：规则修改后有回归保障，避免清洗逻辑变更导致意外结果。

### 3.4 数据质量优化

#### 🟡 O8：清洗后增加分类一致性校验

**现状**：Worker 4~7 清洗后调用 `classify_name(new_clean_name)` 刷新 `category`，但未校验新分类是否与当前 Worker 的目标分类一致。例如，纯中文清洗后可能变为中英混合，但仍在 `cn_pure_cleansing` Worker 中处理。

**优化方案**：在 `_process_range` 中增加分类一致性检查：

```python
new_category = classify_name(new_clean_name)
if new_category != _CATEGORY:
    # 清洗后分类发生变化，记录日志
    logger.info("  分类变更: id={}, {} -> {}", record_id, _CATEGORY, new_category)
```

**收益**：可发现清洗规则的边界问题，帮助优化分类和清洗逻辑。

#### 🟢 O9：Worker 10 匹配结果增加审计日志

**现状**：`MatchEthicWorker` 匹配成功后直接更新 `clean_name`，无审计记录。

**优化方案**：在 `batch_update_clean_name_and_set_manual` 中记录变更前后值，或写入审计表。

**收益**：便于追溯匹配结果，人工复核时可快速定位。

### 3.5 优化建议优先级总览

| 优先级 | 编号 | 建议                              | 预期收益           | 实施难度 |
| ------ | ---- | --------------------------------- | ------------------ | -------- |
| 🔴高   | O4   | 提取公共模式（仅 `_split_items`） | 消除 6 处重复      | 低       |
| 🟡中   | O1   | ID 列表分片改为索引区间分片       | 降低内存、减少 I/O | 中       |
| 🟡中   | O2   | GroupMergeWorker 增加多线程       | 减少写入耗时       | 中       |
| 🟡中   | O5   | 统一数据库会话管理模式            | 代码风格统一       | 低       |
| 🟡中   | O6   | 清洗规则数据结构化                | 规则维护便捷       | 高       |
| 🟡中   | O8   | 清洗后分类一致性校验              | 发现规则边界问题   | 低       |
| 🟢低   | O3   | 机构匹配索引缓存                  | 减少跨库查询       | 高       |
| 🟢低   | O7   | 清洗函数单元测试                  | 回归保障           | 中       |
| 🟢低   | O9   | 匹配结果审计日志                  | 便于追溯           | 低       |

---

## 附录：修改执行顺序建议

1. **第一批（紧急修复）**：~~M1（main.py 补充 Worker 注册）~~ ✅ 已修复
2. **第二批（安全加固）**：M2（批量写入分批提交，异常跳过）
3. **第三批（代码规范）**：M4（提取 `_split_items`）、M5（函数命名规范化）、M6（清理重复/无效规则）、M7（修正注释）、M8（清理残留标记）
4. **第四批（结构优化）**：M3（ChictrEthicWorker 消除重复）、O5（统一会话管理）
5. **第五批（性能优化）**：O1（索引区间分片）、O2（GroupMerge 多线程）
6. **第六批（质量保障）**：O7（单元测试）、O8（分类一致性校验）
