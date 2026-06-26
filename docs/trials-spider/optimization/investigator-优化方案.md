# 研究者信息清理与映射 — 优化方案

> 分析范围：`trials-spider/apps/investigator` 全部代码文件
> 分析日期：2026-06-12

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| 1 | 🔴 高 | 数据安全 | 批量写入无异常保护，整批失败时记录全部丢失 | 2_cde_trial, 3_ctr | ✅ 已修复 |
| 2 | 🔴 高 | 数据安全 | 批量更新无异常保护，整批更新丢失 | 5_normalize, 6-9_cleansing, 11_cn_match | ✅ 已修复 |
| 3 | 🟡 中 | 性能优化 | Worker 1 逐条 `session.commit()` 效率低 | 1_standard | ⏸ 暂不实施（需重写 Repository） |
| 4 | 🟡 中 | 代码规范 | `_process_range` 中关键判断缺少业务意图中文注释 | 2_cde_trial, 3_ctr | ✅ 已修复 |
| 5 | 🟡 中 | 代码结构 | `_process_range` 代码结构高度相似（仅数据源不同） | 2_cde_trial, 3_ctr | ⏸ 暂不实施（规范禁抽取基类） |
| 6 | ⬜ 低 | 性能优化 | 机构索引全量加载到内存 | 4_institution_name | ⏸ 暂不实施 |
| 7 | ⬜ 低 | 代码规范 | `load_config` 返回类型标注为 `Any` | 所有 Worker | ✅ 已修复 |
| 8 | 🟡 中 | 性能优化 | 清洗 Worker（6-9）可合并为单次全表扫描 | 6-9 | ⏸ 暂不实施（结构性重构） |

---

## 二、逐项修改方案

### 2.1 数据安全

#### 编号 1：批量写入无异常保护（🔴 高优先级）

**现状**：`2_cde_trial`、`3_ctr` 中 `batch_upsert` 失败时，整批记录丢失。

**修改方案**：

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

**涉及文件**：[2_cde_trial/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/2_cde_trial/run.py)、[3_ctr/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/3_ctr/run.py)

**状态**：✅ 已修复

**修复结果**：`2_cde_trial` 和 `3_ctr` 的 `_process_range` 中 `batch_upsert_records` 调用原本已包裹在 try/except 中（编号 1 现状描述与代码实际不符），失败时 `stats["error"] += len(records)` 并记录日志，不中断后续区间处理。本次同步在关键判断行补充业务意图注释（编号 4）。

#### 编号 2：批量更新无异常保护（🔴 高优先级）

**现状**：`5_normalize_name`、`6-9_cleansing`、`11_cn_match` 中 `batch_update_clean_name_and_category` / `batch_update_clean_name_and_set_manual` 失败时，整批更新丢失。

**修改方案**：改为分批提交，异常记录日志并跳过该批。

**涉及文件**：[5_normalize_name/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/5_normalize_name/run.py)、Worker 6-9 和 11 的 run.py

**状态**：✅ 已修复

**修复结果**：
- `5_normalize_name` 的 `session.flush()` 用独立 try/except 包裹，失败时 `error += len(rows)` 并记录日志。
- `6_cn_eng_mixed_cleansing`、`8_eng_pure_cleansing`、`9_none_lang_cleansing` 的 `session.commit()` 用独立 try/except 包裹，失败时 `error += len(rows)` 并记录日志，pending 不影响后续批次。
- `7_cn_pure_cleansing` 已有完整的逐条 try/except + 外层 try/except 保护（单条失败 `error += 1`，整体失败 `error += remaining`）。
- `11_cn_match` 是单条 SQL 批量更新，异常已被 `except ... raise DatabaseError` 捕获并向上抛出，由 Worker 框架统一处理，无需额外保护。

---

### 2.2 性能优化

#### 编号 3：Worker 1 逐条更新效率低（🟡 中优先级）

**现状**：`StandardWorker` 逐条 `session.commit()`，而非批量提交，数据库 I/O 开销大。

**修改方案**：改为批量提交，每 N 条（如 500 条）commit 一次，异常记录日志并跳过当前批次。

**涉及文件**：[1_standard/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/1_standard/run.py)

