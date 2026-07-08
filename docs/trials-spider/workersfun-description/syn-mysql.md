# SynMySQL Workers 功能清单说明

## 概述

`apps/syn_mysql/workers` 目录包含 10 个 Worker 模块，负责将 trials-spider 各业务线的 **SQLite 数据同步到 Web MySQL**。所有 Worker 采用统一的同步策略：按 `sync_guid` 去重（已存在则跳过），分批读取源表、比对目标表已有记录后批量写入。各 Worker 由 `main.py` 统一调度执行。

---

## Worker 执行顺序

```
1.  syn_region       →  同步行政区划数据
2.  syn_cfdi         →  同步 CFDI 数据
3.  syn_cde          →  同步 CDE 药品审评数据
4.  syn_cde_trial    →  同步 CDE 临床试验数据
5.  syn_chictr       →  同步 ChiCTR 数据
6.  syn_institution  →  同步机构标准数据
7.  syn_investigator →  同步研究者标准数据
8.  syn_ethic        →  同步伦理委员会标准数据
9.  syn_company      →  同步企业标准数据
10. syn_drug         →  同步药品标准数据
```

---

## Worker 功能详解

### 1. syn_region - 同步行政区划数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 region SQLite 同步行政区划数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | region SQLite（`region_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 逐表检查源/目标存在性，调用 `sync_one_table` 分批同步 |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| region_country_code | region_country_code |
| region_dmfw_mca | region_dmfw_mca |
| region_standard_flat | region_standard_flat |
| region_xzqh_mca | region_xzqh_mca |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_region 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3~6 | 逐表同步 | 对每张表：统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 7 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 2. syn_cfdi - 同步 CFDI 数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 CFDI SQLite 同步机构备案数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | CFDI SQLite（`cfdi_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 逐表检查源/目标存在性，调用 `sync_one_table` 分批同步 |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| cfdi_institution | cfdi_institution |
| cfdi_investigator | cfdi_investigator |
| cfdi_inspection | cfdi_inspection |
| cfdi_institution_change | cfdi_institution_change |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_cfdi 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3~6 | 逐表同步 | 对每张表：统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 7 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 3. syn_cde - 同步 CDE 药品审评数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 CDE SQLite 同步药品审评数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | CDE SQLite（`cde_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 逐表检查源/目标存在性，调用 `sync_one_table` 分批同步 |
| **默认状态** | 默认禁用（`enabled=False`） |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| cde_accept | cde_accept |
| cde_accept_review | cde_accept_review |
| cde_review_new | cde_review_new |
| cde_review_supplement | cde_review_supplement |
| cde_review_direct | cde_review_direct |
| cde_communication | cde_communication |
| cde_priority | cde_priority |
| cde_breakthrough | cde_breakthrough |
| cde_problem | cde_problem |
| cde_default | cde_default |
| cde_market_drug | cde_market_drug |
| cde_consultation | cde_consultation |
| cde_material_api | cde_material_api |
| cde_material_certificate | cde_material_certificate |
| cde_material_package | cde_material_package |
| cde_chemical_drug | cde_chemical_drug |
| cde_timeline_accept | cde_timeline_accept |
| cde_timeline_company | cde_timeline_company |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_cde 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3~20 | 逐表同步 | 对每张表：统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 21 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 4. syn_cde_trial - 同步 CDE 临床试验数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 CDE Trial SQLite 同步临床试验数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | CDE Trial SQLite（`cde_trial_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 使用 `run_sqlite_mysql_table_sync` 公共函数完成检查与同步 |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| cde_trial | cde_trial |
| cde_trial_change_log | cde_trial_change_log |
| cde_trial_institution | cde_trial_institution |
| cde_trial_investigator | cde_trial_investigator |
| cde_trial_sponsor | cde_trial_sponsor |
| cde_trial_drug | cde_trial_drug |
| cde_trial_ethic | cde_trial_ethic |
| cde_trial_statistic | cde_trial_statistic |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_cde_trial 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3~10 | 逐表同步 | 对每张表：统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 11 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 5. syn_chictr - 同步 ChiCTR 数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 ChiCTR SQLite 同步中国临床试验注册数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | CTR SQLite（`ctr_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 使用 `run_sqlite_mysql_table_sync` 公共函数完成检查与同步 |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| ctr_trial | ctr_trial |
| ctr_trial_ethic | ctr_trial_ethic |
| ctr_trial_disease | ctr_trial_disease |
| ctr_trial_detail | ctr_trial_detail |
| ctr_trial_institution | ctr_trial_institution |
| ctr_trial_investigator | ctr_trial_investigator |
| ctr_trial_change_detail | ctr_trial_change_detail |
| ctr_trial_change | ctr_trial_change |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_chictr 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3~10 | 逐表同步 | 对每张表：统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 11 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 6. syn_institution - 同步机构标准数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 trials-spider SQLite 同步机构标准数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | trials SQLite（`trials_institution_database_path`） |
| **去重策略** | 按 `sync_guid` 去重 + `trials_institution` 表额外按 `name` 列去重 |
| **核心逻辑** | 使用 `run_sqlite_mysql_table_sync`，传入 `skip_if_columns_by_table` 和 `clear_target_tables` |
| **特殊处理** | 同步前清空 `trials_institution_similarity` 目标表 |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） | 特殊处理 |
|----------------|----------------|----------|
| trials_institution | trials_institution | 额外按 `name` 列去重 |
| trials_institution_name | trials_institution_name | — |
| trials_institution_similarity | trials_institution_similarity | 同步前清空目标表 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_institution 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3 | 同步 trials_institution | 同步前不清空；按 `sync_guid` + `name` 双重去重 |
| 4 | 同步 trials_institution_name | 按 `sync_guid` 去重 |
| 5 | 同步 trials_institution_similarity | 同步前清空目标表（TRUNCATE），再按 `sync_guid` 去重写入 |
| 6 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 7. syn_investigator - 同步研究者标准数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 trials-spider SQLite 同步研究者标准数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | trials SQLite（`trials_investigator_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 使用 `run_sqlite_mysql_table_sync` 公共函数完成检查与同步 |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| trials_investigator | trials_investigator |
| trials_investigator_project | trials_investigator_project |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_investigator 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3 | 同步 trials_investigator | 统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 4 | 同步 trials_investigator_project | 统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 5 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 8. syn_ethic - 同步伦理委员会标准数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 trials-spider SQLite 同步伦理委员会标准数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | trials SQLite（`trials_ethic_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 使用 `run_sqlite_mysql_table_sync` 公共函数完成检查与同步 |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| trials_ethic_committee | trials_ethic_committee |
| trials_ethic_committee_approval | trials_ethic_committee_approval |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_ethic 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3 | 同步 trials_ethic_committee | 统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 4 | 同步 trials_ethic_committee_approval | 统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 5 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 9. syn_company - 同步企业标准数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 trials-spider SQLite 同步企业标准数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | trials SQLite（`trials_company_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 使用 `run_sqlite_mysql_table_sync` 公共函数完成检查与同步 |
| **默认状态** | 默认禁用（`enabled=False`） |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| trials_company | trials_company |
| trials_company_name | trials_company_name |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_company 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3 | 同步 trials_company | 统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 4 | 同步 trials_company_name | 统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 5 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

### 10. syn_drug - 同步药品标准数据

| 属性 | 说明 |
|------|------|
| **功能** | 从 trials-spider SQLite 同步药品标准数据到 Web MySQL |
| **执行方式** | 单线程同步 |
| **源数据库** | trials SQLite（`trials_drug_database_path`） |
| **去重策略** | 按 `sync_guid` 去重，已存在则跳过 |
| **核心逻辑** | 使用 `run_sqlite_mysql_table_sync` 公共函数完成检查与同步 |
| **默认状态** | 默认禁用（`enabled=False`） |

**同步表映射**：

| 源表（SQLite） | 目标表（MySQL） |
|----------------|----------------|
| trials_drug | trials_drug |
| trials_drug_name | trials_drug_name |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 syn_drug 配置，检查 enabled 状态和源数据库文件是否存在 |
| 2 | 检查目标表是否存在 | 逐表检查 SQLite 源表与 MySQL 目标表的存在性，输出对比日志 |
| 3 | 同步 trials_drug | 统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 4 | 同步 trials_drug_name | 统计源行总数 → 调用 `sync_one_table` 分批读取、去重、写入 |
| 5 | 汇总结果 | 输出总待处理、插入、跳过、失败数 |

---

## 数据库表结构

```
region SQLite
    ├── region_country_code
    ├── region_dmfw_mca
    ├── region_standard_flat
    └── region_xzqh_mca

