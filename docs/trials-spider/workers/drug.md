# Drug Workers 功能清单说明

## 概述

`apps/drug/workers` 目录包含 10 个 worker 模块，负责从 **CDE（国家药品监督管理局药品审评中心）** 和 **CDE 临床试验** 数据源采集药品名称，并经过规范化、分类清洗、去噪声、分组合并和中文匹配等步骤，最终生成标准药品表。各 worker 由 `main.py` 统一调度执行。

---

## Worker 执行顺序

```
1. cde                →  CDE 药品名称采集
2. cde_trial          →  CDE 临床试验药品名称采集
3. normalize_name     →  药品名称规范化
4. cn_eng_mixed_cleansing →  中英混合名称清洗
5. cn_pure_cleansing  →  纯中文名称清洗
6. eng_pure_cleansing →  纯英文名称清洗
7. none_lang_cleansing →  无语言分类名称清洗
8. name_noise         →  名称噪声处理
9. group_merge        →  分组合并
10. cn_match          →  中文药品匹配
```

---

## Worker 功能详解

### 1. cde - CDE 药品名称采集

| 属性 | 说明 |
|------|------|
| **功能** | 从 spider-cde.db 各 CDE 业务表按药品维度写入 trials_drug_name |
| **执行方式** | 多线程（默认 20 线程） |
| **输出** | 数据写入 `trials_drug_name` 表 |
| **核心逻辑** | 逐表读取 CDE 源表，组装药品字段后 upsert 到目标库 |

**CDE 源表（11 张）**：

| 源表 | 事件标签 | 名称字段 | 唯一键字段 |
|------|----------|----------|------------|
| cde_accept | 受理 | drug_name | acceptid_code |
| cde_accept_review | 审评进度 | drug_name | acceptid_code |
| cde_review_new | 新报公示 | drug_name | accept_id |
| cde_review_supplement | 补充资料任务公示 | drug_name | accept_id |
| cde_review_direct | 直接行政审批公示 | drug_name | accept_id |
| cde_priority | 优先审评 | drug_name | prid_code |
| cde_breakthrough | 突破性治疗 | drug_name | bcnid_code |
| cde_default | 默示许可 | drug_name | accept_id / nid_code |
| cde_consultation | 附条件批准 | variety_name | id |
| cde_market_drug | 上市药品 | drgnamecn | acceptid_code |
| cde_chemical_drug | 上市化学药品 | drug_name / product_name | id_code |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 cde 配置，获取 CDE 数据库路径、线程数等 |
| 2 | 同步 cde_accept | 读取受理品种表，组装 upsert 记录写入 trials_drug_name |
| 3 | 同步 cde_accept_review | 读取审评进度表，组装 upsert 记录 |
| 4 | 同步 cde_review_new | 读取新报公示表，组装 upsert 记录 |
| 5 | 同步 cde_review_supplement | 读取补充资料任务公示表，组装 upsert 记录 |
| 6 | 同步 cde_review_direct | 读取直接行政审批公示表，组装 upsert 记录 |
| 7 | 同步 cde_priority | 读取优先审评表，组装 upsert 记录 |
| 8 | 同步 cde_breakthrough | 读取突破性治疗表，组装 upsert 记录 |
| 9 | 同步 cde_default（预计算默示许可事件日期） | 预计算 accept_id + 60 天作为事件日期，组装 upsert 记录 |
| 10 | 同步 cde_consultation | 读取附条件批准表，品种名称写入 name |
| 11 | 同步 cde_market_drug | 读取上市药品目录表，drgnamecn 写入 name |
| 12 | 同步 cde_chemical_drug | 读取上市化学药品表，通用名写一条；商品名与通用名不同时另写一条 |
| 13 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 2. cde_trial - CDE 临床试验药品名称采集

| 属性 | 说明 |
|------|------|
| **功能** | 从 spider-cde-trial.db 的 cde_trial_drug 表按药品维度写入 trials_drug_name |
| **执行方式** | 多线程（默认 20 线程） |
| **输出** | 数据写入 `trials_drug_name` 表 |
| **核心逻辑** | 关联 cde_trial 主表，将 drug_name / generic_name_cn / generic_name_en / product_name 四个名称字段去重后分别写入 |

**名称字段映射**：

