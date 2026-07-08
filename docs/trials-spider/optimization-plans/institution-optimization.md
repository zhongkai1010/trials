# 机构名称清理与映射 — 优化方案

> 分析范围：`trials-spider/apps/institution` 全部源码
> 分析日期：2026-06-12

---

## 一、优化项总览

| 编号 | 优先级 | 类别 | 问题/优化项 | 影响范围 | 状态 |
|------|--------|------|------------|---------|------|
| 1 | 🟡 中 | 代码规范 | Config 类名冲突（`CleansingConfig` 重复） | `workers/5-8/*/run.py` | ✅ 已修复 |
| 2 | 🟡 中 | 代码规范 | utils 模块 docstring 引用错误（Worker 编号/文件名） | `utils/name_cn_pure.py`、`name_eng_pure.py`、`name_none_lang.py` | ✅ 已修复 |
| 3 | 🟡 中 | 资源管理 | 浏览器 context 未关闭 | `workers/11_cn_baidu_baike/run.py` | ✅ 已修复 |
| 4 | 🟡 中 | 代码规范 | 多个 Worker Config 包含未使用的配置字段 | `workers/10-12/*/run.py` | ✅ 已修复 |
| 5 | 🟡 中 | 代码冗余 | `_apply_numeric_consistency_penalty` 冗余包装 | `utils/similarity.py` | ✅ 已修复 |
| 6 | 🟡 中 | 代码冗余 | `_apply_prefix2_consistency_adjustment` 冗余包装 | `utils/similarity.py` | ✅ 已修复 |
| 7 | 🟡 中 | 代码冗余 | `_apply_center_phrase_penalty` 冗余包装 | `utils/similarity.py` | ✅ 已修复 |
| 8 | 🟡 中 | 代码规范 | `cn_match.py` 函数排序不符合自顶向下规范 | `utils/cn_match.py` | ✅ 已修复 |
| 9 | 🟡 中 | 代码规范 | `_process_range` 未使用 `cfg` 参数 | `workers/13_cn_similarity_apply/run.py` | ✅ 已修复 |
| 10 | 🟡 中 | 代码规范 | `constants.py` 空文件 | `constants.py` | ✅ 已修复 |
| 11 | 🟡 中 | 批量写入 | 批量写入安全机制（Worker 1 改为批量 upsert） | `workers/1_standard/run.py` | 🟡 部分完成 |
| 12 | 🟡 中 | 代码规范 | `if`/`for`/函数调用缺少中文注释 | 全部 Worker `run.py` | ❌ 未修复 |

---

## 二、逐项修改方案

### 2.1 代码规范

#### 编号 1：Config 类名冲突（`CleansingConfig` 重复）（🟡 中）

**现状**：Workers 5/6/7/8 均使用相同的 `CleansingConfig` 类名，违反"目录名 → PascalCase + Config"的命名约定。

**修改方案**：已全部重命名为独立 Config 类名（`CnEngMixedCleansingConfig`、`CnPureCleansingConfig`、`EngPureCleansingConfig`、`NoneLangCleansingConfig`）。

**涉及文件**：`workers/5_cn_eng_mixed_cleansing/run.py`、`workers/6_cn_pure_cleansing/run.py`、`workers/7_eng_pure_cleansing/run.py`、`workers/8_none_lang_cleansing/run.py`

**状态**：✅ 已修复

---

#### 编号 2：utils 模块 docstring 引用错误（🟡 中）

**现状**：`name_cn_pure.py`、`name_eng_pure.py`、`name_none_lang.py` 的 docstring 中引用了错误的 Worker 编号和已禁止的 `task.py` 文件名。

**修改方案**：已全部修正为正确的 Worker 编号和 `run.py` 文件名。

**涉及文件**：`utils/name_cn_pure.py`、`utils/name_eng_pure.py`、`utils/name_none_lang.py`

**状态**：✅ 已修复

---

#### 编号 3：浏览器 context 未关闭（🟡 中）

**现状**：Worker 11（`CnBaiduBaikeWorker`）中浏览器 lifecycle 仅关闭 `browser`，未显式关闭 `context`。

