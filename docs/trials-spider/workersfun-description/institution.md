# Institution Workers 功能清单说明

## 一、项目定位

`apps/institution/workers` 目录包含 **16 个 worker** 模块，负责**机构名称清理与映射**。该模块从 CDE、CTR（ChiCTR）、CFDI 等数据源提取机构名称，进行清洗、分类、匹配和标准化处理，最终建立统一的机构名称库。

核心数据流：

```
数据源 (CDE/CTR) → trials_institution_project (名称项目表) → 清洗/分类/匹配 → trials_institution (标准机构库)
```

各 worker 由 `main.py` 统一调度，按顺序执行。每个 worker 继承 `BaseWorker`，实现 `execute()` 方法。

---

## 二、Worker 执行流水线

### 2.1 执行顺序

```
 1. standard                         标准机构名称基础数据
 2. cde_trial                        CDE 数据机构名称提取
 3. ctr                              CTR 数据机构名称提取
 4. normalize_name                   机构名称规范化（name → clean_name）
 5. cn_eng_mixed_cleansing           中英混合名称清洗
 6. cn_pure_cleansing                纯中文名称清洗
 7. eng_pure_cleansing               纯英文名称清洗
 8. none_lang_cleansing              无语言名称清洗
 9. classify                         数据分类（按 clean_name 重新判定 category）
10. cn_match                         中文匹配（精确匹配标准机构 + 地址回退）
11. cn_baidu_baike                   百度百科机构名称解析
12. cn_similarity                    中文相似度匹配
13. cn_similarity_apply              相似度匹配落库（写回项目表 + 别名）
14. clean_cde_trial                  CDE 试验机构数据清洗（回写 institution_clean_name）
15. cde_trial_institution_statistics CDE 试验机构维度统计
16. clean_ctr                        CTR 试验机构数据清洗（回写 institution_clean_name）
```

### 2.2 流水线依赖关系

```
standard (1)
  │
  ├── cde_trial (2) ──→ normalize_name (4) ──→ 清洗 (5-8) ──→ classify (9)
  │                                                              │
  └── ctr (3) ────────→ normalize_name (4) ──→ 清洗 (5-8) ──→ classify (9)
                                                                 │
                                    cn_match (10) ←──────────────┘
                                         │
                                    cn_baidu_baike (11)
                                         │
                                    cn_similarity (12)
                                         │
                                    cn_similarity_apply (13)
                                         │
                    ┌────────────────────┤
                    │                    │
          clean_cde_trial (14)    clean_ctr (16)
                    │
    cde_trial_institution_statistics (15)
```

### 2.3 核心数据表

```
trials_institution (标准机构库，含 aliases、is_manual，由 standard worker 写入)
    │
    ├── trials_institution_project (名称项目表，各数据源提取的机构名称)
    │       ├── name          原始名称
    │       ├── clean_name    规范化/清洗后的名称
    │       ├── category      语言分类（cn_pure/cn_eng_mixed/eng_pure/none_lang）
    │       ├── is_manual     是否人工维护（0=自动, 1=人工）
    │       ├── source        数据来源（cde_trial/ctr_trial）
    │       └── uid           关联的标准机构 uid
    │
    ├── trials_institution_similarity (相似度匹配中间表)
    │
    ├── cde_trial_institution / cde_trial_investigator (CDE 源表)
    │       └── institution_clean_name  清洗后的标准机构名称
    │
    ├── ctr_trial_institution / ctr_trial_investigator (CTR 源表)
    │       └── institution_clean_name  清洗后的标准机构名称
    │
    └── cde_trial_institution_statistic (机构维度统计表)
```

---

## 三、关键字段状态变化追踪

以下追踪 `trials_institution_project` 表中关键字段在流水线各阶段的状态变化：

