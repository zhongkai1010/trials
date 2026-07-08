# Ethic Workers 功能清单说明

## 概述

`apps/ethic/workers` 目录包含 10 个 Worker 模块，负责从 **CDE（中国药物临床试验登记号）** 和 **ChiCTR（中国临床试验注册中心）** 两个数据源采集伦理委员会名称，经过规范化、按语言分类清洗、分组合并后，写入标准伦理委员会表，并与机构库和伦理委员会自身进行匹配关联。各 Worker 由 `main.py` 统一调度执行。

---

## Worker 执行顺序

```
1. cde                  →  从 CDE 数据源采集伦理委员会名称
2. chictr               →  从 ChiCTR 数据源采集伦理委员会名称
3. normalize_name       →  伦理委员会名称规范化
4. cn_eng_mixed_cleansing → 中英混合名称清洗
5. cn_pure_cleansing    →  纯中文名称清洗
6. eng_pure_cleansing   →  纯英文名称清洗
7. none_lang_cleansing  →  无语言分类名称清洗
8. group_merge          →  分组合并
9. match_institution    →  匹配关联机构
10. match_ethic         →  匹配伦理委员会
```

---

## Worker 功能详解

### 1. cde - CDE 伦理委员会名称采集

| 属性 | 说明 |
|------|------|
| **功能** | 从 CDE 试验库（cde_trial_ethic）采集伦理委员会名称，写入审批汇总表 |
| **执行方式** | 多线程 |
| **数据源** | 外部 CDE 数据库（cde_trial_ethic 表） |
| **输出** | 数据写入 `trials_ethic_committee_approval` 表 |
| **核心逻辑** | 按 (name, third_party_id, source) 去重 upsert；is_manual=1 的记录不覆盖 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 CDE 配置，获取 CDE 数据库路径等参数 |
| 2 | 获取 cde_trial_ethic 中需要处理的记录总数 | 查询 CDE 试验库中伦理委员会记录总数 |
| 3 | 划分任务范围 | 根据线程数切分索引区间 |
| 4 | 多线程按任务范围处理 | 从 CDE 库按区间读取记录，逐条 upsert 到审批汇总表 |
| 5 | 汇总结果 | 统计新增数、跳过数、失败数 |

---

### 2. chictr - ChiCTR 伦理委员会名称采集

| 属性 | 说明 |
|------|------|
| **功能** | 从 ChiCTR 试验库（ctr_trial_ethic + ctr_trial_detail）采集伦理委员会名称，写入审批汇总表 |
| **执行方式** | 多线程（两阶段：伦理表 + 详情表） |
| **数据源** | 外部 ChiCTR 数据库（ctr_trial_ethic 表、ctr_trial_detail 表） |
| **输出** | 数据写入 `trials_ethic_committee_approval` 表 |
| **核心逻辑** | 分两阶段处理：先从伦理表采集，再从详情表采集；按 (name, third_party_id, source) 去重 upsert |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取 ChiCTR 配置，获取 CTR 数据库路径等参数 |
| 2 | 获取 ctr_trial_ethic 中需要处理的记录总数 | 查询 CTR 伦理表记录总数 |
| 3 | 划分 ctr_trial_ethic 任务范围 | 根据线程数切分索引区间 |
| 4 | 多线程从 ctr_trial_ethic 处理 | 从 CTR 伦理表按区间读取，upsert 到审批汇总表 |
| 5 | 获取 ctr_trial_detail 中需要处理的记录总数 | 查询 CTR 详情表记录总数 |
| 6 | 划分 ctr_trial_detail 任务范围 | 根据线程数切分索引区间 |
| 7 | 多线程从 ctr_trial_detail 处理 | 从 CTR 详情表按区间读取，upsert 到审批汇总表 |
| 8 | 汇总结果 | 统计两阶段的新增数、跳过数、失败数 |

---

### 3. normalize_name - 伦理委员会名称规范化