**修改方案**：已增加嵌套 `try/finally` 块，在 `browser.close()` 前显式 `context.close()`。

**涉及文件**：`workers/11_cn_baidu_baike/run.py`

**状态**：✅ 已修复

---

#### 编号 4：多个 Worker Config 包含未使用的配置字段（🟡 中）

**现状**：Workers 10/11/12 的 Config 类中包含 `cde_trial_db_path`、`cfdi_db_path`、`ctr_db_path`、`standard_file` 等从未使用的字段。

**修改方案**：已从 Workers 10/11/12 的 Config 类和 `load_config()` 中移除未使用字段。

**涉及文件**：`workers/10_cn_match/run.py`、`workers/11_cn_baidu_baike/run.py`、`workers/12_cn_similarity/run.py`

**状态**：✅ 已修复

---

### 2.2 代码冗余

#### 编号 5：`_apply_numeric_consistency_penalty` 冗余包装（🟡 中）

**现状**：`similarity.py` 中私有函数 `_apply_numeric_consistency_penalty` 仅透传调用同名公共函数。

**修改方案**：已删除冗余私有包装，`apply_cn_similarity_adjustments` 直接调用公共函数。

**涉及文件**：`utils/similarity.py`

**状态**：✅ 已修复

---

#### 编号 6：`_apply_prefix2_consistency_adjustment` 冗余包装（🟡 中）

**现状**：同编号 5，仅透传调用同名公共函数。

**修改方案**：已删除冗余私有包装。

**涉及文件**：`utils/similarity.py`

**状态**：✅ 已修复

---

#### 编号 7：`_apply_center_phrase_penalty` 冗余包装（🟡 中）

**现状**：同编号 5，仅透传调用同名公共函数。

**修改方案**：已删除冗余私有包装。

**涉及文件**：`utils/similarity.py`

**状态**：✅ 已修复

---

### 2.3 代码规范（已修复）

#### 编号 8：`cn_match.py` 函数排序不符合自顶向下规范（🟡 中）

**现状**：`cn_match.py` 中公共函数和私有函数排序混乱，不符合"公共函数在上、私有函数在下"的规范。

**修改方案**：已将 `_try_hierarchy_region` 移至文件末尾，`region_fallback_stats` 移至 `build_region_fallback_update` 之前。

**涉及文件**：`utils/cn_match.py`

**状态**：✅ 已修复

---

#### 编号 9：`_process_range` 未使用 `cfg` 参数（🟡 中）

**现状**：Worker 13（`CnSimilarityApplyWorker`）的 `_process_range` 签名中包含 `cfg` 参数但实际未使用（`_ = cfg`）。

**修改方案**：已从签名和调用处移除 `cfg` 参数。

**涉及文件**：`workers/13_cn_similarity_apply/run.py`

**状态**：✅ 已修复

---

#### 编号 10：`constants.py` 空文件（🟡 中）

**现状**：`constants.py` 存在但内容为空。

**修改方案**：已删除该空文件。

**涉及文件**：`constants.py`

**状态**：✅ 已修复

---

### 2.4 批量写入

#### 编号 11：批量写入安全机制（🟡 中）

**现状**：Worker 1（`StandardWorker._task_write_db`）原先在循环中逐条调用 `standard_repo.upsert()`，每条记录独立事务，无批量提交和异常跳过机制。

**修改方案**：已改为 `session_scope(standard_config)` + `standard_repo.upsert(..., commit=False)`，由外层会话统一提交；每条写入包裹 `session.begin_nested()` savepoint，单条失败只回滚当前记录。尚未新增独立 `batch_upsert` API。

**涉及文件**：`workers/1_standard/run.py`

**状态**：🟡 部分完成

---

### 2.5 代码规范（未修复）

#### 编号 12：`if`/`for`/函数调用缺少中文注释（🟡 中）

**现状**：规范要求 `run.py` 中的 `if` 判断、`for` 循环、函数调用必须加单行中文注释。以下 Worker 存在遗漏：

