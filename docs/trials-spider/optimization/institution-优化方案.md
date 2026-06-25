# 机构名称清理与映射 — 优化方案

> 分析范围：`trials-spider/apps/institution` 全部源码
> 分析日期：2026-06-12

---

## 第一部分：项目全面分析

### 1.1 整体架构与处理逻辑

本项目实现了一条完整的**机构名称标准化流水线**，从多个外部数据源采集原始机构名称，经过规范化、分类、清洗、匹配、相似度计算等 15 个步骤，最终将机构名称映射到标准机构表。

流水线采用 **顺序执行** 模式，每个 Worker 按编号依次运行，前序 Worker 的输出作为后序 Worker 的输入：

```
外部数据源                名称处理流水线                          目标表
┌──────────┐     ┌─────────────────────────────────────┐    ┌──────────────────────┐
│ CFDI 库  │────▶│ 1_standard   → trials_institution    │───▶│ 标准机构表            │
│ CDE 库   │────▶│ 2_cde_trial  → trials_institution_name│──▶│ 机构名称表            │
│ CTR 库   │────▶│ 3_ctr        → trials_institution_name│──▶│                      │
└──────────┘     │ 4_normalize_name (clean_name+category)│    │                      │
                 │ 5_cn_eng_mixed_cleansing              │    │                      │
                 │ 6_cn_pure_cleansing                   │    │                      │
                 │ 7_eng_pure_cleansing                  │    │                      │
                 │ 8_none_lang_cleansing                 │    │                      │
                 │ 9_classify (重新分类)                  │    │                      │
                 │ 10_cn_match (标准匹配+地址回退)         │    │                      │
                 │ 11_cn_baidu_baike (百度百科采集)       │    │                      │
                 │ 12_cn_similarity (相似度计算)          │──▶│ trials_institution_   │
                 │ 13_cn_similarity_apply (相似度落库)    │    │ similarity            │
                 │ 14_clean_cde_trial (清理CDE数据)       │    │                      │
                 │ 15_clean_ctr (清理CTR数据)             │    │                      │
                 └─────────────────────────────────────┘    └──────────────────────┘
```

### 1.2 main.py 编排逻辑

