# 申办方名称清理与标准化 — 优化方案

> 分析范围：`trials-spider/apps/company` 全部代码文件
> 分析日期：2026-06-12

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| 1 | 🔴 高 | 数据安全 | 批量写入无异常保护，整批失败时记录全部丢失 | 1_cde, 2_cde_trial | ✅ 已修复 |
| 2 | 🔴 高 | 数据安全 | GroupMerge 批量写入无异常保护 | 8_group_merge | ✅ 已修复 |
| 3 | 🟡 中 | 性能优化 | NMPA Worker 先全量拉取再处理，内存占用高 | 9_cn_match_nmpa | ⏸ 暂不实施（需大改 nmpa_datasearch） |
| 4 | 🟡 中 | 代码规范 | 清洗 Worker 缺少单行中文注释 | 4-7, 10 | ✅ 已修复 |
| 5 | 🟡 中 | 代码规范 | `inserted` 语义在清洗场景不准确 | 4-7 | ✅ 已修复 |
| 6 | ⬜ 低 | 代码规范 | 清洗 Worker category 更新策略不统一 | 4-7 | ✅ 已修复 |
| 7 | ⬜ 低 | 性能优化 | `_build_default_event_date_map` 两次查询 | 1_cde | ✅ 已修复 |
| 8 | ⬜ 低 | 代码规范 | `load_config` docstring 不完整 | 4-8 | ✅ 已修复 |
| 9 | ⬜ 低 | 代码结构 | `name_none_lang.py` 仅 28 行可内联到 Worker | 7 | ✅ 已修复 |
| 10 | ⬜ 低 | 代码规范 | `_submit` 闭包参数过多（12 个） | 1_cde | ⏸ 暂不实施（规范建议不过度抽象） |
| 11 | ⬜ 低 | 代码规范 | 函数排序不完全符合自顶向下 | 1_cde, nmpa_datasearch.py | 🟡 部分完成（1_cde 已符合；nmpa_datasearch 随 3/14 跳过） |
| 12 | 🔴 高 | 性能优化 | 清洗 Worker（4-7）可合并为单次全表扫描 | 4-7 | ⏸ 暂不实施（结构性重构，风险大） |
| 13 | 🟡 中 | 代码结构 | 抽取清洗 Worker 公共 `_process_range` 模板 | 3-7, 10 | ⏸ 暂不实施（规范禁抽取基类） |
| 14 | ⬜ 低 | 代码结构 | `nmpa_datasearch.py`（~1460 行）可拆分 | nmpa_datasearch.py | ⏸ 暂不实施（需大量 import 调整） |

---

## 二、逐项修改方案

### 2.1 数据安全

#### 编号 1：批量写入无异常保护（🔴 高优先级）

**现状**：`1_cde`、`2_cde_trial` 中 `_flush_upsert_batch` 调用 `repo.batch_upsert(pending)` 时无异常保护，整批记录（最多 1000 条）全部丢失，无法追溯哪些记录失败。

**修改方案**：

```python
@staticmethod
def _flush_upsert_batch(repo, pending, stats, cfg, logger=None):
    if not pending:
        return
    try:
        stats["inserted"] += repo.batch_upsert(
            pending,
            max_retries=max(1, cfg.db_max_retries),
            retry_delay=max(0.0, cfg.db_retry_delay),
        )
    except Exception:
        logger.warning("  批次写入失败，跳过该批 %d 条记录", len(pending))
        stats["error"] += len(pending)
    pending.clear()
```

**涉及文件**：[1_cde/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/1_cde/run.py)、[2_cde_trial/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/2_cde_trial/run.py)

**状态**：✅ 已修复

**修复结果**：`1_cde` 和 `2_cde_trial` 的 `_flush_upsert_batch` 已加入 try/except 保护，批次写入失败时记录日志（`logger.exception`）并将该批条数累加到 `stats["error"]`，pending 清空继续后续批次；`_flush_upsert_batch` 新增 `logger` 参数，`_process_range` 的两处调用均已传入。