| Worker | 典型缺失位置 |
|--------|-------------|
| 2_cde_trial | `_process_range` 中 `for row in rows`、`if record is None`、`if len(pending) >= batch_size` 等 |
| 3_ctr | 同上，结构与 Worker 2 一致 |
| 4_normalize_name | `if not record_id`、`if cn == "无"`、`if len(pending) >= batch_size` 等 |
| 5-8_cleansing | `if not old_clean_name.strip()`、`if new_clean_name == old_clean_name` 等 |
| 9_classify | `if not text_for_classify`、`if is_cn_and_parens_only`、`if new_category != old_category` 等 |
| 10_cn_match | `_process_region_fallback_range` 中多处 `if`/`for` 缺少注释 |
| 11_cn_baidu_baike | `_process_range` 中大量 `if`/`for` 缺少注释 |
| 12_cn_similarity | `_process_range` 中 `if not clean_name`、`if not source or not third_party_id` 等 |
| 13_cn_similarity_apply | `_process_range` 中多处 `if`/`for` 缺少注释 |

**修改方案**：逐文件补充，注释应说明业务意图而非翻译代码。例如：

```python
# 当前
if not old_clean_name.strip():
    stats["skipped"] += 1

# 建议
if not old_clean_name.strip():                    # 空 clean_name 无需清洗
    stats["skipped"] += 1
```

**涉及文件**：全部 Worker `run.py`

**状态**：❌ 未修复

---

## 三、执行状态总结

### 3.1 已修复 ✅

| 编号 | 问题 | 修复内容摘要 |
|------|------|-------------|
| 1 | Config 类名冲突 | 已重命名为独立 Config 类名（`CnEngMixedCleansingConfig` 等） |
| 2 | utils docstring 引用错误 | 已修正 Worker 编号和文件名引用 |
| 3 | 浏览器 context 未关闭 | 已增加 `context.close()` 显式关闭 |
| 4 | 未使用的 Config 字段 | 已从 Workers 10/11/12 移除未使用字段 |
| 5 | `_apply_numeric_consistency_penalty` 冗余包装 | 已删除冗余私有包装函数 |
| 6 | `_apply_prefix2_consistency_adjustment` 冗余包装 | 已删除冗余私有包装函数 |
| 7 | `_apply_center_phrase_penalty` 冗余包装 | 已删除冗余私有包装函数 |
| 8 | `cn_match.py` 函数排序 | 已调整函数顺序为自顶向下 |
| 9 | `_process_range` 未使用 cfg 参数 | 已移除未使用的 cfg 参数 |
| 10 | `constants.py` 空文件 | 已删除空文件 |

### 3.2 部分完成 🟡

| 编号 | 问题 | 剩余工作 |
|------|------|----------|
| 11 | 批量写入安全机制 | 已改为统一提交 + savepoint 隔离，独立 `batch_upsert` API 待补充 |

### 3.3 未修复 ❌

| 编号 | 问题 | 原因/备注 |
|------|------|----------|
| 12 | if/for/函数调用缺少中文注释 | 涉及 15 个 Worker 的 `run.py`，工作量较大，待逐文件补充 |

### 3.4 暂不实施 ⏸

（暂无）

---

## 附录

### A.1 项目概述

本项目实现了一条完整的**机构名称标准化流水线**，从多个外部数据源采集原始机构名称，经过规范化、分类、清洗、匹配、相似度计算等 15 个步骤，最终将机构名称映射到标准机构表。

流水线采用 **顺序执行** 模式，每个 Worker 按编号依次运行，前序 Worker 的输出作为后序 Worker 的输入。

### A.2 架构设计

`main.py` 作为应用入口，使用 `run_standard_pipeline` 统一管理 Worker 生命周期：

```python
_WORKER_CLASSES = [
    StandardWorker,              # 1. 标准机构基础数据
    CdeTrialWorker,              # 2. CDE 数据导入
    CtrWorker,                   # 3. CTR 数据导入
    NormalizeNameWorker,         # 4. 名称规范化
    CnEngMixedCleansingWorker,   # 5. 中英混合清洗
    CnPureCleansingWorker,       # 6. 纯中文清洗
    EngPureCleansingWorker,      # 7. 纯英文清洗
    NoneLangCleansingWorker,     # 8. 无语言清洗
    ClassifyWorker,              # 9. 数据分类
    CnMatchWorker,               # 10. 中文匹配
    CnBaiduBaikeWorker,          # 11. 百度百科采集
    CnSimilarityWorker,          # 12. 相似度计算
    CnSimilarityApplyWorker,     # 13. 相似度落库
    CleanCdeTrialWorker,         # 14. 清理 CDE 试验数据
    CleanCtrWorker,              # 15. 清理 CTR 数据
]
```

