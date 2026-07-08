# Company Workers 功能清单说明

## 概述

`apps/company/workers` 目录包含 10 个 worker 模块，负责从 **CDE（国家药品监督管理局药品审评中心）** 和 **CDE 临床试验** 数据源采集企业名称，经过规范化、语言分类清洗、分组合并后，通过 NMPA 匹配和 aliases 匹配完成企业标准化。各 worker 由 `main.py` 统一调度执行。

---

## Worker 执行顺序

```
1. 1_cde               →  CDE 数据源企业名称采集
2. 2_cde_trial         →  CDE 临床试验申办方名称采集
3. 3_normalize_name    →  企业名称规范化
4. 4_cn_eng_mixed_cleansing →  中英混合名称清洗
5. 5_cn_pure_cleansing →  纯中文名称清洗
6. 6_eng_pure_cleansing →  纯英文名称清洗
7. 7_none_lang_cleansing →  无语言分类名称清洗
8. 8_group_merge       →  分组合并写入标准企业表
9. 9_cn_match_nmpa     →  NMPA 企业匹配
10. 10_cn_match        →  aliases 中文匹配
```

---

## Worker 功能详解

### 1. 1_cde - CDE 数据源企业名称采集

| 属性 | 说明 |
|------|------|
| **功能** | 从 spider-cde.db 各 CDE 业务表按企业维度写入 trials_company_name 表 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 写入 `trials_company_name` 表 |
| **核心逻辑** | 逐表读取 CDE 源数据，拆分企业名称（`split_company_names`），按 (name, third_party_id, source) 判重批量 upsert；`is_manual=1` 的记录不覆盖 |

**CDE 源表映射**：

| 源表 | 事件类型 | 企业字段 |
|------|----------|----------|
| cde_accept | 受理 | 申请企业 |
| cde_accept_review | 审评进度 | 申请企业 |
| cde_review_new | 新报公示 | 申请企业 |
| cde_review_supplement | 补充资料任务公示 | 申请企业 |
| cde_review_direct | 直接行政审批公示 | 申请企业 |
| cde_communication | 沟通交流 | 申请单位 |
| cde_priority | 优先审评 | 注册申请人 |
| cde_breakthrough | 突破性治疗 | 注册申请人 |
| cde_default | 默示许可 | 申请人 |
| cde_consultation | 附条件批准 | 上市许可持有人 |
| cde_market_drug | 上市药品 | 企业 |
| cde_chemical_drug | 上市化学药品 | 企业 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [cde] 和 [company] 配置节点，获取 CDE 数据库路径、线程数等 |
| 2 | 同步 cde_accept | 多线程分片读取受理表，拆分企业名并 upsert |
| 3 | 同步 cde_accept_review | 多线程分片读取审评进度表 |
| 4 | 同步 cde_review_new | 多线程分片读取新报公示表 |
| 5 | 同步 cde_review_supplement | 多线程分片读取补充资料任务公示表 |
| 6 | 同步 cde_review_direct | 多线程分片读取直接行政审批公示表 |
| 7 | 同步 cde_communication | 多线程分片读取沟通交流表 |
| 8 | 同步 cde_priority | 多线程分片读取优先审评表 |
| 9 | 同步 cde_breakthrough | 多线程分片读取突破性治疗表 |
| 10 | 同步 cde_default | 预计算默示许可事件日期（acceptance_date + 60 天），多线程分片读取 |
| 11 | 同步 cde_consultation | 多线程分片读取附条件批准表 |
| 12 | 同步 cde_market_drug | 多线程分片读取上市药品表 |
| 13 | 同步 cde_chemical_drug | 多线程分片读取上市化学药品表（持有人 + 生产企业，同名合并） |
| 14 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 2. 2_cde_trial - CDE 临床试验申办方名称采集