#### 编号 2：GroupMerge 批量写入无异常保护（🔴 高优先级）

**现状**：`8_group_merge` 中 `batch_upsert_standard(pending)` 失败时整批记录丢失。当前仅在 `except` 中 `error += 1`，但该 `except` 包裹的是单条 `pending.append` + 批量提交逻辑，实际批量提交在循环外。

**修改方案**：将批量提交逻辑改为分批提交，异常记录日志并跳过该批。

**涉及文件**：[8_group_merge/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/8_group_merge/run.py)

**状态**：✅ 已修复

**修复结果**：`8_group_merge` 的 `batch_upsert_standard` 调用已用独立 try/except 包裹，批次失败时 `error += len(pending)` 并记录日志，pending 清空继续；末批提交同样加保护。

---

### 2.2 性能优化

#### 编号 3：NMPA Worker 全量拉取再处理（🟡 中优先级）

**现状**：`9_cn_match_nmpa` 的 `_process_range` 先将整个 id 区间的记录全部拉入内存（`chunk.extend(rows)`），再交给 `process_nmpa_company_match_rows` 处理。当候选记录量大时（如数万条），单线程内存占用较高。

**修改方案**：改为流式处理——每拉取一批 `_BATCH_SIZE` 条记录就交给 NMPA 匹配处理，处理完再拉下一批。浏览器会话可跨批复用，内存占用也更可控。

**涉及文件**：[9_cn_match_nmpa/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/9_cn_match_nmpa/run.py)

**状态**：⏸ 暂不实施

**暂缓原因**：流式改造需对 `nmpa_datasearch.py` 的 `process_nmpa_company_match_rows` 做较大调整（浏览器会话跨批复用、批间状态保存等），与编号 14 的拆分改造耦合。当前内存占用尚在可接受范围，待数据量进一步增长或与编号 14 一并实施。

#### 编号 7：`_build_default_event_date_map` 两次查询（⬜ 低优先级）

**现状**：先查询全部 `cde_default.accept_id`，再分 chunk 查 `cde_accept`。当 `cde_default` 表很大时，全量加载 accept_id 到内存可能较慢。

**修改方案**：已复用 `CDEAcceptRepository.get_acceptance_date_map()` 统一按 accept_id 分批查询受理日期，移除 Worker 内手写 chunk 查询逻辑。后续如数据继续增大可进一步改为 JOIN/流式查询。

**涉及文件**：[1_cde/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/1_cde/run.py)

**状态**：✅ 已修复

#### 编号 12：清洗 Worker（4-7）合并为单次全表扫描（🔴 高优先级）

**现状**：四个清洗 Worker 各自独立扫描 `trials_company_name`，每次都按 category 筛选并做 id 范围划分。对于同一张表，四次全表扫描存在大量重复 I/O。

**修改方案**：将 Worker 4-7 合并为一个 `CleansingWorker`，单次扫描 `trials_company_name`，在 `_clean_one_entity` 内按 `category` 路由到不同清洗函数：

```python
_CATEGORY_CLEAN_FN: dict[str, Callable[[str], str]] = {
    "cn_eng_mixed": clean_cn_eng_mixed_name,
    "cn_pure": clean_cn_pure_name,
    "eng_pure": clean_eng_pure_name,
    "none_lang": clean_none_lang_name,
}

@staticmethod
def _clean_one_entity(row, logger):
    category = str(getattr(row, "category") or "")
    clean_fn = _CATEGORY_CLEAN_FN.get(category)
    if not clean_fn:
        return "skipped"
    old_clean_name = str(getattr(row, "clean_name") or "")
    if not old_clean_name.strip():
        return "skipped"
    new_clean_name = clean_fn(old_clean_name)
    if new_clean_name == old_clean_name:
        return "skipped"
    setattr(row, "clean_name", new_clean_name)
    new_category = classify_name(new_clean_name)
    if new_category != category:
        setattr(row, "category", new_category)
    return "inserted"
```