CFDI SQLite
    ├── cfdi_institution
    ├── cfdi_investigator
    ├── cfdi_inspection
    └── cfdi_institution_change

CDE SQLite
    ├── cde_accept / cde_accept_review
    ├── cde_review_new / cde_review_supplement / cde_review_direct
    ├── cde_communication / cde_priority / cde_breakthrough
    ├── cde_problem / cde_default / cde_market_drug
    ├── cde_consultation
    ├── cde_material_api / cde_material_certificate / cde_material_package
    ├── cde_chemical_drug
    └── cde_timeline_accept / cde_timeline_company

CDE Trial SQLite
    ├── cde_trial
    ├── cde_trial_change_log
    ├── cde_trial_institution / cde_trial_investigator
    ├── cde_trial_sponsor / cde_trial_drug
    ├── cde_trial_ethic
    └── cde_trial_statistic

ChiCTR SQLite
    ├── ctr_trial / ctr_trial_detail
    ├── ctr_trial_ethic / ctr_trial_disease
    ├── ctr_trial_institution / ctr_trial_investigator
    └── ctr_trial_change / ctr_trial_change_detail

trials SQLite（机构/研究者/伦理/企业/药品共用）
    ├── trials_institution / trials_institution_name / trials_institution_similarity
    ├── trials_investigator / trials_investigator_project
    ├── trials_ethic_committee / trials_ethic_committee_approval
    ├── trials_company / trials_company_name
    └── trials_drug / trials_drug_name