| 属性 | 说明 |
|------|------|
| **功能** | 对审批汇总表中非手动记录的 clean_name 进行规范化处理 |
| **执行方式** | 多线程 |
| **数据源** | `trials_ethic_committee_approval` 表（is_manual=0） |
| **输出** | 更新 `clean_name` 和 `category` 字段 |
| **核心逻辑** | 调用 `normalize_name` 写 clean_name，再调用 `classify_name` 刷新 category；仅当有变化时写回 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取规范化配置 |
| 2 | 获取待处理记录总数 | 查询审批汇总表中非手动记录总数 |
| 3 | 划分任务范围 | 获取所有非手动记录 ID，按线程数均匀切分 |
| 4 | 多线程按任务范围处理 | 逐条规范化 clean_name 并重算 category，仅变化时写回 |
| 5 | 汇总结果 | 统计更新数、跳过数、失败数 |

---

### 4. cn_eng_mixed_cleansing - 中英混合名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对审批汇总表中 category=cn_eng_mixed 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程 |
| **数据源** | `trials_ethic_committee_approval` 表（category=cn_eng_mixed, is_manual=0） |
| **输出** | 更新 `clean_name` 和 `category` 字段 |
| **核心逻辑** | 调用 `clean_cn_eng_mixed_name` 去除冗余空格、统一括号等；清洗后重算 category |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取中英混合清洗配置 |
| 2 | 获取 category=cn_eng_mixed 的记录总数 | 查询审批汇总表中中英混合分类的非手动记录数 |
| 3 | 划分任务范围 | 获取候选 ID 列表，按线程数均匀切分 |
| 4 | 多线程按任务范围处理 | 逐条清洗 clean_name，仅变化时写回并重算 category |
| 5 | 汇总结果 | 统计更新数、跳过数、失败数 |

---

### 5. cn_pure_cleansing - 纯中文名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对审批汇总表中 category=cn_pure 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程 |
| **数据源** | `trials_ethic_committee_approval` 表（category=cn_pure, is_manual=0） |
| **输出** | 更新 `clean_name` 和 `category` 字段 |
| **核心逻辑** | 调用 `clean_cn_pure_name` 去除冗余后缀、统一格式等；清洗后重算 category |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取纯中文清洗配置 |
| 2 | 获取 category=cn_pure 的记录总数 | 查询审批汇总表中纯中文分类的非手动记录数 |
| 3 | 划分任务范围 | 获取候选 ID 列表，按线程数均匀切分 |
| 4 | 多线程按任务范围处理 | 逐条清洗 clean_name，仅变化时写回并重算 category |
| 5 | 汇总结果 | 统计更新数、跳过数、失败数 |

---

### 6. eng_pure_cleansing - 纯英文名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对审批汇总表中 category=eng_pure 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程 |
| **数据源** | `trials_ethic_committee_approval` 表（category=eng_pure, is_manual=0） |
| **输出** | 更新 `clean_name` 和 `category` 字段 |
| **核心逻辑** | 调用 `clean_eng_pure_name` 去除冗余空格、统一大小写等；清洗后重算 category |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取纯英文清洗配置 |
| 2 | 获取 category=eng_pure 的记录总数 | 查询审批汇总表中纯英文分类的非手动记录数 |
| 3 | 划分任务范围 | 获取候选 ID 列表，按线程数均匀切分 |
| 4 | 多线程按任务范围处理 | 逐条清洗 clean_name，仅变化时写回并重算 category |
| 5 | 汇总结果 | 统计更新数、跳过数、失败数 |

---

### 7. none_lang_cleansing - 无语言分类名称清洗