| 属性 | 说明 |
|------|------|
| **功能** | 从 spider-cde-trial.db 的 cde_trial_sponsor 表按公司维度写入 trials_company_name 表 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 写入 `trials_company_name` 表 |
| **核心逻辑** | 读取 cde_trial_sponsor LEFT JOIN cde_trial，逐行组装字段并 upsert；按 (third_party_id, source) 判重，`is_manual=0` 时更新名称与分类/事件字段 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [cde_trial] 和 [company] 配置节点，获取 CDE 临床试验数据库路径 |
| 2 | 获取 cde_trial_sponsor 记录总数 | 查询源表行数 |
| 3 | 按序号区间划分任务 | 根据 thread_count 切分 id 区间 |
| 4 | 多线程读取并批量写入 | 各线程 keyset 分页读 sponsor JOIN trial，组装 upsert 记录并批量写入 |
| 5 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 3. 3_normalize_name - 企业名称规范化

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_company_name 中所有非手动记录进行基础规范化处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_company_name` 表的 clean_name 和 category 字段 |
| **核心逻辑** | 使用 `normalize_name` 生成 clean_name，再对 clean_name 调用 `classify_name` 刷新 category；无变更则跳过 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [normalize_name] 配置节点 |
| 2 | 获取待处理记录总数 | 查询 is_manual=0 的记录数和 id 范围 |
| 3 | 划分 id 任务范围 | 根据 thread_count 切分 id 区间 |
| 4 | 多线程按 id 范围处理 | 各线程小批量读取、规范化并提交（每批 1000 条） |
| 5 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 4. 4_cn_eng_mixed_cleansing - 中英混合名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_company_name 中 category=cn_eng_mixed 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_company_name` 表的 clean_name 和 category 字段 |
| **核心逻辑** | 调用 `clean_cn_eng_mixed_name` 清洗，清洗后重新分类；无变更则跳过 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [cn_eng_mixed_cleansing] 配置节点 |
| 2 | 获取 category=cn_eng_mixed 记录总数 | 查询 is_manual=0 且 category=cn_eng_mixed 的记录数和 id 范围 |
| 3 | 划分 id 任务范围 | 根据 thread_count 切分 id 区间 |
| 4 | 多线程按任务范围处理 | 各线程小批量读取、清洗并提交（每批 1000 条） |
| 5 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 5. 5_cn_pure_cleansing - 纯中文名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_company_name 中 category=cn_pure 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_company_name` 表的 clean_name 和 category 字段 |
| **核心逻辑** | 调用 `clean_cn_pure_name` 清洗，清洗后重新分类；无变更则跳过 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [cn_pure_cleansing] 配置节点 |
| 2 | 获取 category=cn_pure 记录总数 | 查询 is_manual=0 且 category=cn_pure 的记录数和 id 范围 |
| 3 | 划分 id 任务范围 | 根据 thread_count 切分 id 区间 |
| 4 | 多线程按任务范围处理 | 各线程小批量读取、清洗并提交（每批 1000 条） |
| 5 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 6. 6_eng_pure_cleansing - 纯英文名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_company_name 中 category=eng_pure 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_company_name` 表的 clean_name 字段（category 不变） |
| **核心逻辑** | 调用 `clean_eng_pure_name` 清洗，仅更新 clean_name；无变更则跳过 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [eng_pure_cleansing] 配置节点 |
| 2 | 获取 category=eng_pure 记录总数 | 查询 is_manual=0 且 category=eng_pure 的记录数和 id 范围 |
| 3 | 划分 id 任务范围 | 根据 thread_count 切分 id 区间 |
| 4 | 多线程按任务范围处理 | 各线程小批量读取、清洗并提交（每批 1000 条） |
| 5 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 7. 7_none_lang_cleansing - 无语言分类名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_company_name 中 category=none_lang 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_company_name` 表的 clean_name 字段（category 不变） |
| **核心逻辑** | 调用 `clean_none_lang_name` 清洗，仅更新 clean_name；无变更则跳过 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [none_lang_cleansing] 配置节点 |
| 2 | 获取 category=none_lang 记录总数 | 查询 is_manual=0 且 category=none_lang 的记录数和 id 范围 |
| 3 | 划分 id 任务范围 | 根据 thread_count 切分 id 区间 |
| 4 | 多线程按任务范围处理 | 各线程小批量读取、清洗并提交（每批 1000 条） |
| 5 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 8. 8_group_merge - 分组合并

| 属性 | 说明 |
|------|------|
| **功能** | 按 clean_name 对 trials_company_name 中的已清洗记录分组，聚合写入 trials_company 标准企业表 |
| **执行方式** | 单线程 |
| **输出** | 写入 `trials_company` 表 |
| **核心逻辑** | 按 clean_name 分组，同组原始 name 去重排序后写入 aliases JSON 数组；按 (name, clean_name) 判重 upsert |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [group_merge] 配置节点 |
| 2 | 获取所有已清洗候选记录 | 从 trials_company_name 读取所有候选记录 |
| 3 | 按 clean_name 分组聚合 | 同组内原始 name 去重排序，生成 aliases JSON |
| 4 | 写入 trials_company | 批量 upsert 标准企业表（每批 1000 条） |
| 5 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 9. 9_cn_match_nmpa - NMPA 企业匹配

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_company 中 category 为 cn_pure 或 cn_eng_mixed 且 match_status=0 的记录，通过 NMPA 药品数据查询页面搜索匹配企业名称 |
| **执行方式** | 多线程（默认 5 线程，每线程独立 Playwright 浏览器） |
| **输出** | 更新 `trials_company` 表的 name、地址、许可证等字段；保存详情 HTML 到本地 |
| **核心逻辑** | 先按 clean_name 查本地详情 HTML（存在则直接解析回写），不存在时通过 Playwright 访问 NMPA 搜索页面匹配；匹配完成后 match_status 置 1 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [cn_match_nmpa]、[browser]、[database] 配置节点 |
| 2 | 加载地址解析 JSON | 加载 address.json 供 NMPA 详情地址推算 city/district |
| 3 | 获取候选记录总数 | 查询 category=cn_pure/cn_eng_mixed 且 match_status=0 的记录数和 id 范围 |
| 4 | 划分 id 任务范围 | 根据 thread_count 切分 id 区间 |
| 5 | 多线程 NMPA 匹配 | 各线程独立浏览器，按区间取数后执行 NMPA 搜索匹配 |
| 6 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

### 10. 10_cn_match - aliases 中文匹配

| 属性 | 说明 |
|------|------|
| **功能** | 对 trials_company_name 中 is_manual=0 的记录，通过 trials_company 的 aliases 索引进行完全相等匹配，命中则回写标准企业字段 |
| **执行方式** | 多线程（默认 8 线程） |
| **输出** | 更新 `trials_company_name` 表的 clean_name、category、地址等字段 |
| **核心逻辑** | 预加载 trials_company 并展开 aliases 索引，若记录的原始 name 与某标准企业的 aliases 完全相等，则回写标准企业字段；仅当命中的 trials_company.is_manual=1 时，才将 trials_company_name.is_manual 置 1 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 [cn_match] 配置节点 |
| 2 | 预加载 aliases 索引 | 从 trials_company 读取所有记录，展开 aliases 构建去重索引 |
| 3 | 获取候选记录总数 | 查询 is_manual=0 的记录数和 id 范围 |
| 4 | 划分 id 任务范围 | 根据 thread_count 切分 id 区间 |
| 5 | 多线程按 id 区间处理 | 各线程 keyset 分页拉取记录，逐条匹配 aliases 索引并回写 |
| 6 | 汇总结果 | 输出总 inserted / skipped / error 统计 |

---

## 数据库表结构

```
trials_company_name (企业名称汇总表)
    │
    │  字段: id, name, clean_name, category, country, province,
    │        city, district, address, event_date, event_summary,
    │        source, third_party_id, is_manual
    │  唯一约束: (name, third_party_id, source)
    │
    └──→ trials_company (标准企业表)
              字段: id, name, clean_name, category, aliases,
                    country, province, city, district, address,
                    license_number, unified_social_credit_code,
                    classification_code, legal_representative,
                    enterprise_principal, quality_principal,
                    production_principal, quality_authorized_person,
                    production_scope, issuing_authority, valid_until,
                    issue_date, remarks, license_status,
                    match_status, is_manual
              唯一约束: (name, clean_name)