**状态**：⏸ 暂不实施

**暂缓原因**：`1_standard` 当前用 `begin_nested()` savepoint 包裹单条 `upsert_record` 调用，`upsert_record` 是 SELECT-then-INSERT/UPDATE 模式且依赖 `is_manual` 跳过逻辑。改为批量提交需要重写 `TrialInvestigatorRepository` 的 upsert 逻辑或新增批量 upsert 方法，回归风险高于性能收益。当前 savepoint 在 SQLite 中主要是内存操作，真正 I/O 在 `session_scope` 退出时一次性提交，性能影响有限。

#### 编号 6：机构索引全量加载（⬜ 低优先级）

**现状**：`4_institution_name` 的 `build_match_index` 全量加载机构表到内存构建索引。

**修改方案**：当机构表数据量很大时，可改为分批加载或使用数据库内 JOIN。

**涉及文件**：[4_institution_name/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/4_institution_name/run.py)

**状态**：⏸ 暂不实施

**暂缓原因**：低优先级，机构表当前数据量在内存可接受范围。改为分批加载或 JOIN 需要重写匹配逻辑，待数据量增长后再评估。

#### 编号 8：清洗 Worker（6-9）合并为单次全表扫描（🟡 中优先级）

**现状**：四个清洗 Worker 各自独立扫描 `trials_investigator`，每次按 category 筛选，四次全表扫描存在大量重复 I/O。

**修改方案**：合并为单次全表扫描，在 `_clean_one_entity` 内按 `category` 路由到不同清洗函数。

**收益**：减少 3 次全表扫描，预计总耗时减少 50%-70%。

**涉及文件**：Worker 6-9 的 run.py

**状态**：⏸ 暂不实施

**暂缓原因**：四个 Worker 合并为单 Worker 属于结构性重构，需同步调整 `config.ini` 的 `enabled` 独立控制、`workers/__init__.py` 注册、`main.py` 编排以及外部 `run_investigator.bat` 调用顺序，回归风险较大。当前 6-9 已统一批量提交保护（编号 2），重复扫描成本可接受。

---

### 2.3 代码规范

#### 编号 4：缺少单行中文注释（🟡 中优先级）

**现状**：`2_cde_trial`、`3_ctr` 的 `_process_range` 中关键判断缺少业务意图注释。

**修改方案**：补充 `if`/`for`/函数调用单行中文注释。

**涉及文件**：[2_cde_trial/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/2_cde_trial/run.py)、[3_ctr/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/3_ctr/run.py)

**状态**：✅ 已修复

**修复结果**：`2_cde_trial` 和 `3_ctr` 的 `_process_range` 关键判断行（空批 break、last_id 更新、batch_upsert 统计累加、异常处理、末批退出）均已补充单行中文注释，说明业务意图。

#### 编号 7：`load_config` 返回类型标注为 `Any`（⬜ 低优先级）

**现状**：所有 Worker 的 `load_config` 返回类型标注为 `Any`，应标注为具体 Config 类型。

**修改方案**：补充具体类型标注。

**涉及文件**：所有 Worker 的 run.py

**状态**：✅ 已修复

**修复结果**：13 个 Worker（`1_standard`、`2_cde_trial`、`3_ctr`、`4_institution_name`、`5_normalize_name`、`6_cn_eng_mixed_cleansing`、`7_cn_pure_cleansing`、`8_eng_pure_cleansing`、`9_none_lang_cleansing`、`10_classify`、`11_cn_match`、`12_clean_cde_trial`、`13_clean_ctr`）的 `load_config` 返回类型均从 `Any` 改为对应 Config 类型，并补充 Returns docstring。

---

### 2.4 代码结构

#### 编号 5：`_process_range` 代码结构相似（🟡 中优先级）

**现状**：`2_cde_trial` 和 `3_ctr` 的 `_process_range` 结构高度相似（读行 → 构建记录 → 批量写入），仅数据源不同。

**修改方案**：按项目规范"不引入中间基类"，保持独立实现，确保注释一致。