| 属性 | 说明 |
|------|------|
| **功能** | 对审批汇总表中 category=none_lang 的记录进行 clean_name 后处理 |
| **执行方式** | 多线程 |
| **数据源** | `trials_ethic_committee_approval` 表（category=none_lang, is_manual=0） |
| **输出** | 更新 `clean_name` 和 `category` 字段 |
| **核心逻辑** | 调用 `clean_none_lang_name` 将 clean_name 写空，并重算 category |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取无语言分类清洗配置 |
| 2 | 获取 category=none_lang 的记录总数 | 查询审批汇总表中无语言分类的非手动记录数 |
| 3 | 划分任务范围 | 获取候选 ID 列表，按线程数均匀切分 |
| 4 | 多线程按任务范围处理 | 逐条清洗 clean_name（写空），仅变化时写回并重算 category |
| 5 | 汇总结果 | 统计更新数、跳过数、失败数 |

---

### 8. group_merge - 分组合并

| 属性 | 说明 |
|------|------|
| **功能** | 按 clean_name 对审批汇总表中的已清洗记录分组，聚合后写入标准伦理委员会表 |
| **执行方式** | 单线程 |
| **数据源** | `trials_ethic_committee_approval` 表（已清洗候选记录） |
| **输出** | 数据写入 `trials_ethic_committee` 表 |
| **核心逻辑** | 按 clean_name 分组，合并别名列表（aliases）和联系人信息（contacts），upsert 到标准表 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取分组合并配置 |
| 2 | 获取所有已清洗候选记录 | 查询审批汇总表中所有候选记录 |
| 3 | 按 clean_name 分组聚合 | 将同名记录合并，聚合别名列表和联系人信息 |
| 4 | 写入 trials_ethic_committee | 将分组结果批量 upsert 到标准伦理委员会表 |
| 5 | 汇总结果 | 统计写入数、跳过数、失败数 |

---

### 9. match_institution - 匹配关联机构

| 属性 | 说明 |
|------|------|
| **功能** | 将标准伦理委员会表中非手动记录与机构库匹配，同步名称和地址信息 |
| **执行方式** | 多线程 |
| **数据源** | `trials_ethic_committee` 表（is_manual=0）+ 外部机构库（trials_institution） |
| **输出** | 更新 `trials_ethic_committee` 表的 name/clean_name/省市区地址字段 |
| **核心逻辑** | 用 clean_name 与机构库匹配（clean_name 相等或 aliases 包含该 clean_name）；目标 (name, clean_name) 冲突时合并 aliases 并删除冗余记录 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取匹配配置，获取伦理库和机构库路径 |
| 2 | 获取 is_manual=0 的记录总数 | 查询标准伦理委员会表中非手动记录总数 |
| 3 | 构建机构匹配索引 | 从机构库构建 clean_name → 机构信息的映射索引 |
| 4 | 划分任务范围 | 获取非手动记录 ID 列表，按线程数均匀切分 |
| 5 | 多线程匹配 | 逐条用 clean_name 在匹配索引中查找，收集匹配结果 |
| 6 | 合并写入 trials_ethic_committee | 批量应用匹配结果，含冲突合并与冗余删除 |
| 7 | 汇总结果 | 统计更新数、跳过数、失败数 |

---

### 10. match_ethic - 匹配伦理委员会

| 属性 | 说明 |
|------|------|
| **功能** | 将审批汇总表中非手动记录与标准伦理委员会表的 aliases 进行匹配，更新 clean_name |
| **执行方式** | 多线程 |
| **数据源** | `trials_ethic_committee_approval` 表（is_manual=0）+ `trials_ethic_committee` 表 |
| **输出** | 更新 `trials_ethic_committee_approval` 表的 clean_name 字段；命中手动记录时置 is_manual=1 |
| **核心逻辑** | 用审批记录的 name 在标准表的别名映射中查找；仅当标准伦理委员会 is_manual=1 时才将审批记录的 is_manual 置 1 |

**run 执行步骤**：