[main.py](file:///d:/projects/trials/trials-spider/apps/institution/main.py) 作为应用入口，职责简洁：

- 导入 `database.models` 注册 ORM 元数据
- 按执行顺序定义 `_WORKER_CLASSES` 列表（15 个 Worker 类）
- 调用 `run_standard_pipeline(_WORKER_CLASSES, __file__)` 依次执行

编排特点：
- 使用 `run_standard_pipeline` 统一管理 Worker 生命周期
- Worker 顺序由列表顺序决定，与目录编号一致
- 每个 Worker 通过 `config.ini` 的 `enabled` 字段控制是否执行

### 1.3 config.ini 配置结构

[config.ini](file:///d:/projects/trials/trials-spider/apps/institution/config.ini) 采用 INI 格式，包含以下节点：

| 节点 | 用途 |
|------|------|
| `[main]` | 应用名称与前缀 |
| `[log]` | 日志级别、路径、编码等 |
| `[browser]` | Playwright 浏览器配置（无头模式、超时、UA 等） |
| `[database]` | SQLite 数据库路径、WAL 模式、锁超时 |
| `[institution]` | 外部数据库路径（CDE/CFDI/CTR） |
| `[standard]` ~ `[clean_ctr]` | 各 Worker 独立配置（名称、启用状态、线程数、批量大小等） |

配置特点：
- 每个 Worker 一个独立 section，与 `SECTION` 常量对应
- 公共配置（数据库路径、浏览器参数）集中在 `[database]`/`[browser]` 节
- 外部库路径统一放在 `[institution]` 节供多个 Worker 共享

### 1.4 各 Worker 职责与数据流向

#### Worker 1: StandardWorker — 标准机构基础数据

- **职责**：从 CFDI 库读取机构数据，解析别名，按 `clean_name` 聚合后写入 `trials_institution` 标准机构表
- **数据流**：`spider-cfdi.db.cfdi_institution` → 内存聚合 → `trials-spider-institution.db.trials_institution`
- **模式**：单线程，无分页，全量读取后逐条 upsert
- **关键逻辑**：别名展开（`split_name_to_aliases`）、按 `clean_name` 聚合 aliases JSON、地址字段合并

#### Worker 2: CdeTrialWorker — CDE 数据导入

- **职责**：从 CDE 试验库读取机构名称，写入 `trials_institution_name` 名称表
- **数据流**：`spider-cde-trial.db.cde_trial_institution` → `trials-spider-institution.db.trials_institution_name`
- **模式**：多线程（4 线程），keyset 分页读取，批量 upsert
- **关键逻辑**：`_fetch_institution_rows_by_index`（OFFSET 定位起始 ID → WHERE id >= start_id）、`_build_upsert_record`（组装 upsert 字段）、`_flush_upsert_batch`（批量提交）

#### Worker 3: CtrWorker — CTR 数据导入

- **职责**：从 CTR 试验库读取机构名称，写入 `trials_institution_name` 名称表
- **数据流**：`spider-ctr.db.ctr_trial_institution` → `trials-spider-institution.db.trials_institution_name`
- **模式**：与 Worker 2 结构完全一致，仅数据源和字段映射不同

#### Worker 4: NormalizeNameWorker — 名称规范化

- **职责**：对 `trials_institution_name` 中 `is_manual=0` 的记录，计算 `clean_name` 和 `category`
- **数据流**：读自身库 → `normalize_name` + `classify_name` → 批量 update 回自身库
- **模式**：多线程（4 线程），keyset 分页读取，批量 update

#### Worker 5-8: 各语言类别清洗 Worker

| Worker | 类别 | 清洗函数 |
|--------|------|----------|
| 5_cn_eng_mixed_cleansing | `cn_eng_mixed` | `clean_cn_eng_mixed_name` |
| 6_cn_pure_cleansing | `cn_pure` | `clean_cn_pure_name` |
| 7_eng_pure_cleansing | `eng_pure` | `clean_eng_pure_name` |
| 8_none_lang_cleansing | `none_lang` | 置空 `clean_name` |

- **共同模式**：统计候选数 → 分片 → 多线程逐条清洗 → 逐条 update
- **数据流**：读 `trials_institution_name`（按 category 筛选）→ 清洗 → update 回自身库

#### Worker 9: ClassifyWorker — 数据分类

- **职责**：对全表记录重新分类，更新 `category` 字段
- **特殊逻辑**：含中文与括号的名称强制归为 `cn_pure`（`is_cn_and_parens_only`）

#### Worker 10: CnMatchWorker — 中文匹配

- **职责**：将 `cn_pure` 类别的名称与标准机构表匹配，分两阶段：
  1. 按 `clean_name` 分组批量匹配标准机构（步骤 5）
  2. 对未匹配记录用地址 JSON 做省市区回退解析（步骤 7）
- **数据流**：预加载标准机构索引 → 分组匹配 → 地址回退 → 批量 update
- **模式**：阶段 1 单线程分组匹配，阶段 2 多线程地址回退

#### Worker 11: CnBaiduBaikeWorker — 百度百科采集

- **职责**：通过 Playwright 浏览器访问百度百科，解析页面标题匹配标准机构
- **数据流**：`trials_institution_name`（cn_pure 未匹配）→ 百度百科页面 → 标准机构别名合并 → 名称表更新
- **模式**：多线程浏览器采集（仅采集不写库）→ 单线程合并 aliases → 单线程更新名称表
- **特殊机制**：忽略文件（`.ignore_cn_baidu_baike`）避免重复采集

#### Worker 12: CnSimilarityWorker — 相似度计算

- **职责**：对 `cn_pure` 未匹配记录，使用 `rapidfuzz` 计算与标准机构的相似度
- **数据流**：预加载标准名索引 → 多线程计算相似度 → 写入 `trials_institution_similarity` 表
- **模式**：多线程，每线程独立 session，批量 insert
- **关键逻辑**：省市级分桶（`similarity_use_province_bucket`）、去噪（`denoise_cn_institution_text`）、数字一致性惩罚、前缀加减分、中心短语惩罚

#### Worker 13: CnSimilarityApplyWorker — 相似度落库

- **职责**：从相似度表中筛选高置信匹配（≥阈值 + 省份一致），写回标准机构和名称表
- **数据流**：`trials_institution_similarity` → 多线程组装操作 → 单线程写回 `trials_institution_name` + `trials_institution.aliases`
- **模式**：多线程组装（不写库）→ 单线程写库 → 成功后清空相似度表

#### Worker 14: CleanCdeTrialWorker — 清理 CDE 试验数据

- **职责**：对 CDE 来源的机构名称记录做后处理清理
- **数据流**：`trials_institution_name`（source=CDE）→ 更新 `clean_name`
- **模式**：多线程，按 source 筛选 → 逐条清洗 → 批量 update

#### Worker 15: CleanCtrWorker — 清理 CTR 数据

- **职责**：对 CTR 来源的机构名称记录做后处理清理
- **数据流**：`trials_institution_name`（source=CTR）→ 更新 `clean_name`
- **模式**：多线程，按 source 筛选 → 逐条清洗 → 批量 update

### 1.5 utils/ 工具模块功能

| 模块 | 功能 | 对外函数 |
|------|------|----------|
| [utils.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/utils.py) | 通用辅助（索引构建、字符串规范化） | `build_standard_index_for_cn_match` |
| [cn_match.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/cn_match.py) | 中文匹配辅助（标准匹配、地址回退） | `apply_standard_match`, `region_fallback_stats`, `build_region_fallback_update` |
| [similarity.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/similarity.py) | 相似度计算（去噪、索引、惩罚规则） | `denoise_cn_institution_text`, `build_cn_similarity_standard_indexes`, `standard_name_pool_for_row`, `normalize_min_similarity_threshold`, `extract_numbers`, `apply_numeric_consistency_penalty`, `apply_prefix2_consistency_adjustment`, `apply_center_phrase_penalty`, `apply_cn_similarity_adjustments` |
| [name_cfdi.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/name_cfdi.py) | CFDI 名称清洗（截断括号/空格/药物） | `clean_name` |
| [name_cfdi_aliases.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/name_cfdi_aliases.py) | CFDI 别名提取（括号内/空格拆分） | `split_name_to_aliases` |
| [name_cn_pure.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/name_cn_pure.py) | 纯中文清洗（去空格/符号/临床试验截断/中心分割/医院分割/括号截断） | `clean_cn_pure_name` |
| [name_cn_eng_mixed.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/name_cn_eng_mixed.py) | 中英混合路由（按含汉字/英文分发） | `clean_cn_eng_mixed_name` |
| [name_cn_eng_mixed_cn.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/name_cn_eng_mixed_cn.py) | 中英混合-中文路径（修复断词/括号/医院截断/数字转中文/CDC替换） | `clean_cn_name` |
| [name_cn_eng_mixed_en.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/name_cn_eng_mixed_en.py) | 中英混合-英文路径（符号归一/括号清理/法人后缀/核心短语截断） | `clean_en_name` |
| [name_eng_pure.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/name_eng_pure.py) | 纯英文清洗（标点统一/重复名/工商尾巴/科室尾巴/hospital截断/法人后缀） | `clean_eng_pure_name` |
| [name_none_lang.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/name_none_lang.py) | 无语言清洗（当前原样返回） | `clean_none_lang_name` |
| [page_baidu_baike.py](file:///d:/projects/trials/trials-spider/apps/institution/utils/page_baidu_baike.py) | 百度百科页面解析（标题提取/后缀去除） | `get_matched_name_from_page` |

---

## 第二部分：缺陷与问题识别

### 2.1 Worker 开发规范合规检查

#### ✅ 已合规项

| 检查项 | 状态 | 说明 |
|--------|------|------|
| 继承 BaseWorker | ✅ | 全部 15 个 Worker 均继承 `BaseWorker` |
| Config dataclass | ✅ | 每个 Worker 均有独立 Config，继承 `DatabaseConfig`/`BrowserConfig` |
| 无 `def run()` 兼容入口 | ✅ | 无旧式兼容函数 |
| 无 `task.py` | ✅ | 全部逻辑在 `run.py` 内 |
| 无 `_Holder` 间接提交 | ✅ | 直接使用 `XxxWorker._process_range` |
| 无独立 `_load_xxx_config` | ✅ | 配置加载内联在 `load_config()` 中 |
| 无 `apps/*/database/` | ✅ | 全部使用 `database.repositories.*` |
| 步骤编排 `with self.step()` | ✅ | 全部 Worker 使用标准步骤编排 |
| 多线程 `split_task_ranges` + `run_thread_pool` + `@staticmethod` | ✅ | 所有多线程 Worker 遵循此模式 |
| Worker 注册 `__init__.py` | ✅ | `importlib` 注册 + `__all__` 导出 |
| 应用 main 编排 | ✅ | `_WORKER_CLASSES` 列表 + `run_standard_pipeline` |

#### ❌ 不合规项

##### 问题 1：Config 类名冲突 — `CleansingConfig` 重复 🔴高 ✅ 已修复

Workers 5/6/7/8 均使用相同的 `CleansingConfig` 类名，违反命名约定（应为 `XxxConfig`）。

| Worker | 当前类名 | 应改为 |
|--------|----------|--------|
| 5_cn_eng_mixed_cleansing | `CleansingConfig` | `CnEngMixedCleansingConfig` |
| 6_cn_pure_cleansing | `CleansingConfig` | `CnPureCleansingConfig` |
| 7_eng_pure_cleansing | `CleansingConfig` | `EngPureCleansingConfig` |
| 8_none_lang_cleansing | `CleansingConfig` | `NoneLangCleansingConfig` |

**影响**：虽然各文件独立不冲突，但在调试、日志、类型提示中难以区分；且违反规范中"目录名 → PascalCase + Config"的命名约定。

**修复状态**：已全部重命名为独立 Config 类名。

##### 问题 2：run.py 中 if/for/函数调用缺少单行中文注释 🟡中

规范要求 `run.py` 中的 `if` 判断、`for` 循环、函数调用必须加单行中文注释。以下 Worker 存在遗漏：

| Worker | 典型缺失位置 |
|--------|-------------|
| 2_cde_trial | `_process_range` 中 `for row in rows`、`if record is None`、`if len(pending) >= batch_size` 等缺少注释 |
| 3_ctr | 同上，结构与 Worker 2 一致 |
| 4_normalize_name | `if not record_id`、`if cn == "无"`、`if len(pending) >= batch_size` 等缺少注释 |
| 5-8_cleansing | `if not old_clean_name.strip()`、`if new_clean_name == old_clean_name` 等缺少注释 |
| 9_classify | `if not text_for_classify`、`if is_cn_and_parens_only`、`if new_category != old_category` 等缺少注释 |
| 10_cn_match | `_process_region_fallback_range` 中多处 `if`/`for` 缺少注释 |
| 11_cn_baidu_baike | `_process_range` 中大量 `if`/`for` 缺少注释 |
| 12_cn_similarity | `_process_range` 中 `if not clean_name`、`if not source or not third_party_id` 等缺少注释 |
| 13_cn_similarity_apply | `_process_range` 中多处 `if`/`for` 缺少注释 |

**建议**：逐文件补充，注释应说明业务意图而非翻译代码。例如：

```python
# 当前
if not old_clean_name.strip():
    stats["skipped"] += 1

# 建议
if not old_clean_name.strip():                    # 空 clean_name 无需清洗
    stats["skipped"] += 1
```

##### 问题 3：浏览器 Worker 未显式关闭 context 🟡中 ✅ 已修复

Worker 11 (`CnBaiduBaikeWorker`) 的浏览器生命周期管理：

```python
# 原实现
with sync_playwright() as playwright:
    browser = create_browser(playwright, cfg)
    try:
        context = create_browser_context(browser, cfg)
        # ... 使用 context ...
    finally:
        browser.close()  # 仅关闭 browser，未显式关闭 context
```

```python
# 修复后实现
with sync_playwright() as playwright:
    browser = create_browser(playwright, cfg)
    try:
        context = create_browser_context(browser, cfg)
        try:
            # ... 使用 context ...
        finally:
            context.close()  # 显式关闭 context
    finally:
        browser.close()
```

##### 问题 4：Worker 1 缺少批量写入安全机制 🔴高 🟡 部分完成

Worker 1 (`StandardWorker._task_write_db`) 原先在循环中逐条调用 `standard_repo.upsert()`，每条记录独立事务，存在以下问题：

- **性能**：无批量提交，大量记录时逐条 commit 效率低
- **安全性**：无分批提交机制，异常直接计入 error

```python
# 原实现（逐条 upsert，无批量）
for item in grouped_by_clean.values():
    try:
        result = standard_repo.upsert(...)  # 每条独立事务
    except Exception as exc:
        error += 1
```

**当前进展**：已改为 `session_scope(standard_config)` + `standard_repo.upsert(..., commit=False)`，由外层会话统一提交；每条写入包裹 `session.begin_nested()` savepoint，单条失败只回滚当前记录，不影响同批其他记录。尚未新增独立 `batch_upsert` API，因此该项标记为部分完成。

##### 问题 5：Worker 13 `_process_range` 忽略 `cfg` 参数 🟢低 ✅ 已修复

```python
# 原实现
@staticmethod
def _process_range(..., cfg: CNSimilarityApplyConfig, ...):
    _ = cfg  # 参数未使用
```

函数签名中包含 `cfg` 但实际未使用，说明组装逻辑不需要配置。

**修复状态**：已从签名和调用处移除 `cfg` 参数。

### 2.2 代码质量问题

##### 问题 6：utils 模块 docstring 引用错误的 Worker 编号和文件名 🔴高 ✅ 已修复

| 文件 | 原 docstring | 已修正为 |
|------|-------------|----------|
| `name_cn_pure.py` | "供 workers/5_cn_pure_cleansing/task.py 调用" | "供 workers/6_cn_pure_cleansing/run.py 调用" |
| `name_eng_pure.py` | "供 workers/6_eng_pure_cleansing/task.py 调用" | "供 workers/7_eng_pure_cleansing/run.py 调用" |
| `name_none_lang.py` | "供 workers/7_none_lang_cleansing/task.py 调用" | "供 workers/8_none_lang_cleansing/run.py 调用" |

**影响**：误导开发者，且引用了已禁止的 `task.py` 文件名。

**修复状态**：已全部修正为正确的 Worker 编号和 `run.py` 文件名。

##### 问题 7：`constants.py` 为空文件 🟢低 ✅ 已修复

[constants.py](file:///d:/projects/trials/trials-spider/apps/institution/constants.py) 存在但内容为空。

**修复状态**：已删除该空文件。

##### 问题 8：多个 Worker Config 包含未使用的配置字段 🟡中 ✅ 已修复

| Worker | 未使用字段 |
|--------|-----------|
| 10_cn_match | `cde_trial_db_path`, `cfdi_db_path`, `ctr_db_path`, `standard_file` |
| 11_cn_baidu_baike | `cde_trial_db_path`, `cfdi_db_path`, `ctr_db_path`, `standard_file` |
| 12_cn_similarity | `cde_trial_db_path`, `cfdi_db_path`, `ctr_db_path`, `standard_file` |

这些字段在 `load_config()` 中读取并传入 Config，但在 Worker 逻辑中从未使用。可能是历史遗留或为未来预留。

**修复状态**：已从 Workers 10/11/12 的 Config 类和 `load_config()` 中移除未使用字段。

##### 问题 9：`similarity.py` 中存在冗余的私有包装函数 🟡中 ✅ 已修复

```python
# 原冗余私有包装（仅调用公共函数）
def _apply_numeric_consistency_penalty(base_score_01, source_name, target_name, *, token_markers=None):
    return apply_numeric_consistency_penalty(base_score_01, source_name, target_name, token_markers=token_markers)
```

同样的模式还出现在 `_apply_prefix2_consistency_adjustment` 和 `_apply_center_phrase_penalty`。这些私有包装函数仅被 `apply_cn_similarity_adjustments` 调用，完全可以直接调用公共函数。

**修复状态**：已删除三个冗余私有包装函数，`apply_cn_similarity_adjustments` 已改为直接调用公共函数。

##### 问题 10：`cn_match.py` 函数排序不符合自顶向下规范 🟡中 ✅ 已验证

规范要求"对外暴露的公共函数放文件最上方，被调用的私有函数按调用顺序依次向下排列"。

当前 `cn_match.py` 的函数顺序（已调整）：

```
apply_standard_match           (公共，高层)
region_fallback_stats          (公共，高层)
build_region_fallback_update   (公共，底层)
_try_hierarchy_region          (私有，底层)
```

**修复状态**：已将 `_try_hierarchy_region` 移至文件末尾，`region_fallback_stats` 移至 `build_region_fallback_update` 之前，符合"公共函数在上、私有函数在下"的规范。

##### 问题 11：`utils.py` 中私有函数缺少 docstring 🟢低

`_entry_key` 和 `_norm_str_or_none` 两个私有函数缺少 docstring。虽然私有函数不强制要求，但按项目规范建议补充。

##### 问题 12：Worker 子目录 `__init__.py` 未导出 Config 类 🟢低

规范示例中 `__init__.py` 应导出 `XxxWorker` 和 `XxxConfig`：

```python
# 规范要求
from .run import StandardWorker, StandardConfig

# 当前实现（所有子目录均只导出 Worker）
# 实际内容为空，仅由 workers/__init__.py 通过 importlib 动态加载
```

当前各 Worker 子目录的 `__init__.py` 均为空文件，Worker 的加载完全依赖 `workers/__init__.py` 的 `importlib` 机制。虽然功能正常，但不符合规范建议。

### 2.3 问题汇总表

| 编号 | 问题 | 优先级 | 涉及文件 | 状态 |
|------|------|--------|----------|------|
| 1 | Config 类名 `CleansingConfig` 重复 | 🔴高 | workers/5-8/*/run.py | ✅ 已修复 |
| 2 | run.py if/for 缺少中文注释 | 🟡中 | 全部 Worker run.py | ⬜ 待处理 |
| 3 | 浏览器 Worker 未显式关闭 context | 🟡中 | workers/11/run.py | ✅ 已修复 |
| 4 | Worker 1 缺少批量写入安全机制 | 🔴高 | workers/1/run.py | 🟡 部分完成 |
| 5 | Worker 13 `_process_range` 忽略 cfg | 🟢低 | workers/13/run.py | ✅ 已修复 |
| 6 | utils docstring 引用错误编号/文件名 | 🔴高 | utils/name_cn_pure.py, name_eng_pure.py, name_none_lang.py | ✅ 已修复 |
| 7 | constants.py 空文件 | 🟢低 | constants.py | ✅ 已修复 |
| 8 | 多个 Worker Config 含未使用字段 | 🟡中 | workers/10-12/*/run.py | ✅ 已修复 |
| 9 | similarity.py 冗余私有包装函数 | 🟡中 | utils/similarity.py | ✅ 已修复 |
| 10 | cn_match.py 函数排序不规范 | 🟡中 | utils/cn_match.py | ✅ 已修复 |
| 11 | utils.py 私有函数缺 docstring | 🟢低 | utils/utils.py | ⬜ 待处理 |
| 12 | Worker 子目录 __init__.py 未导出 Config | 🟢低 | workers/*/__init__.py | ⬜ 待处理 |

---

## 第三部分：优化提效建议

### 3.1 性能优化

#### 优化 1：Worker 1 改为批量 upsert 🔴高 🟡 部分完成

**原现状**：`StandardWorker._task_write_db` 逐条调用 `standard_repo.upsert()`，每条独立事务，处理数万条记录时效率低。

**当前实现**：已将 `TrialInstitutionRepository.upsert` 增加 `commit` 参数，Worker 1 写入时使用 `commit=False` 和 savepoint 隔离单条异常，最终由 `session_scope` 统一提交，减少逐条 commit。

**优化方案**：

```python
@staticmethod
def _task_write_db(standard_config, standard_rows, logger):
    # ... 聚合逻辑不变 ...

    # 改为分批 upsert
    batch_size = 500
    pending: list[dict] = []
    for item in grouped_by_clean.values():
        try:
            # ... 组装 upsert 参数 ...
            pending.append(upsert_data)
            if len(pending) >= batch_size:
                StandardWorker._flush_upsert_batch(standard_repo, pending, stats, logger)
        except Exception as exc:
            error += 1
            logger.exception("  组装 upsert 数据失败: {}", exc)

    StandardWorker._flush_upsert_batch(standard_repo, pending, stats, logger)

@staticmethod
def _flush_upsert_batch(repo, pending, stats, logger):
    """分批提交，单批失败记录日志并跳过。"""
    if not pending:
        return
    try:
        results = repo.batch_upsert(pending)
        # ... 统计 ...
    except Exception:
        logger.warning("  批量 upsert 失败，跳过该批 %d 条", len(pending))
        stats["error"] += len(pending)
    pending.clear()
```

**预期收益**：写入性能提升 3-5 倍（从逐条 commit 改为批量 commit）。

#### 优化 2：相似度计算去噪缓存跨线程共享 🟡中

**现状**：Worker 12 (`CnSimilarityWorker._process_range`) 中每个线程维护独立的 `denoise_cache`，相同标准名在不同线程中重复去噪计算。

**优化方案**：在 `_execute_steps` 中预计算全量标准名的去噪结果，传入各线程：

```python
# 步骤3中预计算
denoise_cache = {}
for name in standard_clean_names_all:
    denoise_cache[name] = denoise_cn_institution_text(name)

# 传入各线程
results = self._run_thread_fetch(cfg, task_ranges, ..., denoise_cache)
```

**预期收益**：避免重复去噪计算，减少 CPU 开销；标准名数量大时效果显著。

#### 优化 3：Worker 2/3 的 keyset 分页优化 🟢低

**现状**：`_fetch_institution_rows_by_index` 使用 `OFFSET + LIMIT` 定位起始 ID，再 `WHERE id >= start_id` 范围查询。当 OFFSET 很大时（如 10 万+），定位本身较慢。

**优化方案**：如果源表 ID 连续或近似连续，可直接用 `WHERE id BETWEEN start_id AND end_id`，避免 OFFSET：

```python
@staticmethod
def _fetch_institution_rows_by_index(read_session, start_idx, limit):
    # 当前：OFFSET 定位 → WHERE id >= start_id
    # 优化：若 ID 连续，直接计算 start_id
    min_id = read_session.query(func.min(CDETrialInstitution.id)).scalar()
    start_id = min_id + start_idx  # 假设 ID 近似连续
    return read_session.query(CDETrialInstitution).filter(
        CDETrialInstitution.id >= start_id
    ).order_by(CDETrialInstitution.id).limit(limit).all()
```

**注意**：此优化依赖 ID 分布特征，需验证源表 ID 是否近似连续。如 ID 有大量空洞，仍应使用当前 OFFSET 方案。

### 3.2 代码冗余与可复用性

#### 优化 4：提取清洗 Worker 公共步骤模板 🟡中

**现状**：Workers 5-8 的 `_execute_steps` 和 `_process_range` 结构高度相似，仅清洗函数和 category 不同：

```python
# Worker 5/6/7/8 的 _execute_steps 几乎完全相同：
with self.step(1, "加载配置和初始化"): ...
with self.step(2, "获取 category=xxx 的记录总数"): ...
with self.step(3, "划分任务范围"): ...
with self.step(4, "多线程按任务范围清洗"): ...
with self.step(5, "汇总结果"): ...
```

**优化方案**：虽然规范不建议引入中间基类，但可以在 `utils/` 中提供纯函数模板，减少结构重复：

```python
# utils/cleansing_template.py

def execute_cleansing_steps(worker, category: str, clean_fn, step_descriptions: dict | None = None):
    """清洗 Worker 通用步骤编排。

    Args:
        worker: BaseWorker 实例（需有 load_config_safe / step / split_task_ranges 等方法）
        category: 筛选的 category 值
        clean_fn: 清洗函数 (str) -> str
        step_descriptions: 自定义步骤描述
    """
    with worker.step(1, step_descriptions.get(1, "加载配置和初始化")):
        cfg = worker.load_config_safe()
        worker.require_str(cfg.database_path, "database_path")
    # ... 后续步骤 ...
```

**权衡**：规范明确不建议引入 `CategoryCleansingWorker` 等中间基类，但纯函数模板不涉及生命周期和配置继承，属于可接受的复用方式。当前阶段建议**仅记录此优化**，待清洗逻辑稳定后再实施。

#### 优化 5：移除 similarity.py 冗余包装函数 🟡中

**现状**：3 个私有包装函数仅透传调用公共函数：

```python
def _apply_numeric_consistency_penalty(base_score_01, source_name, target_name, *, token_markers=None):
    return apply_numeric_consistency_penalty(base_score_01, source_name, target_name, token_markers=token_markers)
```

**优化方案**：直接在 `apply_cn_similarity_adjustments` 中调用公共函数：

```python
def apply_cn_similarity_adjustments(base_score_01, source_name, target_name, *, numeric_token_markers=None):
    x = apply_numeric_consistency_penalty(base_score_01, source_name, target_name, token_markers=numeric_token_markers)
    x = apply_prefix2_consistency_adjustment(x, source_name, target_name)
    x = apply_center_phrase_penalty(x, source_name, target_name)
    return max(0.0, min(1.0, float(x)))
```

删除 `_apply_numeric_consistency_penalty`、`_apply_prefix2_consistency_adjustment`、`_apply_center_phrase_penalty` 三个冗余函数。

### 3.3 数据质量与业务逻辑

#### 优化 6：Worker 8 (none_lang_cleansing) 清洗逻辑增强 🟡中

**现状**：`clean_none_lang_name` 仅做 `strip()`，Worker 8 将 `clean_name` 统一置空。这意味着所有 `none_lang` 类别的记录清洗后 `clean_name` 为空，可能丢失有用信息。

**建议**：
1. 分析 `none_lang` 类别的数据特征，确认是否真的"无语言"
2. 考虑对含数字/符号的名称做基础清洗（如去除特殊符号、统一数字格式）
3. 如果确认无需清洗，应在 Worker 和函数 docstring 中明确说明设计意图

#### 优化 7：Worker 11 百度百科采集增加重试机制 🟡中

**现状**：页面超时直接计入 error，无重试。网络波动可能导致有效匹配被跳过。

**优化方案**：

```python
# 在 _process_range 中增加单次重试
max_retries = 1
for attempt in range(max_retries + 1):
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=page_timeout)
        break
    except PlaywrightTimeoutError:
        if attempt < max_retries:
            logger.debug("  线程{}: 页面超时，重试 {}/{}: name={}", thread_id, attempt + 1, max_retries, clean_name)
            continue
        raise
```

**预期收益**：减少因网络抖动导致的误跳过，提高匹配覆盖率。

#### 优化 8：Worker 10 地址回退增加解析结果缓存 🟢低

**现状**：`build_region_fallback_update` 对每条记录独立调用 `parse_address_with_region_json`，相同地址可能重复解析。

**优化方案**：在 `_process_region_fallback_range` 中增加地址解析缓存：

```python
parse_cache: dict[str, tuple] = {}

def _cached_parse(address: str) -> tuple:
    if address not in parse_cache:
        parse_cache[address] = parse_address_with_region_json(address, standard_region_json)
    return parse_cache[address]
```

**预期收益**：地址重复率高时减少解析计算量。

### 3.4 可维护性优化

#### 优化 9：统一进度条生命周期管理 🟡中

**现状**：各 Worker 的进度条创建和关闭位置不一致：

| Worker | pbar 创建位置 | pbar 关闭方式 |
|--------|-------------|-------------|
| 2/3 | session_scope 内，try 块中 | try 块内 `pbar.close()` |
| 5-8 | session_scope 外，try 块前 | finally 块中 `pbar.close()` |
| 9 | session_scope 外，try 块前 | finally 块中 `pbar.close()` |
| 10 | session_scope 内，try 块中 | try/finally 中 `pbar.close()` |
| 12 | session_scope 外，try 块前 | finally 块中 `pbar.close()` |

**问题**：Workers 2/3 在 try 块内关闭 pbar，如果 `session_scope` 抛异常，pbar 不会被关闭。

**建议**：统一为"try 前创建 + finally 关闭"模式：

```python
pbar = create_tqdm(total=total, desc=..., unit="条", position=position, leave=False)
try:
    with session_scope(cfg) as session:
        # ... 处理逻辑 ...
except Exception as exc:
    # ... 异常处理 ...
finally:
    with _lock:
        pbar.close()
```

#### 优化 10：补充 Worker 子目录 `__init__.py` 导出 🟢低

**现状**：各 Worker 子目录的 `__init__.py` 均为空文件。

**建议**：按规范补充导出：

```python
# workers/1_standard/__init__.py
from .run import StandardWorker, StandardConfig

__all__ = ["StandardWorker", "StandardConfig"]
```

#### 优化 11：清理未使用的 Config 字段 🟡中

移除 Workers 10/11/12 中未使用的 `cde_trial_db_path`、`cfdi_db_path`、`ctr_db_path`、`standard_file` 字段，以及对应的 `load_config()` 读取逻辑。如确为未来预留，应在 Config docstring 中标注。

### 3.5 优化建议优先级汇总

| 优先级 | 编号 | 优化项 | 预期收益 | 实施难度 | 状态 |
|--------|------|--------|----------|----------|------|
| 🔴高 | 1 | Worker 1 改为批量 upsert | 写入性能 3-5x | 中 | 🟡 部分完成 |
| 🔴高 | 4 | 修复 utils docstring 引用 | 消除误导 | 低 | ✅ 已修复 |
| 🟡中 | 2 | 补充 run.py 中文注释 | 可读性 | 低（逐文件） | ⬜ |
| 🟡中 | 3 | 浏览器 Worker 显式关闭 context | 资源安全 | 低 | ✅ 已修复 |
| 🟡中 | 5 | 相似度去噪缓存跨线程共享 | 减少 CPU | 低 | ⬜ |
| 🟡中 | 6 | 移除冗余包装函数 | 代码简洁 | 低 | ✅ 已修复 |
| 🟡中 | 7 | Worker 8 清洗逻辑增强 | 数据质量 | 中 | ⬜ |
| 🟡中 | 8 | 百度百科增加重试 | 匹配覆盖率 | 低 | ⬜ |
| 🟡中 | 9 | 统一进度条生命周期 | 健壮性 | 低 | ⬜ |
| 🟡中 | 10 | 清理未使用 Config 字段 | 可维护性 | 低 | ✅ 已修复 |
| 🟡中 | 11 | 修复 cn_match.py 函数排序 | 规范合规 | 低 | ✅ 已修复 |
| 🟢低 | 12 | Config 类名重命名 | 规范合规 | 低 | ✅ 已修复 |
| 🟢低 | 13 | 地址解析缓存 | 性能 | 低 | ⬜ |
| 🟢低 | 14 | keyset 分页优化 | 大数据集性能 | 中 | ⬜ |
| 🟢低 | 15 | 补充 __init__.py 导出 | 规范合规 | 低 | ⬜ |
| 🟢低 | 16 | 清理空 constants.py | 代码整洁 | 低 | ✅ 已修复 |

---

## 附录：修改建议执行路线图

### 阶段一：规范合规 ✅ 已完成

1. ✅ 重命名 `CleansingConfig` → 各 Worker 独立 Config 名
2. ✅ 修复 utils docstring 中错误的 Worker 编号和文件名引用
3. ✅ 修复 `cn_match.py` 函数排序
4. ✅ 移除 `similarity.py` 冗余包装函数
5. ✅ 删除空 `constants.py`
6. ⬜ 补充 `utils.py` 私有函数 docstring

### 阶段二：健壮性提升 🟡 部分完成

1. 🟡 Worker 1 改为批量 upsert，异常跳过（已统一提交 + savepoint 隔离，batch_upsert API 待补）
2. ✅ Worker 11 浏览器 context 显式关闭
3. ⬜ 统一所有 Worker 进度条生命周期
4. ⬜ Worker 11 增加页面加载重试
5. ✅ 移除 Worker 13 未使用的 `cfg` 参数
6. ✅ 清理 Workers 10/11/12 未使用 Config 字段

### 阶段三：注释与可维护性

1. ⬜ 逐文件补充 run.py 中文注释
2. ⬜ 补充 Worker 子目录 `__init__.py` 导出
3. ⬜ 分析并增强 Worker 8 清洗逻辑

### 阶段四：性能优化（按需）

1. ⬜ 相似度去噪缓存跨线程共享
2. ⬜ 地址解析缓存
3. ⬜ keyset 分页优化（需验证 ID 分布）
4. ⬜ 清洗 Worker 公共步骤模板（待逻辑稳定后）