```

**数据流转关系**：

```
CDE 源表 ──→ trials_company_name ←── CDE Trial 源表
                    │
                    │  规范化 + 分类清洗
                    ▼
            trials_company_name (clean_name)
                    │
                    │  按 clean_name 分组合并
                    ▼
              trials_company (标准企业)
                    │
              ┌─────┴─────┐
              │            │
         NMPA 匹配    aliases 匹配
              │            │
              ▼            ▼
        回写 trials_company   回写 trials_company_name
```

---

## 执行场景

### 首次全量处理
```
1_cde → 2_cde_trial → 3_normalize_name → 4_cn_eng_mixed_cleansing
→ 5_cn_pure_cleansing → 6_eng_pure_cleansing → 7_none_lang_cleansing
→ 8_group_merge → 9_cn_match_nmpa → 10_cn_match
```

### 仅增量采集
```
1_cde → 2_cde_trial → 3_normalize_name → 8_group_merge → 10_cn_match
```

### 仅 NMPA 匹配
```
9_cn_match_nmpa
```

---

## 运行方式

**完整流程**
```bash
cd apps/company
python main.py
```

**单独运行某个 worker**
```bash
cd apps/company
python -m workers.1_cde
python -m workers.9_cn_match_nmpa
```

---

## 关键设计特点

1. **企业名称拆分**：1_cde 使用 `split_company_names` 将含多个企业的原始字段拆分为独立记录
2. **语言分类体系**：`classify_name` 将名称分为 cn_pure / eng_pure / cn_eng_mixed / none_lang 四类，每类有独立清洗逻辑
3. **手动记录保护**：`is_manual=1` 的记录在采集和清洗阶段均不被覆盖，保护人工修正
4. **批量 upsert 机制**：所有数据库写入均采用批量提交策略，减少 IO 开销
5. **keyset 分页**：多线程处理使用 id 窗口分页（避免大 OFFSET），保证分片读取性能
6. **NMPA 浏览器隔离**：每线程独立 Playwright 浏览器实例，单条失败可重启浏览器续跑
7. **aliases 索引匹配**：10_cn_match 预加载标准企业 aliases 构建内存索引，实现高效完全相等匹配