**收益**：减少 3 次全表扫描，预计总耗时减少 50%-70%。

**风险**：需确保 `config.ini` 中四个节的 `enabled` 仍可独立控制。

**涉及文件**：Worker 4-7 的 run.py

**状态**：⏸ 暂不实施

**暂缓原因**：四个 Worker 合并为单 Worker 属于结构性重构，需同步调整 `config.ini` 的 `enabled` 独立控制、`workers/__init__.py` 注册、`main.py` 编排以及外部 `run_company.bat` 调用顺序，回归风险较大。当前 4-7 已统一清洗策略（编号 6）和注释（编号 4），重复扫描的成本可接受。

---

### 2.3 代码规范

#### 编号 4：清洗 Worker 缺少单行中文注释（🟡 中优先级）

**现状**：Worker 4-7 和 Worker 10 的 `_process_range` 中，`while last_id < end_id:`、`for row in entities:`、`session.flush()` 等关键行缺少业务意图注释。

**修改方案**：补充 `if`/`for`/函数调用单行中文注释。

**涉及文件**：Worker 4-7、10 的 run.py

**状态**：✅ 已修复

**修复结果**：`4_cn_eng_mixed_cleansing`、`5_cn_pure_cleansing`、`6_eng_pure_cleansing`、`7_none_lang_cleansing`、`10_cn_match` 的 `_process_range` 关键行（keyset 分页条件、候选集迭代、批量 flush、进度回调等）均已补充单行中文注释，说明业务意图。

#### 编号 5：`inserted` 语义在清洗场景不准确（🟡 中优先级）

**现状**：清洗 Worker 中 `_clean_one_entity` 对"有变更"的记录返回 `"inserted"`，但实际操作是 `UPDATE` 而非 `INSERT`。统计口径 `inserted` 在清洗场景下语义为"已更新"，与 Worker 1/2 的"新插入"含义不同，容易造成汇总日志误解。

**修改方案**：在 Worker 类 docstring 或步骤日志中明确说明 `inserted` 在清洗场景下表示"已更新/已变更"的记录数；或考虑在统计 dict 中增加 `"updated"` 字段与 `"inserted"` 区分。

**涉及文件**：Worker 4-7 的 run.py

**状态**：✅ 已修复

**修复结果**：4-7 四个清洗 Worker 的类 docstring 均已补充说明：`inserted` 统计口径在该 Worker 场景下表示"已变更/已更新"的记录数（实际为 UPDATE），与 `1_cde`/`2_cde_trial` 的"新插入"（INSERT）含义不同。采用 docstring 说明方案，未新增 `updated` 字段以避免影响下游统计口径一致性。

#### 编号 6：清洗 Worker category 更新策略不统一（⬜ 低优先级）

**现状**：`CnPureCleansingWorker` 清洗后调用 `classify_name` 更新了 `category`，`CnEngMixedCleansingWorker` 也更新 category，但 `EngPureCleansingWorker` 和 `NoneLangCleansingWorker` 不更新 category，行为不统一。

**修改方案**：统一四个清洗 Worker 的 category 更新策略——推荐全部更新，因为清洗可能改变名称的语言组成。

**涉及文件**：Worker 4-7 的 run.py

**状态**：✅ 已修复

**修复结果**：`6_eng_pure_cleansing` 和 `7_none_lang_cleansing` 的 `_clean_one_entity` 已新增 `from common.name_classify import classify_name` 调用，清洗后用 `classify_name(new_clean_name)` 重算 `category`，与 4/5 行为对齐。判定变更条件从"仅 clean_name 变"改为"clean_name 或 category 任一变"。

#### 编号 8：`load_config` docstring 不完整（⬜ 低优先级）

**现状**：Worker 4-8 的 `load_config` 缺少 Returns 说明。