```

所有目标表均位于 Web MySQL（`trials-web-api` 数据库），源表与目标表同名。

---

## 执行场景

### 全量同步
```
syn_region → syn_cfdi → syn_cde → syn_cde_trial → syn_chictr
→ syn_institution → syn_investigator → syn_ethic → syn_company → syn_drug
```

### 按需同步（仅启用部分 Worker）
在 `config.ini` 中通过 `enabled` 控制各 Worker 是否执行。例如仅同步 CFDI 和 ChiCTR：
```ini
[syn_cfdi]
enabled = true

[syn_chictr]
enabled = true
```

---

## 运行方式

**完整流程**
```bash
cd apps/syn_mysql
python main.py
```

**单独运行某个 Worker**
```bash
cd apps/syn_mysql
python -m workers.1_syn_region
python -m workers.2_syn_cfdi
python -m workers.3_syn_cde
python -m workers.4_syn_cde_trial
python -m workers.5_syn_chictr
python -m workers.6_syn_institution
python -m workers.7_syn_investigator
python -m workers.8_syn_ethic
python -m workers.9_syn_company
python -m workers.10_syn_drug
```

---

## 关键设计特点

1. **统一去重策略**：所有表按 `sync_guid` 去重，已存在则跳过，保证幂等性
2. **分批同步**：每批 1000 行（`CHUNK_SIZE=1000`），避免内存溢出和长事务
3. **表存在性检查**：同步前检查源表和目标表是否存在，不存在则跳过并输出警告
4. **公共同步函数**：Worker 4~10 使用 `run_sqlite_mysql_table_sync` 公共函数，减少重复代码；Worker 1~3 内联实现相同逻辑
5. **额外去重列**：`syn_institution` 的 `trials_institution` 表额外按 `name` 列去重，防止同名机构重复写入
6. **目标表清空**：`syn_institution` 的 `trials_institution_similarity` 表同步前会 TRUNCATE 目标表，保证相似度数据全量刷新
7. **默认禁用控制**：`syn_cde`、`syn_company`、`syn_drug` 默认 `enabled=False`，需在配置中显式启用