| 步骤 | 名称 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取匹配配置 |
| 2 | 获取 is_manual=0 的记录总数 | 查询审批汇总表中非手动记录总数 |
| 3 | 构建伦理委员会别名映射表 | 从标准表构建别名 → clean_name 的映射 |
| 4 | 划分任务范围 | 获取非手动记录 ID 列表，按线程数均匀切分 |
| 5 | 多线程匹配与更新 | 逐条用 name 在别名映射中查找，匹配成功则更新 clean_name |
| 6 | 汇总结果 | 统计更新数、跳过数、失败数 |

---

## 数据库表结构

```
trials_ethic_committee_approval (伦理审批汇总表)
    │
    └── trials_ethic_committee (标准伦理委员会表)
            │
            └── trials_institution (外部机构库，match_institution 使用)
```

### trials_ethic_committee_approval（伦理审批汇总表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 自增主键 |
| name | String | 伦理委员会名称 |
| clean_name | String | 清洗后名称 |
| approval_date | String | 批准日期 |
| review_conclusion | String | 审查结论 |
| approval_number | String | 批件号 |
| contact_name | String | 联系人 |
| contact_phone | String | 联系电话 |
| contact_email | String | 联系邮箱 |
| contact_address | String | 联系地址 |
| category | String | 语言分类（cn_pure/eng_pure/cn_eng_mixed/none_lang） |
| source | String | 来源（cde_trial/ctr_trial） |
| third_party_id | String | 第三方ID（关联试验登记号） |
| is_manual | Integer | 是否手动录入（0/1） |

**索引**：
- `idx_..._name` — name
- `idx_..._category_manual_id` — category, is_manual, id
- `idx_..._manual_id` — is_manual, id
- `idx_..._manual_clean_name` — is_manual, clean_name
- `uq_..._name_third_party_id_source` — name, third_party_id, source（唯一）

### trials_ethic_committee（标准伦理委员会表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 自增主键 |
| name | String | 伦理委员会名称 |
| clean_name | String | 清洗后名称 |
| aliases | Text | 别名列表（JSON） |
| province | String | 省 |
| city | String | 市 |
| district | String | 区 |
| address | String | 地址 |
| contacts | Text | 联系人JSON数组 |
| is_manual | Integer | 是否手动录入（0/1） |

**索引**：
- `idx_..._clean_name` — clean_name
- `idx_..._manual_id` — is_manual, id
- `uq_..._name_clean_name` — name, clean_name（唯一）

---

## 执行场景

### 首次全量处理
```
cde → chictr → normalize_name → cn_eng_mixed_cleansing → cn_pure_cleansing
→ eng_pure_cleansing → none_lang_cleansing → group_merge → match_institution
→ match_ethic
```

### 仅清洗阶段
```
normalize_name → cn_eng_mixed_cleansing → cn_pure_cleansing
→ eng_pure_cleansing → none_lang_cleansing → group_merge
```

### 仅匹配阶段
```
match_institution → match_ethic
```

---

## 运行方式

**完整流程（main.py 默认执行前 8 个 Worker）**
```bash
cd apps/ethic
python main.py
```

**单独运行某个 Worker**
```bash
cd apps/ethic
python -m workers.1_cde
python -m workers.3_normalize_name
python -m workers.9_match_institution
python -m workers.10_match_ethic
```

---

## 关键设计特点

1. **双数据源采集**：CDE 和 ChiCTR 两个独立数据源，各自从不同外部数据库读取伦理委员会信息
2. **语言分类清洗**：按 cn_pure / eng_pure / cn_eng_mixed / none_lang 四类分别清洗，每类使用专用清洗函数
3. **is_manual 保护**：所有 Worker 仅处理 is_manual=0 的记录，手动录入数据不会被覆盖
4. **分组合并机制**：group_merge 按 clean_name 分组，合并别名和联系人信息，形成标准伦理委员会表
5. **双向匹配**：match_institution 与机构库匹配补全地址信息，match_ethic 与标准表别名匹配回写 clean_name
6. **批量写入策略**：所有数据库操作均采用批量提交，减少 IO 开销