| Worker                      | name     | clean_name | category | is_manual   | uid      | aliases（标准机构） | 说明                                                               |
| --------------------------- | -------- | ---------- | -------- | ----------- | -------- | ------------------- | ------------------------------------------------------------------ |
| 1. standard                 | —        | —          | —        | **写入 0**  | —        | —                   | 操作标准机构表，新增 is_manual=0，修改不改 is_manual               |
| **2. cde_trial**            | **写入** | 空         | **写入** | 0           | 空       | —                   | 从 CDE 源表提取 name，自动分类                                     |
| 3. ctr                      | 写入     | 空         | 写入     | 0           | 空       | —                   | 从 CTR 源表提取 name，自动分类                                     |
| **4. normalize_name**       | 不变     | **写入**   | **更新** | 0           | 空       | —                   | 对 is_manual=0 的记录：name → clean_name，重新分类                 |
| 5-8. 清洗                   | 不变     | 可能更新   | 不变     | 不变        | 空       | —                   | 按语言类型清洗 name/clean_name                                     |
| **9. classify**             | 不变     | 不变       | **更新** | 不变        | 空       | —                   | 基于 clean_name（或 name）重新判定 category                        |
| **10. cn_match**            | 不变     | **更新**   | 不变     | **可能置1** | **写入** | **追加**            | 精确匹配标准机构，写回标准字段；若标准机构为人工维护则 is_manual=1 |
| 11. cn_baidu_baike          | 不变     | 不变       | 不变     | 不变        | 不变     | **追加**            | 百度百科补充别名                                                   |
| 12. cn_similarity           | 不变     | 不变       | 不变     | 不变        | 不变     | —                   | 写入相似度中间表，不更新项目表                                     |
| **13. cn_similarity_apply** | 不变     | **更新**   | **更新** | 不变        | 不变     | **追加**            | 高相似度记录自动落库，不标记 is_manual                             |
| 14. clean_cde_trial         | —        | —          | —        | —           | —        | —                   | 操作 CDE 源表 institution_clean_name                               |
| 15. statistics              | —        | —          | —        | —           | —        | —                   | 聚合统计，不修改数据                                               |
| 16. clean_ctr               | —        | —          | —        | —           | —        | —                   | 操作 CTR 源表 institution_clean_name                               |

---

## 四、Worker 功能详解

### 1. standard - 标准机构名称基础数据

| 属性         | 说明                                                                                                                                   |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| **功能**     | 从 CFDI 数据库读取机构名称，清洗后生成标准机构记录（含别名），写入标准机构库                                                           |
| **执行方式** | 单线程同步                                                                                                                             |
| **操作表**   | 读 `cfdi_institution`（跨库）→ 写 `trials_institution`                                                                                 |
| **核心逻辑** | 全量读取 CFDI 机构表，逐行清洗名称、拆分别名，按 `clean_name` 聚合；构建 `trials_institution` 的 name/alias 索引，比对后执行新增或修改 |

**写入字段**：`name`、`clean_name`、`aliases`（JSON 数组，去重排序）、`is_manual`（新增时置为 0，修改时不改）、`country`、`province`、`city`、`district`、`address`、`registration_time`、`registration_status`、`source="cfdi"`

**匹配规则**：`cfdi_institution.institution_name` 精确匹配 `trials_institution.name` 或 `trials_institution.aliases` JSON 数组中的任一项。命中则**修改**（仅更新 6 个地址字段），未命中则**新增**（`is_manual=0`）。

**修改字段**：`province`、`city`、`district`、`address`、`registration_time`、`registration_status`（**不修改 `is_manual`、`aliases`、`clean_name`**）

**步骤**：

| 步骤 | 名称           | 说明                                                                                                                                                                  |
| ---- | -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | 加载配置       | 读取 standard 配置，包括数据库路径、CFDI 数据库路径等                                                                                                                 |
| 2    | 读取 CFDI 数据 | 全量查询 `cfdi_institution`，逐行调用 `clean_cfdi_name()` 清洗名称，`split_name_to_aliases()` 拆分别名，按 `(原始名称, 别名)` 去重，产出 `standard_rows` 扩展条目列表 |
| 3    | 构建名称索引   | 读取 `trials_institution` 全量数据，将 `name` 和 `aliases` JSON 数组平铺，构建 `{name_or_alias → standard_id}` 索引，用于 O(1) 存在性判断                             |
| 4    | 比对索引写入   | 按 `clean_name` 聚合 aliases 与地址字段，用 `institution_name` 查索引：命中 → 更新 6 个地址字段；未命中 → 新增（`is_manual=0`），含 savepoint 隔离                    |

---

### 2. cde_trial - CDE 数据机构名称提取