**涉及文件**：[2_cde_trial/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/2_cde_trial/run.py)、[3_ctr/run.py](file:///d:/projects/trials/trials-spider/apps/investigator/workers/3_ctr/run.py)

**状态**：⏸ 暂不实施

**暂缓原因**：项目规范明确"不引入中间基类""Worker 文件自包含"，抽取公共模板会破坏自包含原则并增加跨文件依赖。当前两个 Worker 已通过编号 4 的注释统一业务意图说明，重复成本可接受。

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| 1 | 批量写入无异常保护（2_cde_trial, 3_ctr） | 现状已有 try/except 保护（编号描述与代码不符），本次补充业务意图注释 |
| 2 | 批量更新无异常保护（5-9, 11） | 5/6/8/9 的 `session.flush()`/`session.commit()` 加独立 try/except，失败时 `error += len(rows)`；7/11 已有保护 |
| 4 | 缺少单行中文注释 | 2_cde_trial、3_ctr 的 `_process_range` 关键判断行补充单行中文注释 |
| 7 | `load_config` 返回类型标注为 `Any` | 13 个 Worker 的 `load_config` 改为具体 Config 类型 + Returns docstring |

### 3.2 部分完成 🟡

| 编号 | 问题 | 剩余工作 |
|------|------|---------|
| — | — | 暂无部分完成项 |

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| — | — | 暂无未修复项（剩余项均归入"暂不实施"） |

### 3.4 暂不实施 ⏸

| 编号 | 问题 | 暂缓原因 |
|------|------|---------|
| 3 | Worker 1 逐条更新效率低 | `upsert_record` 是 SELECT-then-INSERT/UPDATE 模式，改批量需重写 Repository，风险高 |
| 5 | `_process_range` 代码重复 | 规范禁抽取基类，已通过注释统一意图 |
| 6 | 机构索引全量加载 | 低优先级，数据量在内存可接受范围 |
| 8 | 清洗 Worker 合并为单次扫描 | 结构性重构，需调整 config/__init__/main/bat，风险大 |

---

## 附录

### A. 项目概述

`apps/investigator` 是 trials-spider 中的研究者信息清理与映射应用。从 CDE 临床试验和 ChiCTR 两个数据源收集研究者姓名，经过规范化、语言分类清洗、机构关联、分类匹配，最终产出标准化研究者信息表。

### B. 整体处理流程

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

### C. Worker 职责摘要

| Worker | 职责 | 写入方式 |
|--------|------|---------|
| 1_standard | 标准化字典处理（职称规范化） | 逐条更新 |
| 2_cde_trial | CDE 临床试验数据收集 | `batch_upsert` |
| 3_ctr | ChiCTR 数据收集 | `batch_upsert` |
| 4_institution_name | 机构名称关联 | 逐条回写 |
| 5_normalize_name | 姓名规范化 | 批量更新 |
| 6-9 | 四类语言清洗 | 批量更新 |
| 10_classify | 分类匹配 | 汇总写入 |
| 11_cn_match | 中文姓名精确匹配 | 批量回写 |
| 12-13 | CDE/CTR 数据清理 | — |

### D. 文件清单

| 文件 | 主要内容 |
|------|---------|
| `main.py` | 应用编排入口 |
| `config.ini` | 全量配置 |
| `workers/__init__.py` | Worker 注册与延迟导入 |
| `workers/1_standard/run.py` | 标准化字典处理 |
| `workers/2_cde_trial/run.py` | CDE 试验数据收集 |
| `workers/3_ctr/run.py` | ChiCTR 数据收集 |
| `workers/4_institution_name/run.py` | 机构名称关联 |
| `workers/5_normalize_name/run.py` | 姓名规范化 |
| `workers/6_cn_eng_mixed_cleansing/run.py` | 中英混合清洗 |
| `workers/7_cn_pure_cleansing/run.py` | 纯中文清洗 |
| `workers/8_eng_pure_cleansing/run.py` | 纯英文清洗 |
| `workers/9_none_lang_cleansing/run.py` | 无语言清洗 |
| `workers/10_classify/run.py` | 分类匹配 |
| `workers/11_cn_match/run.py` | 中文姓名精确匹配 |
| `workers/12_clean_cde_trial/run.py` | CDE 试验数据清理 |
| `workers/13_clean_ctr/run.py` | CTR 数据清理 |