**修改方案**：补充 Returns 说明。

**涉及文件**：Worker 4-8 的 run.py

**状态**：✅ 已修复

**修复结果**：`4_cn_eng_mixed_cleansing`、`5_cn_pure_cleansing`、`6_eng_pure_cleansing`、`7_none_lang_cleansing`、`8_group_merge` 的 `load_config` 均已补充 docstring，说明配置加载来源（`config.ini` 对应节）和 Returns 字段含义。

#### 编号 10：`_submit` 闭包参数过多（⬜ 低优先级）

**现状**：`1_cde` 中 `_submit` 向 `_process_range` 传递了 12 个参数，可读性较差。

**修改方案**：可将部分参数打包为 dataclass 或 NamedTuple，或保持现状。

**涉及文件**：[1_cde/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/1_cde/run.py)

**状态**：⏸ 暂不实施

**暂缓原因**：项目规范建议"不过度抽象"，将 12 个参数打包为 dataclass 会引入额外类型定义且需修改 `_process_range` 签名，回归成本高于可读性收益。当前调用点参数顺序稳定，保持现状。

#### 编号 11：函数排序不完全符合自顶向下（⬜ 低优先级）

**现状**：`1_cde` 中 `load_config`（高层）在文件中间偏上位置，`_build_*`（底层）在下方，但 `__main__` 块在最后，整体排序不完全符合自顶向下。`nmpa_datasearch.py` 中 `process_nmpa_company_match_rows`（顶层入口）在文件末尾，不符合规范。

**修改方案**：调整为自顶向下排序。