| 属性         | 说明                                                         |
| ------------ | ------------------------------------------------------------ |
| **功能**     | 从 CDE 试验数据库提取机构名称，写入名称项目表                |
| **执行方式** | 多线程（keyset 分页读 + 批量 upsert）                        |
| **操作表**   | 读 `cde_trial_institution` → 写 `trials_institution_project` |
| **核心逻辑** | 读取 CDE 机构数据，组装 upsert 记录，写入名称项目表          |

**写入字段**：`name`、`source="cde_trial"`、`category`（自动分类）、`third_party_id`（登记号）、`country`、`province`、`city`、`address`

**步骤**：

| 步骤 | 名称           | 说明                                               |
| ---- | -------------- | -------------------------------------------------- |
| 1    | 加载配置       | 读取 cde_trial 配置，包括 CDE 数据库路径、线程数等 |
| 2    | 获取待处理记录 | 从 `cde_trial_institution` 表查询记录总数          |
| 3    | 任务分配       | 根据线程数切分任务范围                             |
| 4    | 多线程处理     | 使用 ThreadPoolExecutor 并发执行提取和批量 upsert  |
| 5    | 汇总结果       | 输出新增数、跳过数、错误数                         |

---

### 3. ctr - CTR 数据机构名称提取

| 属性         | 说明                                                         |
| ------------ | ------------------------------------------------------------ |
| **功能**     | 从 CTR 试验数据库提取机构名称，写入名称项目表                |
| **执行方式** | 多线程（keyset 分页读 + 批量 upsert）                        |
| **操作表**   | 读 `ctr_trial_institution` → 写 `trials_institution_project` |
| **核心逻辑** | 读取 CTR 机构数据，组装 upsert 记录，写入名称项目表          |

**写入字段**：`name`、`source="ctr_trial"`、`category`（自动分类）、`third_party_id`（登记号）、`country`、`province`、`city`、`district`、`address`

**步骤**：

| 步骤 | 名称           | 说明                                              |
| ---- | -------------- | ------------------------------------------------- |
| 1    | 加载配置       | 读取 ctr 配置，包括 CTR 数据库路径、线程数等      |
| 2    | 获取待处理记录 | 从 `ctr_trial_institution` 表查询记录总数         |
| 3    | 任务分配       | 根据线程数切分任务范围                            |
| 4    | 多线程处理     | 使用 ThreadPoolExecutor 并发执行提取和批量 upsert |
| 5    | 汇总结果       | 输出新增数、跳过数、错误数                        |

---

### 4. normalize_name - 机构名称规范化

| 属性         | 说明                                                                  |
| ------------ | --------------------------------------------------------------------- |
| **功能**     | 对 `is_manual=0` 的记录，将 `name` 规范化为 `clean_name`，并重新分类  |
| **执行方式** | 多线程（keyset 分页读 + 批量 update）                                 |
| **操作表**   | `trials_institution_project`                                          |
| **核心逻辑** | 调用 `normalize_name()` 清洗原始名称，调用 `classify_name()` 重新分类 |

**修改字段**：`clean_name`（写入）、`category`（更新）

**步骤**：

| 步骤 | 名称           | 说明                                                    |
| ---- | -------------- | ------------------------------------------------------- |
| 1    | 加载配置       | 读取 normalize_name 配置，包括线程数、批量大小          |
| 2    | 获取待处理记录 | 统计 `is_manual=0` 的记录总数                           |
| 3    | 任务分配       | 根据线程数切分任务范围                                  |
| 4    | 多线程处理     | keyset 分页读取 → `normalize_name()` 清洗 → 批量 update |
| 5    | 汇总结果       | 输出处理数、成功数、跳过数、错误数                      |

---

### 5. cn_eng_mixed_cleansing - 中英混合名称清洗

| 属性         | 说明                                                              |
| ------------ | ----------------------------------------------------------------- |
| **功能**     | 清洗中英混合的机构名称                                            |
| **执行方式** | 多线程                                                            |
| **操作表**   | `trials_institution_project`（category 为 `cn_eng_mixed` 的记录） |
| **核心逻辑** | 识别中英混合名称，提取和标准化                                    |

**步骤**：

| 步骤 | 名称           | 说明                       |
| ---- | -------------- | -------------------------- |
| 1    | 加载配置       | 读取中英混合清洗配置       |
| 2    | 查询待处理记录 | 查询需要清洗的中英混合名称 |
| 3    | 任务分配       | 根据线程数切分任务范围     |
| 4    | 多线程清洗     | 并发执行名称清洗任务       |
| 5    | 汇总结果       | 输出处理数、成功数、失败数 |