### A.3 Worker 职责简述

| Worker | 职责 | 数据流向 |
|--------|------|---------|
| 1_standard | 从 CFDI 库读取机构数据，解析别名，聚合写入标准表 | `spider-cfdi.db` → `trials_institution` |
| 2_cde_trial | CDE 试验库机构名称导入 | `spider-cde-trial.db` → `trials_institution_name` |
| 3_ctr | CTR 试验库机构名称导入 | `spider-ctr.db` → `trials_institution_name` |
| 4_normalize_name | 名称规范化 + 分类 | `trials_institution_name`（同库读写） |
| 5-8_cleansing | 按 category 分类清洗 | `trials_institution_name`（同库读写） |
| 9_classify | 全表重新分类 | `trials_institution_name`（同库读写） |
| 10_cn_match | 中文匹配（分组匹配 + 地址回退） | `trials_institution_name` + `trials_institution` |
| 11_cn_baidu_baike | 百度百科采集匹配 | `trials_institution_name` + 百度百科页面 |
| 12_cn_similarity | rapidfuzz 相似度计算 | `trials_institution_name` → `trials_institution_similarity` |
| 13_cn_similarity_apply | 高置信匹配落库 | `trials_institution_similarity` → `trials_institution_name` + `trials_institution` |
| 14_clean_cde_trial | 清理 CDE 来源数据 | `trials_institution_name`（source=CDE） |
| 15_clean_ctr | 清理 CTR 来源数据 | `trials_institution_name`（source=CTR） |

### A.4 utils/ 工具模块

| 模块 | 功能 | 对外函数 |
|------|------|----------|
| `utils.py` | 通用辅助（索引构建、字符串规范化） | `build_standard_index_for_cn_match` |
| `cn_match.py` | 中文匹配辅助（标准匹配、地址回退） | `apply_standard_match`、`region_fallback_stats`、`build_region_fallback_update` |
| `similarity.py` | 相似度计算（去噪、索引、惩罚规则） | `denoise_cn_institution_text`、`apply_numeric_consistency_penalty`、`apply_cn_similarity_adjustments` 等 |
| `name_cfdi.py` | CFDI 名称清洗 | `clean_name` |
| `name_cn_pure.py` | 纯中文清洗 | `clean_cn_pure_name` |
| `name_cn_eng_mixed.py` | 中英混合路由 | `clean_cn_eng_mixed_name` |
| `name_eng_pure.py` | 纯英文清洗 | `clean_eng_pure_name` |
| `name_none_lang.py` | 无语言清洗 | `clean_none_lang_name` |
| `page_baidu_baike.py` | 百度百科页面解析 | `get_matched_name_from_page` |

### A.5 原分析文档中的其他发现

以下为原分析文档中识别但未列入上述优化项的其他问题，供参考：

- **Worker 2/3 的 keyset 分页优化**：当前使用 `OFFSET + LIMIT` 定位，大偏移量时性能下降，可考虑直接 `WHERE id BETWEEN`。
- **相似度去噪缓存跨线程共享**：Worker 12 每个线程维护独立 `denoise_cache`，可预计算全量标准名去噪结果传入各线程。
- **Worker 8 清洗逻辑增强**：`clean_none_lang_name` 仅做 `strip()`，可能丢失有用信息。
- **Worker 11 百度百科采集增加重试**：页面超时直接计入 error，无重试。
- **Worker 10 地址回退增加解析结果缓存**：相同地址重复解析。
- **统一进度条生命周期管理**：各 Worker 的 pbar 创建和关闭位置不一致。
- **Worker 子目录 `__init__.py` 未导出 Config 类**：当前均为空文件，完全依赖 `importlib` 动态加载。
- **`utils.py` 私有函数缺 docstring**：`_entry_key` 和 `_norm_str_or_none` 缺少 docstring。