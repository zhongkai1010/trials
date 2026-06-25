# 研究者信息清理与映射

> 分析范围：`trials-spider/apps/investigator` 全部代码文件
> 分析日期：2026-06-12

---

## 第一部分：项目全面分析

### 1.1 项目概述

`apps/investigator` 是 trials-spider 中的研究者信息清理与映射应用。从 CDE 临床试验和 ChiCTR 两个数据源收集研究者姓名，经过规范化、语言分类清洗、机构关联、分类匹配，最终产出标准化研究者信息表。

### 1.2 整体处理流程

```
1_standard            → 标准化字典处理（女/副/教授等职称规范化）
2_cde_trial           → 从 CDE 临床试验库收集研究者信息
3_ctr                 → 从 ChiCTR 库收集研究者信息
4_institution_name    → 关联机构名称
5_normalize_name      → 姓名规范化
6_cn_eng_mixed_cleansing → 清洗中英混合姓名
7_cn_pure_cleansing      → 清洗纯中文姓名
8_eng_pure_cleansing     → 清洗纯英文姓名
9_none_lang_cleansing    → 清洗无语言姓名
10_classify            → 分类匹配
11_cn_match            → 中文姓名精确匹配
12_clean_cde_trial     → 清理 CDE 试验数据
13_clean_ctr           → 清理 CTR 数据
```

### 1.3 main.py 编排逻辑