**涉及文件**：[1_cde/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/1_cde/run.py)、[nmpa_datasearch.py](file:///d:/projects/trials/trials-spider/apps/company/utils/nmpa_datasearch.py)

**状态**：🟡 部分完成

**修复结果**：`1_cde/run.py` 的函数排序已符合自顶下规范（`load_config` → `_execute_steps` → `_run_thread_collect` → `_process_range` → `_build_*`）。

**剩余工作**：`nmpa_datasearch.py` 的 `process_nmpa_company_match_rows`（顶层入口）仍在文件末尾，需随编号 14 的拆分一并调整。

---

### 2.4 代码结构

#### 编号 9：`name_none_lang.py` 可内联到 Worker（⬜ 低优先级）

**现状**：`name_none_lang.py` 仅 28 行，函数体 `return ""`。

**修改方案**：将 `clean_none_lang_name` 内联到 `7_none_lang_cleansing/run.py` 中，移除独立模块。

**涉及文件**：[utils/name_none_lang.py](file:///d:/projects/trials/trials-spider/apps/company/utils/name_none_lang.py)、[7_none_lang_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/7_none_lang_cleansing/run.py)

**状态**：✅ 已修复

**修复结果**：`utils/name_none_lang.py` 已删除；`clean_none_lang_name` 函数已内联为 `7_none_lang_cleansing/run.py` 的模块级 `_clean_none_lang_name` 函数，调用处同步更新。

#### 编号 13：抽取清洗 Worker 公共 `_process_range` 模板（🟡 中优先级）

**现状**：Worker 3-7 和 Worker 10 的 `_process_range` 结构几乎完全相同（keyset 分页 + 逐条处理 + flush），约 5 × 30 行 = 150 行重复代码。

**修改方案**：根据项目规范"不引入中间基类"，不建议抽取基类。但可以在 `common/` 或 `utils/` 中提供一个**纯函数**来封装通用的 keyset 分页 + 逐条处理 + flush 逻辑。需评估是否违反"Worker 文件自包含"原则。

**涉及文件**：Worker 3-7、10 的 run.py

**状态**：⏸ 暂不实施

**暂缓原因**：项目规范明确"不引入中间基类""Worker 文件自包含"，抽取公共纯函数会破坏自包含原则并增加跨文件依赖。当前 5 个 Worker 的 `_process_range` 已通过编号 4 的注释明确业务意图，重复成本可接受。

#### 编号 14：`nmpa_datasearch.py` 拆分（⬜ 低优先级）

**现状**：`nmpa_datasearch.py` 约 1460 行，混合了底层浏览器步骤、HTML 解析、地址推算、批量匹配编排等多种职责。

**修改方案**：拆分为 2-3 个模块：

| 模块 | 职责 |
|------|------|
| `nmpa_browser.py` | 浏览器步骤（`_open_target_page`、`_click_*`、`NmpaDatasearchBrowser` 类） |
| `nmpa_parse.py` | HTML 解析（`_NmpaDetailTableParser`、`parse_nmpa_detail_html`、地址推算） |
| `nmpa_match.py` | 批量匹配编排（`process_nmpa_company_match_rows`、`_finish_*` 系列） |

**涉及文件**：[utils/nmpa_datasearch.py](file:///d:/projects/trials/trials-spider/apps/company/utils/nmpa_datasearch.py)

**状态**：⏸ 暂不实施

**暂缓原因**：拆分需大量调整 import 路径，并需同步修改 `9_cn_match_nmpa/run.py` 和外部调用方。文件目前功能稳定、单测覆盖不足，拆分回归风险高于收益。待编号 3 的流式改造一并实施。

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| 1 | 批量写入无异常保护（1_cde, 2_cde_trial） | `_flush_upsert_batch` 加 try/except，新增 `logger` 参数；失败时 `error += len(pending)` 并记录日志 |
| 2 | GroupMerge 批量写入无异常保护 | `batch_upsert_standard` 两处调用（循环内 + 末批）独立 try/except，失败时 `error += len(pending)` |
| 4 | 清洗 Worker 缺少单行中文注释 | Worker 4-7、10 的 `_process_range` 关键行补充单行中文注释 |
| 5 | `inserted` 语义不准确 | Worker 4-7 类 docstring 补充 `inserted` 表示"已变更/已更新"语义说明 |
| 6 | category 更新策略不统一 | Worker 6/7 新增 `classify_name` 调用，清洗后统一重算 category |
| 7 | `_build_default_event_date_map` 两次查询 | 已复用 `CDEAcceptRepository.get_acceptance_date_map()` 分批查询，移除 Worker 内手写 chunk 逻辑 |
| 8 | `load_config` docstring 不完整 | Worker 4-8 的 `load_config` 补充 docstring 和 Returns 说明 |
| 9 | `name_none_lang.py` 可内联 | 删除 `utils/name_none_lang.py`，函数内联为 `7_none_lang_cleansing/run.py` 模块级 `_clean_none_lang_name` |

### 3.2 部分完成 🟡

| 编号 | 问题 | 剩余工作 |
|------|------|---------|
| 11 | 函数排序不完全符合自顶向下 | `1_cde/run.py` 已符合自顶向下；`nmpa_datasearch.py` 的 `process_nmpa_company_match_rows` 仍在文件末尾，随编号 14 一并调整 |

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| — | — | 暂无未修复项（剩余项均归入"暂不实施"） |

### 3.4 暂不实施 ⏸

| 编号 | 问题 | 暂缓原因 |
|------|------|---------|
| 3 | NMPA Worker 全量拉取再处理 | 需大改 `nmpa_datasearch.py`，与编号 14 耦合，待一并实施 |
| 10 | `_submit` 闭包参数过多 | 规范建议"不过度抽象"，保持现状 |
| 12 | 清洗 Worker 合并为单次全表扫描 | 结构性重构，需调整 config.ini/__init__/main.py/bat，风险大 |
| 13 | 抽取清洗 Worker 公共处理模板 | 违反"Worker 自包含"原则，已通过编号 4 注释明确意图 |
| 14 | `nmpa_datasearch.py` 拆分 | 需大量 import 调整，回归风险高于收益，待编号 3 一并实施 |

---

## 附录

### A. 项目概述

`apps/company` 是 trials-spider 中的申办方（企业/机构）名称清洗与标准化应用。从 CDE 药品审评和 CDE 临床试验两个外部数据源收集原始申办方名称，经过规范化、语言分类清洗、分组聚合、NMPA 匹配和 aliases 匹配，最终产出标准化企业名称表。

### B. 整体处理流程

```
1_cde          → 从 spider-cde.db 各业务表收集企业名称 → trials_company_name
2_cde_trial    → 从 spider-cde-trial.db 收集申办方名称 → trials_company_name
3_normalize_name → 对 trials_company_name 做 clean_name 规范化
4_cn_eng_mixed_cleansing → 清洗 category=cn_eng_mixed 的记录
5_cn_pure_cleansing      → 清洗 category=cn_pure 的记录
6_eng_pure_cleansing     → 清洗 category=eng_pure 的记录
7_none_lang_cleansing    → 清洗 category=none_lang 的记录（写空串）
8_group_merge  → 按 clean_name 分组聚合 → trials_company + aliases 回写
9_cn_match_nmpa → NMPA 浏览器匹配企业详情 → 回写 trials_company
10_cn_match    → aliases 精确匹配 → 回写 trials_company_name
11_clean_cde   → 清理 CDE 源数据中的噪声记录
12_clean_cde_trial → 清理 CDE 临床试验源数据中的噪声记录
```

### C. Worker 职责摘要

| Worker | 职责 | 写入方式 |
|--------|------|---------|
| 1_cde | CDE 数据收集（12 张业务表） | 批量 upsert |
| 2_cde_trial | CDE 临床试验收集 | 批量 upsert |
| 3_normalize_name | 名称规范化 | 批量 flush |
| 4-7 | 四类语言清洗 | 批量 flush |
| 8_group_merge | 分组聚合 | 批量 upsert（单线程） |
| 9_cn_match_nmpa | NMPA 浏览器匹配 | 逐条回写 |
| 10_cn_match | aliases 精确匹配 | 批量回写 |
| 11-12 | CDE/CDE 临床试验数据清理 | — |

### D. 文件清单

| 文件 | 行数 | 主要内容 |
|------|------|---------|
| `main.py` | 36 | 应用编排入口 |
| `config.ini` | 436 | 全量配置 |
| `workers/__init__.py` | 69 | Worker 注册与延迟导入 |
| `workers/1_cde/run.py` | 921 | CDE 数据收集（最大 Worker） |
| `workers/2_cde_trial/run.py` | 352 | CDE 临床试验收集 |
| `workers/3_normalize_name/run.py` | 210 | 名称规范化 |
| `workers/4_cn_eng_mixed_cleansing/run.py` | 205 | 中英混合清洗 |
| `workers/5_cn_pure_cleansing/run.py` | 200 | 纯中文清洗 |
| `workers/6_eng_pure_cleansing/run.py` | 198 | 纯英文清洗 |
| `workers/7_none_lang_cleansing/run.py` | 198 | 无语言清洗 |
| `workers/8_group_merge/run.py` | 150 | 分组聚合 |
| `workers/9_cn_match_nmpa/run.py` | 327 | NMPA 浏览器匹配 |
| `workers/10_cn_match/run.py` | 238 | aliases 精确匹配 |
| `workers/11_clean_cde/run.py` | — | CDE 数据清理 |
| `workers/12_clean_cde_trial/run.py` | — | CDE 临床试验数据清理 |
| `utils/name_cn_eng_mixed.py` | 662 | 中英混合清洗规则 |
| `utils/name_cn_pure.py` | 276 | 纯中文清洗规则 |
| `utils/name_eng_pure.py` | 387 | 纯英文清洗规则 |
| `utils/cn_match_alias.py` | 61 | aliases 匹配辅助 |
| `utils/nmpa_datasearch.py` | 1461 | NMPA 浏览器交互与匹配 |