| 字段 | 名称角色 |
|------|----------|
| drug_name | 药物名称 |
| generic_name_cn | 中文通用名 |
| generic_name_en | 英文通用名 |
| product_name | 商品名称 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 cde_trial 配置，获取 CDE 临床试验数据库路径、线程数等 |
| 2 | 获取 cde_trial_drug 记录总数 | 关联 cde_trial 主表查询总行数 |
| 3 | 按序号区间划分任务 | 根据线程数切分序号区间 |
| 4 | 多线程读取 cde_trial_drug 并写入 trials_drug_name | 各线程按区间读取，四个名称字段去重后分别组装 upsert 记录 |
| 5 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 3. normalize_name - 药品名称规范化

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_drug_name 中非手动记录进行规范化，写 clean_name 并刷新 category |
| **执行方式** | 多线程（默认 20 线程） |
| **输出** | 更新 `trials_drug_name` 表的 clean_name 和 category 字段 |
| **核心逻辑** | 调用 `normalize_name` 生成 clean_name，再调用 `classify_name` 刷新 category |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 normalize_name 配置 |
| 2 | 获取待处理记录总数 | 查询 trials_drug_name 中 is_manual=0 的记录数 |
| 3 | 划分任务范围 | 根据线程数切分序号区间 |
| 4 | 多线程按任务范围处理 | 各线程按区间读取记录，对 clean_name（或 name）执行 normalize_name，回写 clean_name 和 category |
| 5 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 4. cn_eng_mixed_cleansing - 中英混合名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_drug_name 中 category=cn_eng_mixed 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_drug_name` 表的 clean_name 和 category 字段 |
| **核心逻辑** | 调用 `clean_cn_eng_mixed_name` 清洗，清洗后重新 classify_name 刷新 category |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 cn_eng_mixed_cleansing 配置 |
| 2 | 获取 category=cn_eng_mixed 的记录总数 | 查询 is_manual=0 且 category=cn_eng_mixed 的记录数 |
| 3 | 划分任务范围 | 根据线程数切分序号区间 |
| 4 | 多线程按任务范围处理 | 各线程加载 ORM 实体，调用 `clean_cn_eng_mixed_name` 清洗，有变更则更新 clean_name 和 category |
| 5 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 5. cn_pure_cleansing - 纯中文名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_drug_name 中 category=cn_pure 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_drug_name` 表的 clean_name 和 category 字段 |
| **核心逻辑** | 调用 `clean_cn_pure_name` 清洗，清洗后重新 classify_name 刷新 category |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 cn_pure_cleansing 配置 |
| 2 | 获取 category=cn_pure 的记录总数 | 查询 is_manual=0 且 category=cn_pure 的记录数 |
| 3 | 划分任务范围 | 根据线程数切分序号区间 |
| 4 | 多线程按任务范围处理 | 各线程加载 ORM 实体，调用 `clean_cn_pure_name` 清洗，有变更则更新 clean_name 和 category |
| 5 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 6. eng_pure_cleansing - 纯英文名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_drug_name 中 category=eng_pure 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_drug_name` 表的 clean_name 字段（category 不变） |
| **核心逻辑** | 调用 `clean_eng_pure_name` 清洗，仅更新 clean_name |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 eng_pure_cleansing 配置 |
| 2 | 获取 category=eng_pure 的记录总数 | 查询 is_manual=0 且 category=eng_pure 的记录数 |
| 3 | 划分任务范围 | 根据线程数切分序号区间 |
| 4 | 多线程按任务范围处理 | 各线程加载 ORM 实体，调用 `clean_eng_pure_name` 清洗，有变更则更新 clean_name |
| 5 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 7. none_lang_cleansing - 无语言分类名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_drug_name 中 category=none_lang 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_drug_name` 表的 clean_name 字段（category 不变） |
| **核心逻辑** | 调用 `clean_none_lang_name` 清洗，仅更新 clean_name |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 none_lang_cleansing 配置 |
| 2 | 获取 category=none_lang 的记录总数 | 查询 is_manual=0 且 category=none_lang 的记录数 |
| 3 | 划分任务范围 | 根据线程数切分序号区间 |
| 4 | 多线程按任务范围处理 | 各线程加载 ORM 实体，调用 `clean_none_lang_name` 清洗，有变更则更新 clean_name |
| 5 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 8. name_noise - 名称噪声处理

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_drug_name 中 is_manual=0 的记录，按配置的 noise_keywords 从 clean_name 移除共有噪声词 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_drug_name` 表的 clean_name 和 category 字段 |
| **核心逻辑** | 调用 `remove_drug_name_noise` 按噪声词列表去噪，去噪后重新 classify_name 刷新 category |
| **配置要求** | `noise_keywords` 必须在 config.ini 中配置（支持换行、逗号、竖线、分号分隔），为空则终止执行 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 name_noise 配置，校验 noise_keywords 非空 |
| 2 | 获取 is_manual=0 的记录总数 | 查询非手动录入记录数 |
| 3 | 划分任务范围 | 根据线程数切分序号区间 |
| 4 | 多线程按任务范围处理 | 各线程加载 ORM 实体，调用 `remove_drug_name_noise` 去噪，有变更则更新 clean_name 和 category |
| 5 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 9. group_merge - 分组合并

| 属性 | 说明 |
|------|------|
| **功能** | 按 clean_name 对 trials_drug_name 中的已清洗记录分组，聚合后写入 trials_drug 标准药品表 |
| **执行方式** | 单线程同步 |
| **输出** | 数据写入 `trials_drug` 表 |
| **核心逻辑** | 按 clean_name 分组，同组内原始 name 去重后合并为 aliases JSON 数组，upsert 到标准药品表 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 group_merge 配置 |
| 2 | 从 trials_drug_name 获取所有已清洗候选记录 | 查询所有候选记录 |
| 3 | 按 clean_name 分组聚合 | 以 clean_name 为键，同组内原始 name 去重合并为 aliases JSON |
| 4 | 写入 trials_drug | 逐组 upsert 到标准药品表（含 name、clean_name、aliases） |
| 5 | 汇总结果 | 输出 total / inserted / skipped / error |

---

### 10. cn_match - 中文药品匹配

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_drug_name 中 is_manual=0 的记录调用第三方 API 匹配正式药品通用名 |
| **执行方式** | 多线程（默认 20 线程） |
| **输出** | 更新 `trials_drug_name` 表的匹配结果字段 |
| **核心逻辑** | 先查标准药品索引精确匹配，未命中则调用第三方 LLM API 匹配，回写匹配结果 |
| **配置要求** | 需配置 api_key、api_url、api_model（默认 qwen3.5-plus） |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 cn_match 配置，校验 api_key 和 api_url |
| 2 | 预加载标准药品列表 | 从 trials_drug 加载所有标准药品（含 aliases 展开），构建匹配索引 |
| 3 | 创建第三方 API 客户端 | 初始化 LLM API 客户端 |
| 4 | 获取 cn_match 候选记录总数 | 查询 is_manual=0 的记录数 |
| 5 | 划分任务范围 | 根据线程数切分序号区间 |
| 6 | 多线程按任务范围处理 | 各线程按区间读取记录：先查标准索引精确匹配，未命中则调 API 匹配，回写结果 |
| 7 | 汇总结果 | 输出 total / inserted / skipped / error |

---

## 数据库表结构

```
trials_drug_name (药品名称汇总表)
    │
    └── trials_drug (标准药品表)