---

### 6. cn_pure_cleansing - 纯中文名称清洗

| 属性         | 说明                                                         |
| ------------ | ------------------------------------------------------------ |
| **功能**     | 清洗纯中文的机构名称                                         |
| **执行方式** | 多线程                                                       |
| **操作表**   | `trials_institution_project`（category 为 `cn_pure` 的记录） |
| **核心逻辑** | 识别纯中文名称，去除冗余字符，标准化                         |

**步骤**：

| 步骤 | 名称           | 说明                       |
| ---- | -------------- | -------------------------- |
| 1    | 加载配置       | 读取纯中文清洗配置         |
| 2    | 查询待处理记录 | 查询需要清洗的纯中文名称   |
| 3    | 任务分配       | 根据线程数切分任务范围     |
| 4    | 多线程清洗     | 并发执行名称清洗任务       |
| 5    | 汇总结果       | 输出处理数、成功数、失败数 |

---

### 7. eng_pure_cleansing - 纯英文名称清洗

| 属性         | 说明                                                          |
| ------------ | ------------------------------------------------------------- |
| **功能**     | 清洗纯英文的机构名称                                          |
| **执行方式** | 多线程                                                        |
| **操作表**   | `trials_institution_project`（category 为 `eng_pure` 的记录） |
| **核心逻辑** | 识别纯英文名称，大小写规范化，去除冗余字符                    |

**步骤**：

| 步骤 | 名称           | 说明                       |
| ---- | -------------- | -------------------------- |
| 1    | 加载配置       | 读取纯英文清洗配置         |
| 2    | 查询待处理记录 | 查询需要清洗的纯英文名称   |
| 3    | 任务分配       | 根据线程数切分任务范围     |
| 4    | 多线程清洗     | 并发执行名称清洗任务       |
| 5    | 汇总结果       | 输出处理数、成功数、失败数 |

---

### 8. none_lang_cleansing - 无语言名称清洗

| 属性         | 说明                                                           |
| ------------ | -------------------------------------------------------------- |
| **功能**     | 清洗无法识别语言的机构名称                                     |
| **执行方式** | 多线程                                                         |
| **操作表**   | `trials_institution_project`（category 为 `none_lang` 的记录） |
| **核心逻辑** | 处理特殊字符、数字、符号等异常名称                             |

**步骤**：

| 步骤 | 名称           | 说明                       |
| ---- | -------------- | -------------------------- |
| 1    | 加载配置       | 读取无语言清洗配置         |
| 2    | 查询待处理记录 | 查询需要清洗的异常名称     |
| 3    | 任务分配       | 根据线程数切分任务范围     |
| 4    | 多线程清洗     | 并发执行名称清洗任务       |
| 5    | 汇总结果       | 输出处理数、成功数、失败数 |

---

### 9. classify - 数据分类

| 属性         | 说明                                                                |
| ------------ | ------------------------------------------------------------------- |
| **功能**     | 基于 `clean_name`（或 `name`）重新判定语言分类                      |
| **执行方式** | 多线程                                                              |
| **操作表**   | `trials_institution_project`                                        |
| **核心逻辑** | 调用 `classify_name()` 重新分类，仅含中文与括号的强制归为 `cn_pure` |

**修改字段**：`category`（更新，仅当分类变化时）

**步骤**：

| 步骤 | 名称           | 说明                                           |
| ---- | -------------- | ---------------------------------------------- |
| 1    | 加载配置       | 读取分类配置                                   |
| 2    | 获取待处理记录 | 从 `trials_institution_project` 表查询所有记录 |
| 3    | 任务分配       | 根据线程数切分任务范围                         |
| 4    | 多线程分类     | 并发执行语言分类任务                           |
| 5    | 汇总结果       | 输出处理数、更新数、跳过数、错误数             |

---

### 10. cn_match - 中文匹配

| 属性         | 说明                                                                                                     |
| ------------ | -------------------------------------------------------------------------------------------------------- |
| **功能**     | 将中文机构名称与标准机构库进行精确匹配，并追加别名                                                       |
| **执行方式** | 两阶段：单线程分组匹配 + 多线程地址回退                                                                  |
| **操作表**   | 读 `trials_institution`（构建索引）→ 写 `trials_institution_project` → 更新 `trials_institution.aliases` |
| **核心逻辑** | 按 `clean_name` 分组精确匹配标准机构索引；匹配成功则批量写回标准字段；剩余记录用地址 JSON 回退填充省市区 |