[main.py](file:///d:/projects/trials/trials-spider/apps/investigator/main.py) 按顺序导入 13 个 Worker 类，通过 `run_standard_pipeline` 依次执行。

### 1.4 各 Worker 详细分析

#### Worker 1: StandardWorker（1_standard）

- **职责**：标准化字典处理，规范化职称（女/副/教授等）
- **流程**：加载标准字典 → 逐条处理记录 → 更新规范化字段
- **写入方式**：逐条更新

#### Worker 2: CdeTrialWorker（2_cde_trial）

- **职责**：从 CDE 临床试验数据库收集研究者信息
- **数据流**：`cde_trial_investigator` → `trials_investigator`
- **多线程**：按索引区间分片，多线程并行处理
- **写入方式**：`batch_upsert` 批量写入

#### Worker 3: CtrWorker（3_ctr）

- **职责**：从 ChiCTR 数据库收集研究者信息
- **数据流**：`ctr_trial_investigator` + `ctr_trial_detail` → `trials_investigator`
- **多线程**：按索引区间分片，多线程并行处理
- **写入方式**：`batch_upsert` 批量写入

#### Worker 4: InstitutionNameWorker（4_institution_name）

- **职责**：关联机构名称，通过 `clean_name` 匹配 `trials_institution` 表
- **流程**：读取候选记录 → 构建机构索引 → 多线程匹配 → 回写
- **多线程**：20 线程，共享只读机构索引

#### Worker 5: NormalizeNameWorker（5_normalize_name）

- **职责**：对姓名做规范化处理（`normalize_name`），再分类（`classify_name`）
- **流程**：加载配置 → 统计 → 划分区间 → 多线程处理 → 汇总
- **写入方式**：批量更新 `clean_name` 和 `category`

#### Worker 6-9: 四类语言清洗 Worker

| Worker | category | 清洗函数 |
|--------|----------|---------|
| CnEngMixedCleansingWorker | cn_eng_mixed | `clean_cn_eng_mixed_name` |
| CnPureCleansingWorker | cn_pure | `clean_cn_pure_name` |
| EngPureCleansingWorker | eng_pure | `clean_eng_pure_name` |
| NoneLangCleansingWorker | none_lang | `clean_none_lang_name`（返回空串） |

四个 Worker 结构高度相似，按 category 筛选后多线程清洗。

#### Worker 10: ClassifyWorker（10_classify）

- **职责**：对记录做分类匹配，将相似姓名归组
- **流程**：读取候选 → 多线程分类 → 汇总写入

#### Worker 11: CnMatchWorker（11_cn_match）

- **职责**：中文姓名精确匹配，通过 aliases 索引匹配
- **流程**：预加载别名索引 → 按 id 范围多线程 → 精确匹配 → 回写

#### Worker 12: CleanCdeTrialWorker（12_clean_cde_trial）

- **职责**：清理 CDE 试验数据中的噪声研究者记录
- **流程**：按规则匹配噪声模式，标记或删除无效记录

#### Worker 13: CleanCtrWorker（13_clean_ctr）

- **职责**：清理 CTR 数据中的噪声研究者记录
- **流程**：与 Worker 12 类似，针对 ChiCTR 数据源

---

## 第二部分：缺陷与问题识别

### 2.1 Worker 规范合规性检查

#### ✅ 合规项

| 检查项 | 结果 |
|--------|------|
| 所有 Worker 继承 BaseWorker | ✅ 全部合规 |
| 均有 Config dataclass | ✅ 全部合规 |
| 步骤编排使用 `with self.step(n, desc)` | ✅ 全部合规 |
| 多线程使用 `split_task_ranges` + `run_thread_pool` + `@staticmethod` | ✅ 全部合规 |
| 无 `def run()` 兼容入口 | ✅ 全部合规 |
| 无独立 `task.py` | ✅ 全部合规 |
| 无 `_Holder` 间接提交 | ✅ 全部合规 |
| 数据库访问走 Repository | ✅ 全部合规 |
| `__init__.py` 注册完整 | ✅ 合规 |
| `main.py` 编排正确 | ✅ 合规 |

#### ⚠️ 不合规/待改进项

| # | 检查项 | 涉及 Worker | 问题描述 | 优先级 |
|---|--------|------------|---------|--------|
| 1 | 批量写入分批提交，异常跳过 | 2_cde_trial, 3_ctr | `batch_upsert` 无异常保护；整批失败时所有记录丢失 | 高 |
| 2 | 批量写入分批提交，异常跳过 | 5_normalize, 6-9_cleansing | `batch_update_clean_name_and_category` 无异常保护 | 高 |
| 3 | 批量写入分批提交，异常跳过 | 11_cn_match | `batch_update_clean_name_and_set_manual` 无异常保护 | 高 |
| 4 | Worker 1 逐条更新效率低 | 1_standard | 逐条 `session.commit()` 而非批量提交 | 中 |
| 5 | run.py 中 if/for 缺少单行中文注释 | 2_cde_trial, 3_ctr | `_process_range` 中关键判断缺少业务意图注释 | 中 |
| 6 | `load_config` 返回类型为 `Any` | 所有 Worker | 应标注为具体 Config 类型 | 低 |

### 2.2 代码缺陷与潜在问题

#### 缺陷 1：Worker 2/3 批量写入无异常保护（高优先级）

**涉及**：[2_cde_trial/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/2_cde_trial/run.py)、[3_ctr/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/3_ctr/run.py)

**问题**：`batch_upsert` 失败时，整批记录丢失。

**建议**：

```python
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
        logger.warning("  批次写入失败，跳过该批 %d 条: %s", len(batch), exc)
        stats["error"] += len(batch)
```

#### 缺陷 2：Worker 5-9/11 批量写入无异常保护（高优先级）

**涉及**：[5_normalize_name/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/5_normalize_name/run.py) 及同类 Worker

**问题**：`batch_update_clean_name_and_category` / `batch_update_clean_name_and_set_manual` 失败时，整批更新丢失。

**建议**：同上，改为分批提交，异常记录日志并跳过该批。

#### 缺陷 3：Worker 1 逐条更新效率低（中优先级）

**涉及**：[1_standard/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/1_standard/run.py)

**问题**：`StandardWorker` 逐条 commit，效率低。

**建议**：改为批量提交，每 N 条 commit 一次，异常记录日志并跳过当前批次。

#### 缺陷 4：Worker 2_cde_trial/3_ctr 中 `_process_range` 代码结构相似（中优先级）

**涉及**：[2_cde_trial/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/2_cde_trial/run.py)、[3_ctr/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/3_ctr/run.py)

**问题**：两个 Worker 的 `_process_range` 结构高度相似（读行 → 构建记录 → 批量写入），仅数据源不同。

**建议**：考虑提取公共处理逻辑，但按项目规范"不引入中间基类"，保持独立实现，确保注释一致。

#### 缺陷 5：Worker 4 机构索引全量加载（低优先级）

**涉及**：[4_institution_name/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/4_institution_name/run.py)

**问题**：`build_match_index` 全量加载机构表到内存构建索引。

**建议**：当机构表数据量很大时，可改为分批加载或使用数据库内 JOIN。

### 2.3 问题汇总表

| # | 问题 | 优先级 | 涉及 Worker | 修改建议 |
|---|------|--------|------------|---------|
| 1 | 批量写入无异常保护 | 高 | 2_cde_trial, 3_ctr | 增加异常日志跳过逻辑 |
| 2 | 批量写入无异常保护 | 高 | 5_normalize, 6-9_cleansing, 11_cn_match | 增加异常日志跳过逻辑 |
| 3 | Worker 1 逐条更新效率低 | 中 | 1_standard | 改为批量提交 |
| 4 | 缺少单行中文注释 | 中 | 2_cde_trial, 3_ctr | 补充 if/for/函数调用注释 |
| 5 | `_process_range` 代码重复 | 中 | 2_cde_trial, 3_ctr | 保持独立，确保注释一致 |
| 6 | 机构索引全量加载 | 低 | 4_institution_name | 分批加载或 JOIN |
| 7 | `load_config` 返回类型标注为 `Any` | 低 | 所有 Worker | 标注为具体 Config 类型 |

---

## 第三部分：优化提效建议

### 3.1 性能优化

#### 优化 1：Worker 1 改为批量提交（中优先级）

**现状**：`StandardWorker` 逐条 commit。

**方案**：改为批量提交，每 N 条（如 500 条）commit 一次，异常记录日志并跳过当前批次。

**收益**：减少数据库 I/O，提升处理速度。

#### 优化 2：Worker 5-9 清洗 Worker 合并为单次扫描（中优先级）

**现状**：四个清洗 Worker 各自独立扫描 `trials_investigator`，每次按 category 筛选。

**方案**：合并为单次全表扫描，在 `_clean_one_entity` 内按 `category` 路由到不同清洗函数。

**收益**：减少 3 次全表扫描，预计总耗时减少 50%-70%。

### 3.2 优化建议优先级排序

| 优先级 | 优化项 | 预期收益 | 实施难度 | 风险 |
|--------|--------|---------|---------|------|
| 高 | 1. 批量写入增加异常保护（2_cde_trial, 3_ctr） | 数据安全性提升 | 低 | 低 |
| 高 | 2. 批量写入增加异常保护（5-9, 11） | 数据安全性提升 | 低 | 低 |
| 中 | 3. Worker 1 改为批量提交 | 处理速度提升 | 低 | 低 |
| 中 | 4. 清洗 Worker 合并为单次扫描 | 耗时减少 50%-70% | 中 | 需调整 config 和 main.py |
| 中 | 5. 补充单行中文注释 | 可读性提升 | 低 | 无 |
| 低 | 6. 机构索引分批加载 | 内存占用降低 | 中 | 低 |
| 低 | 7. `load_config` 类型标注 | 类型安全性 | 低 | 无 |

---

## 附录：文件清单与行数统计

| 文件 | 行数 | 主要内容 |
|------|------|---------|
| `main.py` | — | 应用编排入口 |
| `config.ini` | — | 全量配置 |
| `workers/__init__.py` | — | Worker 注册与延迟导入 |
| `workers/1_standard/run.py` | — | 标准化字典处理 |
| `workers/2_cde_trial/run.py` | — | CDE 试验数据收集 |
| `workers/3_ctr/run.py` | — | ChiCTR 数据收集 |
| `workers/4_institution_name/run.py` | — | 机构名称关联 |
| `workers/5_normalize_name/run.py` | — | 姓名规范化 |
| `workers/6_cn_eng_mixed_cleansing/run.py` | — | 中英混合清洗 |
| `workers/7_cn_pure_cleansing/run.py` | — | 纯中文清洗 |
| `workers/8_eng_pure_cleansing/run.py` | — | 纯英文清洗 |
| `workers/9_none_lang_cleansing/run.py` | — | 无语言清洗 |
| `workers/10_classify/run.py` | — | 分类匹配 |
| `workers/11_cn_match/run.py` | — | 中文姓名精确匹配 |
| `workers/12_clean_cde_trial/run.py` | — | CDE 试验数据清理 |
| `workers/13_clean_ctr/run.py` | — | CTR 数据清理 |