```

### trials_drug_name — 药品名称汇总表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 自增主键 |
| name | String | 药品名称 |
| clean_name | String | 清洗后名称 |
| drug_type | String | 药品类型（中药/化药/生物制品） |
| dosage_form | String | 剂型 |
| specification | String | 规格 |
| registration_class | String | 注册分类 |
| company_name | String | 企业名称（申请单位/注册申请人/上市许可持有人等） |
| category | String | 语言分类（cn_pure/eng_pure/cn_eng_mixed/none_lang） |
| event_date | String | 事件日期 |
| event_summary | Text | 事件摘要 |
| source | String | 来源（cde/cde_trial） |
| third_party_id | String | 第三方 ID |
| is_manual | Integer | 是否手动录入（0/1） |

**索引**：
- `idx_trials_drug_name_name` — name
- `uq_trials_drug_name_name_third_party_id_source` — name + third_party_id + source（唯一）

### trials_drug — 标准药品表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 自增主键 |
| name | String | 药品名称 |
| clean_name | String | 清洗后名称 |
| aliases | Text | 别名列表（JSON 数组） |
| drug_type | String | 药品类型（中药/化药/生物制品） |
| dosage_form | String | 剂型 |
| specification | String | 规格 |
| is_manual | Integer | 是否手动录入（0/1） |

**索引**：
- `idx_trials_drug_clean_name` — clean_name
- `uq_trials_drug_name_clean_name` — name + clean_name（唯一）

---

## 执行场景

### 首次全量处理
```
cde → cde_trial → normalize_name → cn_eng_mixed_cleansing
→ cn_pure_cleansing → eng_pure_cleansing → none_lang_cleansing
→ name_noise → group_merge → cn_match
```

### 仅清洗流程（数据源已采集）
```
normalize_name → cn_eng_mixed_cleansing → cn_pure_cleansing
→ eng_pure_cleansing → none_lang_cleansing → name_noise
→ group_merge → cn_match
```

### 仅匹配流程（清洗已完成）
```
group_merge → cn_match
```

---

## 运行方式

**完整流程**
```bash
cd apps/drug
python main.py
```

**单独运行某个 worker**
```bash
cd apps/drug
python -m workers.1_cde
python -m workers.3_normalize_name
python -m workers.10_cn_match
```

---

## 关键设计特点

1. **多源采集**：CDE 审评（11 张源表）和 CDE 临床试验（4 个名称字段）两个数据源分别采集，覆盖受理、审评、公示、上市等全流程
2. **分类清洗管线**：按语言分类（cn_pure / eng_pure / cn_eng_mixed / none_lang）分别调用对应清洗函数，确保各类型名称得到针对性处理
3. **噪声词可配置**：name_noise 的噪声词列表通过 config.ini 配置，支持换行、逗号、竖线、分号等多种分隔符
4. **标准药品聚合**：group_merge 按 clean_name 分组，将同组原始 name 去重合并为 aliases JSON，形成标准药品表
5. **双重匹配策略**：cn_match 先查标准药品索引精确匹配（零延迟），未命中再调第三方 LLM API 匹配
6. **批量处理机制**：所有数据库操作均采用批量提交策略，多线程并发处理，减少 IO 开销
7. **手动记录保护**：is_manual=1 的记录在清洗和匹配流程中均被跳过，保护人工维护数据