**修改字段**：`trials_institution_project` 的 `clean_name`、`uid`、`country`、`province`、`city`、`district`、`address`、`is_manual`（标准机构为人工维护时置 1）；`trials_institution.aliases`（追加匹配到的 name）

**步骤**：

| 步骤 | 名称                     | 说明                                                    |
| ---- | ------------------------ | ------------------------------------------------------- |
| 1    | 加载配置                 | 读取中文匹配配置，包括线程数、批量大小、地址 JSON 路径  |
| 2    | 预加载标准机构列表       | 平铺 aliases，构建 `raw_clean_name → 标准字段` 哈希索引 |
| 3    | 加载标准地址 region JSON | 省市区层级结构，用于地址回退                            |
| 4    | 获取候选记录             | 查询 `category=cn_pure` 且 `is_manual=0` 的记录总数     |
| 5    | 标准分组匹配             | 按 `clean_name` 分组精确匹配，命中则批量写回标准字段    |
| 6    | 追加 aliases             | 将匹配成功的 name 批量追加到标准机构 `aliases` 字段     |
| 7    | 获取剩余记录             | 统计匹配后剩余的候选记录数及 ID 范围                    |
| 8    | 多线程地址回退           | 对剩余记录，根据地址信息解析省市区并写回                |
| 9    | 汇总结果                 | 输出标准匹配 + 地址回退的总计                           |

---

### 11. cn_baidu_baike - 百度百科机构名称解析

| 属性         | 说明                                                                                   |
| ------------ | -------------------------------------------------------------------------------------- |
| **功能**     | 通过百度百科解析机构名称，获取标准名称和别名                                           |
| **执行方式** | 多线程（Playwright 浏览器自动化）                                                      |
| **操作表**   | `trials_institution.aliases`（追加别名）、`trials_institution_project`（更新匹配结果） |
| **核心逻辑** | 访问百度百科页面，提取机构信息，更新别名库，再用最新别名重新匹配                       |

**步骤**：

| 步骤 | 名称             | 说明                                       |
| ---- | ---------------- | ------------------------------------------ |
| 1    | 加载配置         | 读取百度百科配置，包括基础链接、忽略文件等 |
| 2    | 读取忽略文件     | 构建需要忽略的机构名称集合                 |
| 3    | 获取待处理分组   | 查询未匹配的中文机构名称分组               |
| 4    | 任务分配         | 根据线程数切分任务范围                     |
| 5    | 多线程解析       | 并发访问百度百科，提取机构信息             |
| 6    | 更新别名         | 单线程更新标准机构的别名                   |
| 7    | 追加忽略文件     | 将本次检索过的名称追加到忽略文件           |
| 8    | 获取最新标准列表 | 获取包含别名的最新标准机构列表             |
| 9    | 更新匹配结果     | 根据最新别名更新机构名称匹配               |
| 10   | 汇总结果         | 输出处理数、打开成功数、错误数             |

---

### 12. cn_similarity - 中文相似度匹配

| 属性         | 说明                                                 |
| ------------ | ---------------------------------------------------- |
| **功能**     | 使用相似度算法匹配中文机构名称，生成匹配建议         |
| **执行方式** | 多线程                                               |
| **操作表**   | 写 `trials_institution_similarity`（中间表）         |
| **核心逻辑** | 计算名称相似度，推荐可能的匹配结果，写入相似度中间表 |

**步骤**：

| 步骤 | 名称           | 说明                         |
| ---- | -------------- | ---------------------------- |
| 1    | 加载配置       | 读取相似度匹配配置           |
| 2    | 获取待匹配记录 | 查询未匹配的中文机构名称     |
| 3    | 任务分配       | 根据线程数切分任务范围       |
| 4    | 多线程计算     | 并发计算相似度，生成匹配建议 |
| 5    | 汇总结果       | 输出处理数、匹配数、错误数   |

---

### 13. cn_similarity_apply - 相似度匹配落库

