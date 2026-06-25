# 申办方名称清理与标准化 — 优化方案

> 分析范围：`trials-spider/apps/company` 全部代码文件
> 分析日期：2026-06-12

---

## 第一部分：项目全面分析

### 1.1 项目概述

`apps/company` 是 trials-spider 中的申办方（企业/机构）名称清洗与标准化应用。从 CDE 药品审评和 CDE 临床试验两个外部数据源收集原始申办方名称，经过规范化、语言分类清洗、分组聚合、NMPA 匹配和 aliases 匹配，最终产出标准化企业名称表。

### 1.2 整体处理流程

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

### 1.3 main.py 编排逻辑

[main.py](file:///d:/projects/trials/trials-spider/apps/company/main.py) 职责简洁：

1. `import database.models` 注册 ORM 元数据
2. 从 `workers` 包导入 12 个 Worker 类
3. 按顺序定义 `_WORKER_CLASSES` 列表
4. 调用 `run_standard_pipeline(_WORKER_CLASSES, __file__)` 依次执行

每个 Worker 的启用/禁用由 `config.ini` 中对应节的 `enabled` 控制。

### 1.4 config.ini 配置结构

| 节                            | 用途                   | 关键配置项                                           |
| ----------------------------- | ---------------------- | ---------------------------------------------------- |
| `[main]`                      | 应用名称与前缀         | `name`, `prefix`                                     |
| `[log]`                       | 日志级别、目录、编码   | `level`, `log_dir`, `console`, `file`                |
| `[database]`                  | 主库 SQLite 路径与 WAL | `database_path`, `use_wal_mode`, `busy_timeout_ms`   |
| `[browser]`                   | Playwright 浏览器参数  | `headless`, `slow_mo`, `page_timeout`, `viewport_*`  |
| `[company]`                   | 外部数据源路径         | `cde_db_path`, `cde_trial_db_path`                   |
| `[cde]` ~ `[clean_cde_trial]` | 各 Worker 专用配置     | `name`, `enabled`, `log_filename`, `thread_count` 等 |

### 1.5 各 Worker 详细分析

#### Worker 1: CdeCompanyWorker（1_cde）

- **职责**：从 spider-cde.db 的 12 张 CDE 业务表按企业维度收集名称
- **流程**：一表一步，共 14 步（步骤 1 加载配置，步骤 2-13 逐表同步，步骤 14 汇总）
- **数据流**：读源库 → `split_company_names` 拆分企业名 → `classify_name` 分类 → `batch_upsert` 写入 `trials_company_name`
- **多线程**：`split_task_ranges` + `run_thread_pool`，按行序号区间分片
- **特殊逻辑**：`cde_default` 表需预计算默示许可事件日期（acceptance_date + 60 天）
- **批量写入**：`_flush_upsert_batch` 按 `upsert_batch_size` 分批提交

#### Worker 2: CdeTrialCompanyWorker（2_cde_trial）

- **职责**：从 spider-cde-trial.db 的 `cde_trial_sponsor` LEFT JOIN `cde_trial` 收集申办方
- **流程**：5 步（加载配置 → 统计总数 → 划分区间 → 多线程写入 → 汇总）
- **数据流**：keyset 分页读 JOIN 结果 → 组装 upsert 记录 → 批量写入
- **与 Worker 1 的区别**：单表 JOIN 查询，无需多步骤逐表处理

#### Worker 3: NormalizeNameWorker（3_normalize_name）

- **职责**：对 `trials_company_name` 中 `is_manual=0` 的记录做 `clean_name` 规范化
- **流程**：5 步，按 id 范围多线程处理
- **数据流**：读实体 → `normalize_name` → `classify_name` → 修改实体属性 → `session.flush()`
- **写入模式**：小批量（`_BATCH_SIZE=1000`）keyset 分页 + flush

#### Worker 4-7: 四类语言清洗 Worker

| Worker                    | category     | 清洗函数                           | category 是否更新 |
| ------------------------- | ------------ | ---------------------------------- | ----------------- |
| CnEngMixedCleansingWorker | cn_eng_mixed | `clean_cn_eng_mixed_name`          | 是                |
| CnPureCleansingWorker     | cn_pure      | `clean_cn_pure_name`               | 是                |
| EngPureCleansingWorker    | eng_pure     | `clean_eng_pure_name`              | 否                |
| NoneLangCleansingWorker   | none_lang    | `clean_none_lang_name`（返回空串） | 否                |

四个 Worker 结构高度相似：5 步流程，按 id 范围多线程，keyset 分页 + flush。

#### Worker 8: GroupMergeWorker（8_group_merge）

- **职责**：按 `clean_name` 分组聚合，写入 `trials_company` 标准表
- **流程**：5 步，**单线程**批量处理
- **数据流**：读所有候选记录 → `defaultdict` 分组 → `merge_aliases_cn_json` 合并别名 → `batch_upsert_standard` 写入
- **特殊**：无 `thread_count` 配置，单线程处理

#### Worker 9: CnMatchNmpaWorker（9_cn_match_nmpa）

- **职责**：通过 NMPA 药品数据查询页面搜索匹配企业名称
- **流程**：6 步，多线程浏览器匹配
- **数据流**：读候选记录 → 优先检查本地 HTML → Playwright 搜索 NMPA → 解析详情 → 回写 DB
- **浏览器隔离**：每线程独立 Playwright 实例，`try/finally` 确保释放
- **容错**：浏览器步骤超时自动重启，最多 `MAX_BROWSER_RESTARTS=5` 次
- **快速模式**：`fast_match_only=True` 时只读搜索接口不打开详情页

#### Worker 10: CnMatchWorker（10_cn_match）

- **职责**：按原始 `name` 在 `trials_company_aliases` 中精确匹配
- **流程**：6 步，预加载 alias 索引后多线程处理
- **数据流**：加载 alias 索引 → 按 id 范围多线程 → 精确匹配 → 回写字段
- **特殊**：`alias_index` 为只读共享数据，线程安全

#### Worker 11: CleanCdeWorker（11_clean_cde）

- **职责**：清理 CDE 源数据中的噪声企业名称记录
- **流程**：按规则匹配噪声模式，标记或删除无效记录

#### Worker 12: CleanCdeTrialWorker（12_clean_cde_trial）

- **职责**：清理 CDE 临床试验源数据中的噪声企业名称记录
- **流程**：与 Worker 11 类似，针对 CDE 临床试验数据源

### 1.6 utils/ 工具模块分析

| 模块                   | 功能                                         | 对外函数                                                                                                                              | 代码行数 |
| ---------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | -------- |
| `name_cn_eng_mixed.py` | 中英混合名称清洗（12 条规则 + 4 条路径函数） | `clean_cn_eng_mixed_name`                                                                                                             | ~660     |
| `name_cn_pure.py`      | 纯中文名称清洗（4 条规则）                   | `clean_cn_pure_name`                                                                                                                  | ~275     |
| `name_eng_pure.py`     | 纯英文名称清洗（8 条规则）                   | `clean_eng_pure_name`                                                                                                                 | ~385     |
| `name_none_lang.py`    | 无语言名称清洗（直接返回空串）               | `clean_none_lang_name`                                                                                                                | ~28      |
| `cn_match_alias.py`    | aliases 精确匹配辅助                         | `build_alias_index_for_cn_match`, `apply_company_alias_match_to_entity`                                                               | ~60      |
| `nmpa_datasearch.py`   | NMPA 浏览器交互、搜索、详情解析、批量匹配    | `process_nmpa_company_match_rows`, `open_nmpa_datasearch_session`, `close_nmpa_datasearch_session`, `apply_nmpa_company_match_result` | ~1460    |

---

## 第二部分：缺陷与问题识别

### 2.1 Worker 规范合规性检查

#### ✅ 合规项

| 检查项                                                               | 结果        |
| -------------------------------------------------------------------- | ----------- |
| 所有 Worker 继承 BaseWorker                                          | ✅ 全部合规 |
| 均有 Config dataclass                                                | ✅ 全部合规 |
| 步骤编排使用 `with self.step(n, desc)`                               | ✅ 全部合规 |
| 多线程使用 `split_task_ranges` + `run_thread_pool` + `@staticmethod` | ✅ 全部合规 |
| 无 `def run()` 兼容入口                                              | ✅ 全部合规 |
| 无独立 `task.py`                                                     | ✅ 全部合规 |
| 无 `_Holder` 间接提交                                                | ✅ 全部合规 |
| 无独立 `_load_xxx_config`                                            | ✅ 全部合规 |
| 无 `apps/*/database/` 表 CRUD                                        | ✅ 全部合规 |
| 数据库访问走 Repository                                              | ✅ 全部合规 |
| 浏览器 Worker 线程隔离（9_cn_match_nmpa）                            | ✅ 合规     |
| `__init__.py` 注册完整                                               | ✅ 合规     |
| `main.py` 编排正确                                                   | ✅ 合规     |

#### ⚠️ 不合规/待改进项

| #   | 检查项                                   | 涉及 Worker        | 问题描述                                                                                                              | 优先级 |
| --- | ---------------------------------------- | ------------------ | --------------------------------------------------------------------------------------------------------------------- | ------ |
| 1   | 批量写入分批提交，异常跳过               | 1_cde, 2_cde_trial | `_flush_upsert_batch` 无异常保护；整批失败时所有记录丢失                                                              | 高     |
| 2   | 批量写入分批提交，异常跳过               | 8_group_merge      | `batch_upsert_standard` 无异常保护；单条异常仅 `error += 1` 但未重试                                                  | 高     |
| 3   | run.py 中 if/for/函数调用单行中文注释    | 4-7 清洗 Worker    | `_process_range` 和 `_clean_one_entity` 内缺少业务意图注释                                                            | 中     |
| 4   | run.py 中 if/for/函数调用单行中文注释    | 10_cn_match        | `_process_range` 和 `_match_one_entity` 内缺少业务意图注释                                                            | 中     |
| 5   | 函数排序：自顶向下，公共函数在文件最顶部 | 1_cde              | `load_config`（高层）在文件中间偏上位置，`_build_*`（底层）在下方，但 `__main__` 块在最后，整体排序不完全符合自顶向下 | 低     |
| 6   | 函数排序：自顶向下                       | nmpa_datasearch.py | `process_nmpa_company_match_rows`（顶层入口）在文件末尾，不符合规范（应在文件顶部）；但中间层 `_finish_*` 系列函数与底层工具函数混杂    | 低     |

### 2.2 代码缺陷与潜在问题

#### 缺陷 1：`_flush_upsert_batch` 无异常保护（高优先级）

**涉及**：[1_cde/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/1_cde/run.py)、[2_cde_trial/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/2_cde_trial/run.py)

**问题**：当 `repo.batch_upsert(pending)` 抛出异常时，整批记录（最多 1000 条）全部丢失，无法追溯哪些记录失败。

**建议**：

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

#### 缺陷 2：GroupMergeWorker 批量写入无异常保护（高优先级）

**涉及**：[8_group_merge/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/8_group_merge/run.py)

**问题**：`batch_upsert_standard(pending)` 失败时，整批记录丢失。当前仅在 `except` 中 `error += 1`，但该 `except` 包裹的是单条 `pending.append` + 批量提交逻辑，实际批量提交在循环外。

**建议**：将批量提交逻辑改为分批提交，异常记录日志并跳过该批。

#### 缺陷 3：Worker 4-7 清洗后 `_clean_one_entity` 返回 `"inserted"` 语义不准确（中优先级）

**涉及**：[4_cn_eng_mixed_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/4_cn_eng_mixed_cleansing/run.py) 及同类 Worker

**问题**：清洗 Worker 中 `_clean_one_entity` 对"有变更"的记录返回 `"inserted"`，但实际操作是 `UPDATE` 而非 `INSERT`。统计口径 `inserted` 在清洗场景下语义为"已更新"，与 Worker 1/2 的"新插入"含义不同，容易造成汇总日志误解。

**建议**：在 Worker 类 docstring 或步骤日志中明确说明 `inserted` 在清洗场景下表示"已更新/已变更"的记录数；或考虑在统计 dict 中增加 `"updated"` 字段与 `"inserted"` 区分。

#### 缺陷 4：`CnPureCleansingWorker._clean_one_entity` 未更新 `category`（低优先级）

**涉及**：[5_cn_pure_cleansing/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/5_cn_pure_cleansing/run.py)

**问题**：清洗后调用 `classify_name(new_clean_name)` 更新了 `category`，但如果清洗后名称的语言分类发生变化（如从 `cn_pure` 变为 `cn_eng_mixed`），当前逻辑会更新 `category` 但记录仍留在 `cn_pure` 的处理范围内。这与 `CnEngMixedCleansingWorker` 的行为一致（也更新 category），但 `EngPureCleansingWorker` 和 `NoneLangCleansingWorker` 不更新 category，行为不统一。

**建议**：统一四个清洗 Worker 的 category 更新策略——要么全部更新，要么全部不更新（由后续 normalize 步骤统一处理）。推荐全部更新，因为清洗可能改变名称的语言组成。

#### 缺陷 5：`nmpa_datasearch.py` 中 `_process_range` 先全量拉取再处理（中优先级）

**涉及**：[9_cn_match_nmpa/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/9_cn_match_nmpa/run.py)

**问题**：`_process_range` 先将整个 id 区间的记录全部拉入内存（`chunk.extend(rows)`），再交给 `process_nmpa_company_match_rows` 处理。当候选记录量大时（如数万条），单线程内存占用较高。

**建议**：改为流式处理——每拉取一批 `_BATCH_SIZE` 条记录就交给 NMPA 匹配处理，处理完再拉下一批。这样浏览器会话可以跨批复用，内存占用也更可控。

#### 缺陷 6：`CdeCompanyWorker._build_default_event_date_map` 全量加载 accept_id（低优先级）✅ 已优化

**涉及**：[1_cde/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/1_cde/run.py)

**问题**：先查询全部 `cde_default.accept_id`，再分 chunk 查 `cde_accept`。当 `cde_default` 表很大时，全量加载 accept_id 到内存可能较慢。

**当前进展**：已复用 `CDEAcceptRepository.get_acceptance_date_map()` 统一按 accept_id 分批查询受理日期，移除 Worker 内手写 chunk 查询逻辑；`cde_default.accept_id` 仍为必要输入集合，后续如数据继续增大可进一步改为 JOIN/流式查询。

**建议**：改为直接用 SQL JOIN 一次性查询，避免两次查询和 Python 端分 chunk。

#### 缺陷 7：`_run_thread_collect` 中 `_submit` 闭包参数过多（低优先级）

**涉及**：[1_cde/run.py](file:///d:/projects/trials/trials-spider/apps/company/workers/1_cde/run.py)

**问题**：`_submit` 向 `_process_range` 传递了 12 个参数，可读性较差。

**建议**：将部分参数打包为 dataclass 或 NamedTuple，减少参数个数。但考虑到当前项目规范"不引入中间基类"，可保持现状，仅在参数列表过长时考虑。

### 2.3 代码风格问题

| #   | 问题                         | 涉及文件                            | 描述                                                                                          |
| --- | ---------------------------- | ----------------------------------- | --------------------------------------------------------------------------------------------- |
| 1   | 缺少单行中文注释             | 4-7 清洗 Worker 的 `_process_range` | `while last_id < end_id:`、`for row in entities:`、`session.flush()` 等关键行缺少业务意图注释 |
| 2   | 缺少单行中文注释             | 10_cn_match 的 `_process_range`     | 同上                                                                                          |
| 3   | 缺少单行中文注释             | 1_cde 的 `_process_range`           | `for row in rows:`、`pending.extend(upsert_records)` 等行缺少注释                             |
| 4   | docstring 不完整             | 4-7 清洗 Worker 的 `load_config`    | 缺少 Returns 说明                                                                             |
| 5   | docstring 不完整             | 8_group_merge 的 `load_config`      | 缺少 Returns 说明                                                                             |
| 6   | `name_none_lang.py` 过于简单 | name_none_lang.py                   | 整个模块仅 28 行，函数体仅 `return ""`；可考虑内联到 Worker 中                                |

### 2.4 问题汇总表

| #   | 问题                                               | 优先级 | 涉及 Worker/文件      | 修改建议                                              |
| --- | -------------------------------------------------- | ------ | --------------------- | ----------------------------------------------------- |
| 1   | 批量写入无异常保护                                 | 高     | 1_cde, 2_cde_trial    | `_flush_upsert_batch` 增加 try/except 异常日志跳过    |
| 2   | GroupMerge 批量写入无异常保护                      | 高     | 8_group_merge         | 改为分批提交，异常记录日志并跳过该批                  |
| 3   | NMPA Worker 全量拉取再处理                         | 中     | 9_cn_match_nmpa       | 改为流式分批处理                                      |
| 4   | 清洗 Worker 缺少单行中文注释                       | 中     | 4-7, 10               | 补充 if/for/函数调用注释                              |
| 5   | `inserted` 语义在清洗场景不准确                    | 中     | 4-7                   | 文档说明或增加 `updated` 字段                         |
| 6   | 清洗 Worker category 更新策略不统一                | 低     | 4-7                   | 统一为全部更新                                        |
| 7   | `_build_default_event_date_map` 两次查询 ✅ 已优化 | 低     | 1_cde                 | 已复用 Repository 分批查询；JOIN 可作为后续进一步优化 |
| 8   | `load_config` docstring 不完整                     | 低     | 4-8                   | 补充 Returns 说明                                     |
| 9   | `name_none_lang.py` 可内联                         | 低     | 7_none_lang_cleansing | 考虑移除独立模块                                      |
| 10  | `_submit` 闭包参数过多                             | 低     | 1_cde                 | 可保持现状                                            |

---

## 第三部分：优化提效建议

### 3.1 性能瓶颈优化

#### 优化 1：清洗 Worker（4-7）合并为单次全表扫描（高优先级）

**现状**：四个清洗 Worker 各自独立扫描 `trials_company_name`，每次都按 category 筛选并做 id 范围划分。对于同一张表，四次全表扫描存在大量重复 I/O。

**方案**：将 Worker 4-7 合并为一个 `CleansingWorker`，单次扫描 `trials_company_name`，在 `_clean_one_entity` 内按 `category` 路由到不同清洗函数：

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

**风险**：合并后单次扫描处理量增大，但清洗函数本身是纯 CPU 计算，不涉及 I/O，影响可控。需确保 `config.ini` 中四个节的 `enabled` 仍可独立控制。

**折中方案**：若不想合并 Worker，可至少让四个 Worker 共享同一次 id 范围划分结果，避免重复调用 `get_candidate_id_bounds`。

#### 优化 2：NMPA Worker 流式分批处理（中优先级）

**现状**：`_process_range` 先全量拉取候选记录到 `chunk` 列表，再交给 `process_nmpa_company_match_rows` 处理。

**方案**：改为分批拉取 + 分批处理，每批 `_BATCH_SIZE` 条。

**收益**：内存占用从 O(N) 降为 O(batch_size)；浏览器会话可跨批复用。

#### 优化 3：`_build_default_event_date_map` 改为 JOIN 查询（低优先级）🟡 部分完成

**现状**：先查全部 `cde_default.accept_id`，再分 chunk 查 `cde_accept`。

**方案**：使用 SQL JOIN 一次性查询。

**当前进展**：本轮先完成 Repository 化的分批 IN 查询，避免在 Worker 内全量扫描 `CDEAccept` 并重复维护 chunk 逻辑；是否改成 JOIN 可后续结合实际数据量再评估。

**收益**：减少一次全表查询 + Python 端分 chunk 逻辑，SQL 端 JOIN 更高效。

### 3.2 冗余代码消除

#### 优化 4：抽取清洗 Worker 公共 `_process_range` 模板（中优先级）

**现状**：Worker 3-7 和 Worker 10 的 `_process_range` 结构几乎完全相同。

**方案**：根据项目规范"不引入中间基类"，不建议抽取 `CategoryCleansingWorker` 基类。但可以在 `common/` 或 `utils/` 中提供一个**纯函数**来封装通用的 keyset 分页 + 逐条处理 + flush 逻辑。

**收益**：减少约 5 × 30 行 = 150 行重复代码，且新增清洗 Worker 时只需实现 `fetch_fn` 和 `process_fn`。

**注意**：此方案需评估是否违反"Worker 文件自包含"原则。如果评估后认为不合适，可保持现状——步骤编排的重复是可接受的。

#### 优化 5：`name_none_lang.py` 内联到 Worker（低优先级）

**现状**：`name_none_lang.py` 仅 28 行，函数体 `return ""`。

**方案**：将 `clean_none_lang_name` 内联到 `7_none_lang_cleansing/run.py` 中，移除独立模块。

**收益**：减少一个文件，降低维护成本。

### 3.3 可复用性提升

#### 优化 6：`nmpa_datasearch.py` 拆分为浏览器交互层与业务匹配层（低优先级）

**现状**：`nmpa_datasearch.py` 约 1460 行，混合了底层浏览器步骤、HTML 解析、地址推算、批量匹配编排等多种职责。

**方案**：拆分为 2-3 个模块：

| 模块              | 职责                                                                      |
| ----------------- | ------------------------------------------------------------------------- |
| `nmpa_browser.py` | 浏览器步骤（`_open_target_page`、`_click_*`、`NmpaDatasearchBrowser` 类） |
| `nmpa_parse.py`   | HTML 解析（`_NmpaDetailTableParser`、`parse_nmpa_detail_html`、地址推算） |
| `nmpa_match.py`   | 批量匹配编排（`process_nmpa_company_match_rows`、`_finish_*` 系列）       |

**收益**：单一职责，便于独立测试和维护。

**风险**：拆分涉及大量 import 调整，需确保不破坏现有功能。

#### 优化 7：`cn_match_alias.py` 中 `apply_company_alias_match_to_entity` 使用 `setattr` 逐字段赋值（低优先级）

**现状**：[cn_match_alias.py](file:///d:/projects/trials/trials-spider/apps/company/utils/cn_match_alias.py) 中对 `country`、`province`、`city`、`district`、`address` 5 个字段逐一 `setattr`。

**建议**：保持当前写法，业务逻辑清晰比代码简洁更重要。

### 3.4 优化建议优先级排序

| 优先级 | 优化项                                                 | 预期收益          | 实施难度 | 风险                         |
| ------ | ------------------------------------------------------ | ----------------- | -------- | ---------------------------- |
| 高     | 1. 清洗 Worker 合并为单次全表扫描                      | 耗时减少 50%-70%  | 中       | 需调整 config.ini 和 main.py |
| 高     | 2. 批量写入增加异常保护                                | 数据安全性提升    | 低       | 低                           |
| 中     | 3. NMPA Worker 流式分批处理                            | 内存占用降低      | 中       | 需修改 nmpa_datasearch.py    |
| 中     | 4. 补充单行中文注释                                    | 可读性提升        | 低       | 无                           |
| 中     | 5. 抽取清洗 Worker 公共处理逻辑                        | 减少约 150 行重复 | 中       | 需评估是否违反自包含原则     |
| 低     | 6. `_build_default_event_date_map` 改 JOIN 🟡 部分完成 | 查询效率提升      | 低       | 低                           |
| 低     | 7. `name_none_lang.py` 内联                            | 减少一个文件      | 低       | 无                           |
| 低     | 8. `nmpa_datasearch.py` 拆分                           | 可维护性提升      | 高       | 需大量 import 调整           |
| 低     | 9. 清洗 Worker category 更新策略统一                   | 行为一致性        | 低       | 低                           |
| 低     | 10. `load_config` docstring 补全                       | 文档完整性        | 低       | 无                           |

---

## 附录：文件清单与行数统计

| 文件                                      | 行数       | 主要内容                    |
| ----------------------------------------- | ---------- | --------------------------- |
| `main.py`                                 | 36         | 应用编排入口                |
| `config.ini`                              | 436        | 全量配置                    |
| `workers/__init__.py`                     | 69         | Worker 注册与延迟导入       |
| `workers/1_cde/run.py`                    | 921        | CDE 数据收集（最大 Worker） |
| `workers/2_cde_trial/run.py`              | 352        | CDE 临床试验收集            |
| `workers/3_normalize_name/run.py`         | 210        | 名称规范化                  |
| `workers/4_cn_eng_mixed_cleansing/run.py` | 205        | 中英混合清洗                |
| `workers/5_cn_pure_cleansing/run.py`      | 200        | 纯中文清洗                  |
| `workers/6_eng_pure_cleansing/run.py`     | 198        | 纯英文清洗                  |
| `workers/7_none_lang_cleansing/run.py`    | 198        | 无语言清洗                  |
| `workers/8_group_merge/run.py`            | 150        | 分组聚合                    |
| `workers/9_cn_match_nmpa/run.py`          | 327        | NMPA 浏览器匹配             |
| `workers/10_cn_match/run.py`              | 238        | aliases 精确匹配            |
| `workers/11_clean_cde/run.py`             | —          | CDE 数据清理                |
| `workers/12_clean_cde_trial/run.py`       | —          | CDE 临床试验数据清理        |
| `utils/name_cn_eng_mixed.py`              | 662        | 中英混合清洗规则            |
| `utils/name_cn_pure.py`                   | 276        | 纯中文清洗规则              |
| `utils/name_eng_pure.py`                  | 387        | 纯英文清洗规则              |
| `utils/name_none_lang.py`                 | 28         | 无语言清洗（空实现）        |
| `utils/cn_match_alias.py`                 | 61         | aliases 匹配辅助            |
| `utils/nmpa_datasearch.py`                | 1461       | NMPA 浏览器交互与匹配       |
| **合计**                                  | **~5,515** |                             |