| 属性         | 说明                                                                                                            |
| ------------ | --------------------------------------------------------------------------------------------------------------- |
| **功能**     | 读取相似度中间表，将高置信度结果自动落库到标准机构与名称项目表                                                  |
| **执行方式** | 多线程组装 + 单线程写回                                                                                         |
| **操作表**   | 读 `trials_institution_similarity` → 写 `trials_institution_project` → 更新 `trials_institution.aliases`        |
| **核心逻辑** | 筛选 `similarity >= 阈值` 且省份一致的记录，按 `source_name` 去重后，批量写回标准字段并追加别名，最后清空中间表 |

**修改字段**：`trials_institution_project` 的 `clean_name`、`country`、`province`、`city`、`district`、`address`、`category`（置为 `cn_pure`，**不标记 is_manual**）；`trials_institution.aliases`（追加 name 和 source_name）

**关键配置**：`similarity_followup_above`（阈值，默认 0.89）、`clear_similarity_after_apply`（落库后是否清空中间表）

**步骤**：

| 步骤 | 名称                  | 说明                                                                 |
| ---- | --------------------- | -------------------------------------------------------------------- |
| 1    | 加载配置              | 读取相似度落库配置                                                   |
| 2    | 读取待处理 similarity | 查询 `similarity >= 阈值` 且省份一致的记录，按 source_name 去重      |
| 3    | 预加载标准机构全表    | 构建 uid → 标准机构映射，供子线程只读                                |
| 4    | 划分任务范围          | 按线程数等分待处理记录区间                                           |
| 5    | 多线程组装操作        | 并发组装 name_operations（项目表同步）和 alias_additions（别名增量） |
| 6    | 统一更新项目表        | 单线程批量写回 `trials_institution_project`，不标记 is_manual        |
| 7    | 统一回写别名          | 单线程批量写回 `trials_institution.aliases`，合并去重排序            |
| 8    | 清空中间表            | 落库成功后清空 `trials_institution_similarity`                       |
| 9    | 汇总结果              | 输出处理数、更新数、跳过数、错误数                                   |

---

### 14. clean_cde_trial - CDE 试验机构数据清洗

| 属性         | 说明                                                                                                                                             |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| **功能**     | 回写 CDE 试验机构表和研究者表的 `institution_clean_name` 字段                                                                                    |
| **执行方式** | 多线程（id 区间分片 + 小事务批量处理）                                                                                                           |
| **操作表**   | 读 `trials_institution`（构建 aliases 索引）→ 写 `cde_trial_institution.institution_clean_name`、`cde_trial_investigator.institution_clean_name` |
| **核心逻辑** | 加载标准机构 aliases 去重索引，按 `institution_name` 匹配：命中则写入标准 `clean_name`，未命中则置空                                             |

**修改字段**：`cde_trial_institution.institution_clean_name`、`cde_trial_investigator.institution_clean_name`

**统计口径**：inserted = `institution_clean_name` 发生变更；skipped = 计算结果与当前值一致；error = DB 或处理异常

**步骤**：

| 步骤 | 名称                        | 说明                                                                    |
| ---- | --------------------------- | ----------------------------------------------------------------------- |
| 1    | 加载配置                    | 读取 clean_cde_trial 配置，指定 CDE 数据库路径                          |
| 2    | 构建 aliases 索引           | 从标准机构库加载 `trials_institution`，构建 alias → clean_name 去重索引 |
| 3    | 处理 cde_trial_institution  | 按 id 区间多线程匹配，更新 `institution_clean_name`                     |
| 4    | 处理 cde_trial_investigator | 按 id 区间多线程匹配，更新 `institution_clean_name`                     |
| 5    | 汇总结果                    | 输出总计：更新数、跳过数、错误数                                        |

---

### 15. cde_trial_institution_statistics - CDE 试验机构维度统计

| 属性         | 说明                                                                    |
| ------------ | ----------------------------------------------------------------------- |
| **功能**     | 从 CDE 试验机构明细表聚合统计，写入统计表                               |
| **执行方式** | 单线程                                                                  |
| **操作表**   | 读 `cde_trial_institution` → 清空并写 `cde_trial_institution_statistic` |
| **核心逻辑** | 读取机构明细 → 聚合统计（按机构维度） → 批量写入统计表                  |

**步骤**：

| 步骤 | 名称         | 说明                                                     |
| ---- | ------------ | -------------------------------------------------------- |
| 1    | 加载配置     | 读取统计配置，指定 CDE 数据库路径                        |
| 2    | 清空统计表   | 清空 `cde_trial_institution_statistic` 表                |
| 3    | 读取机构明细 | 从 `cde_trial_institution` 读取全量明细                  |
| 4    | 聚合统计     | 调用 `aggregate_institution_statistics()` 按机构维度聚合 |
| 5    | 写入统计表   | 批量写入统计结果                                         |

---

### 16. clean_ctr - CTR 试验机构数据清洗

| 属性         | 说明                                                                                                                                             |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| **功能**     | 回写 CTR 试验机构表和研究者表的 `institution_clean_name` 字段                                                                                    |
| **执行方式** | 多线程（id 区间分片 + 小事务批量处理）                                                                                                           |
| **操作表**   | 读 `trials_institution`（构建 aliases 索引）→ 写 `ctr_trial_institution.institution_clean_name`、`ctr_trial_investigator.institution_clean_name` |
| **核心逻辑** | 与 clean_cde_trial 逻辑一致，加载标准机构 aliases 索引，按 `institution_name` 匹配                                                               |

**修改字段**：`ctr_trial_institution.institution_clean_name`、`ctr_trial_investigator.institution_clean_name`

**统计口径**：同 clean_cde_trial

**步骤**：

| 步骤 | 名称                        | 说明                                                                    |
| ---- | --------------------------- | ----------------------------------------------------------------------- |
| 1    | 加载配置                    | 读取 clean_ctr 配置，指定 CTR 数据库路径                                |
| 2    | 构建 aliases 索引           | 从标准机构库加载 `trials_institution`，构建 alias → clean_name 去重索引 |
| 3    | 处理 ctr_trial_institution  | 按 id 区间多线程匹配，更新 `institution_clean_name`                     |
| 4    | 处理 ctr_trial_investigator | 按 id 区间多线程匹配，更新 `institution_clean_name`                     |
| 5    | 汇总结果                    | 输出总计：更新数、跳过数、错误数                                        |

---

## 五、执行场景

### 首次全量执行

```
standard → cde_trial → ctr → normalize_name → cn_eng_mixed_cleansing
→ cn_pure_cleansing → eng_pure_cleansing → none_lang_cleansing → classify
→ cn_match → cn_baidu_baike → cn_similarity → cn_similarity_apply
→ clean_cde_trial → cde_trial_institution_statistics → clean_ctr
```

### 增量更新

```
cde_trial → ctr → normalize_name → cn_eng_mixed_cleansing
→ cn_pure_cleansing → eng_pure_cleansing → none_lang_cleansing → classify
→ cn_match → cn_baidu_baike → cn_similarity → cn_similarity_apply
→ clean_cde_trial → cde_trial_institution_statistics → clean_ctr
```

---

## 六、运行方式

**完整流程**

```bash
cd apps/institution
python main.py
```

**单独运行某个 worker**

```bash
cd apps/institution
python -m workers.1_standard
python -m workers.10_cn_match
```

---

## 七、关键设计特点

1. **多源数据整合**：从 CDE、CTR 两个数据源提取机构名称，统一写入 `trials_institution_project`
2. **名称规范化**：`normalize_name` 将原始 `name` 清洗为 `clean_name`，为后续匹配提供统一输入
3. **语言分类处理**：`classify` 基于清洗后的名称重新判定语言类型，确保后续清洗流程正确
4. **多级匹配策略**：精确匹配（cn_match）→ 百度百科解析（cn_baidu_baike）→ 相似度匹配（cn_similarity → cn_similarity_apply）
5. **人工维护标记**：`is_manual` 字段区分自动匹配（0）和人工维护（1），精确匹配到人工维护的标准机构时自动置 1；相似度自动落库不标记人工维护
6. **别名管理**：支持机构别名（`aliases` JSON 数组），在 cn_match 和 cn_similarity_apply 阶段自动追加去重
7. **批量处理机制**：所有数据库操作均采用批量提交策略，支持重试和延迟
8. **源表回写**：clean_cde_trial 和 clean_ctr 将匹配结果回写到源数据库的 `institution_clean_name` 字段，方便下游查询
9. **统计输出**：cde_trial_institution_statistics 按机构维度聚合生成统计表，支撑前端展示
