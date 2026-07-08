# 药品名称清洗方案

## 整体流程

药品名称清洗分为 **6 个阶段**，按顺序执行：

```
采集 → 规范化 → 分类 → 按类别清洗 → 分组合并 → 匹配
```

| 阶段 | Worker | 说明 |
|------|--------|------|
| 一、采集 | 1_cde / 2_cde_trial | 从 CDE 源库采集药品名称写入 `trials_drug_name` |
| 二、规范化 | 3_normalize_name | 调用 `normalize_name()` 做基础规范化 |
| 三、分类 | 3_normalize_name（同一步骤） | 调用 `classify_name()` 写入 `category` |
| 四、按类别清洗 | 4~7 四个 Worker | 按 `category` 路由到不同清洗逻辑 |
| 五、分组合并 | 8_group_merge | 按 `clean_name` 分组写入 `trials_drug` 标准表 |
| 六、匹配 | 9_cn_match | 标准索引精确匹配 + LLM API 兜底匹配 |

### 依赖关系

```
1_cde ──┐
        ├──→ 3_normalize_name ──→ 4_cn_eng_mixed_cleansing ──┐
2_cde ──┘                      ──→ 5_cn_pure_cleansing ──────┤
                               ──→ 6_eng_pure_cleansing ─────┤
                               ──→ 7_none_lang_cleansing ─────┤
                                                             ↓
                                          8_group_merge ──→ 9_cn_match
```

---

## 阶段一：采集

### Worker 1_cde：CDE 药品名称收集

从 `spider-cde.db` 的 11 张业务表逐一采集药品名称，upsert 到 `trials_drug_name`。

| 步骤 | 源表 | 名称字段 | third_party_id | 说明 |
|------|------|----------|----------------|------|
| 2 | cde_accept | drug_name | acceptid_code | 受理 |
| 3 | cde_accept_review | drug_name | acceptid_code | 审评进度 |
| 4 | cde_review_new | drug_name | accept_id | 新报公示 |
| 5 | cde_review_supplement | drug_name | accept_id | 补充资料任务公示 |
| 6 | cde_review_direct | drug_name | accept_id | 直接行政审批公示 |
| 7 | cde_priority | drug_name | prid_code | 优先审评 |
| 8 | cde_breakthrough | drug_name | bcnid_code | 突破性治疗 |
| 9 | cde_default | drug_name | accept_id / nid_code | 默示许可 |
| 10 | cde_consultation | variety_name | id | 附条件批准 |
| 11 | cde_market_drug | drgnamecn | acceptid_code | 上市药品 |
| 12 | cde_chemical_drug | drug_name + product_name | id_code | 上市化学药品（通用名+商品名各写一条） |

**名称有效性校验**（`_is_valid_drug_name`）：

| 规则 | 示例 | 结果 |
|------|------|------|
| 去首尾空白、引号、斜杠后为空 | `""`、`"''"`、`"//"` | 无效 |
| 值为 `"-"`、`"无"`、`"N/A"`（不区分大小写） | `"-"`、`"N/A"` | 无效 |
| 包含 ≥ 2 个连字符 | `"A-B-C"` | 无效 |

**输入输出示例**：

```
输入：cde_accept 行，drug_name="阿莫西林胶囊"，acceptid_code="CXHS2200001"
输出：upsert 到 trials_drug_name，name="阿莫西林胶囊"，source="cde_accept"，category="cn_eng_mixed"
```

### Worker 2_cde_trial：CDE 临床试验药品名称收集

从 `spider-cde-trial.db` 的 `cde_trial_drug` 表（关联 `cde_trial` 主表）采集药品名称。

4 个名称字段**去重后分别写入**：

| 字段 | 名称角色 | 说明 |
|------|----------|------|
| drug_name | 药物名称 | 试验用药物名称 |
| generic_name_cn | 中文通用名 | 中文通用名 |
| generic_name_en | 英文通用名 | 英文通用名 |
| product_name | 商品名称 | 商品名 |

**去重逻辑**：同一行内 4 个字段值经规范化比较（去空白、引号、斜杠）后，相同值只保留第一条。

**输入输出示例**：

```
输入：cde_trial_drug 行，drug_name="帕博利珠单抗"，generic_name_cn="帕博利珠单抗"，product_name="可瑞达"
输出：
  - name="帕博利珠单抗"，name_role="药物名称"（drug_name 与 generic_name_cn 去重后只写一条）
  - name="可瑞达"，name_role="商品名称"
```

---

## 阶段二：规范化

### Worker 3_normalize_name：药品名称规范化

对 `trials_drug_name` 中 `is_manual=0` 的记录，调用 `common/name_normalize.py` 的 `normalize_name()` 做基础规范化，结果写入 `clean_name`。

**`normalize_name()` 处理步骤**：

| 序号 | 步骤 | 说明 | 示例 |
|------|------|------|------|
| 1 | 繁转简 | 繁体中文转简体 | `臺北` → `台北` |
| 2 | 全角转半角 | 全角字符转半角 | `Ａ` → `A`，`１` → `1` |
| 3 | 专用符号替换 | `'` → `'`，删除 `""`，`Ⅰ` → `I`，`○` → `〇` | `二○二` → `二〇二` |
| 4 | 小写 | 英文字母统一小写 | `Pfizer` → `pfizer` |
| 5 | 拉丁脱敏 | 变音符号去除 | `ü` → `u`，`ç` → `c`，`á` → `a` |
| 6 | 符号替换空格 | 标点符号替换为空格 | `（分院）` → ` 分院 ` |
| 7 | 合并空白 | 多余空白合并为单空格 | `北京  协和` → `北京 协和` |

**输入输出示例**：

```
输入：name="阿莫西林胶囊"
输出：clean_name="阿莫西林胶囊"（纯中文无变化）

输入：name="Pfizer Inc."
输出：clean_name="pfizer inc."

输入：name="臺北協和醫院（分院）"
输出：clean_name="台北协和医院 分院"
```

---

## 阶段三：分类

与机构名称分类规则相同，在 Worker 3 中与规范化同一步完成。调用 `common/name_classify.py` 的 `classify_name()` 对 `clean_name` 分类，结果写入 `category`。

**分类规则**（按优先级）：

| 优先级 | 条件 | 分类 | 示例 |
|--------|------|------|------|
| 1 | 空名称或仅空白 | `none_lang` | `""`、`"   "` |
| 2 | 同时含中文与英文 | `cn_eng_mixed` | `"Company A 北京"` |
| 3 | 仅含中文（汉字及「〇」） | `cn_pure` | `"北京协和医院"`、`"第三〇二医院"` |
| 3 | 含中文但含数字/标点/括号 | `cn_eng_mixed` | `"3号车间"`、`"北京协和（分院）"` |
| 4 | 仅含英文（字母+空白+`.`） | `eng_pure` | `"Pfizer Inc."` |
| 4 | 含英文但含数字/其他标点 | `cn_eng_mixed` | `"ABC123"` |
| 5 | 既无中文也无英文 | `none_lang` | `"---"`、`"123"` |

---

## 阶段四：按类别清洗

根据 `category` 路由到不同 Worker 执行针对性清洗。四个 Worker 并行独立，互不依赖。

### 4.1 纯中文清洗（Worker 5_cn_pure_cleansing）

调用 `utils/name_cn_pure.py` 的 `clean_cn_pure_name()`。

> **当前状态**：药品的纯中文清洗函数为 TODO 桩实现，仅做 `strip()` 处理。后续将参考机构名称清洗逻辑补充具体规则。

**当前处理步骤**：

| 序号 | 步骤 | 说明 |
|------|------|------|
| 1 | 空值校验 | `None` 或空字符串返回 `""` |
| 2 | 去首尾空白 | `strip()` |

**输入输出示例**：

```
输入：clean_name="阿莫西林"
输出："阿莫西林"（当前无额外清洗逻辑）
```

> **参考**：机构名称的纯中文清洗（`apps/institution/utils/name_cn_pure.py`）已实现完整 8 步清洗流程：移除空白 → 符号规范化 → 临床试验中心截断 → 中心截断 → 医院截断 → 括号截断 → 再次医院截断 → 重复医院尾缀去除。药品清洗后续可参照此模式补充。

### 4.2 中英混合清洗（Worker 4_cn_eng_mixed_cleansing）

调用 `utils/name_cn_eng_mixed.py` 的 `clean_cn_eng_mixed_name()`。

> **当前状态**：药品的中英混合清洗函数为 TODO 桩实现，仅做 `strip()` 处理。

**当前处理步骤**：

| 序号 | 步骤 | 说明 |
|------|------|------|
| 1 | 空值校验 | `None` 返回 `""` |
| 2 | 去首尾空白 | `strip()` |

**输入输出示例**：

```
输入：clean_name="abc123注射液"
输出："abc123注射液"（当前无额外清洗逻辑）
```

> **参考**：机构名称的中英混合清洗（`apps/institution/utils/name_cn_eng_mixed.py`）已实现按是否含汉字路由到中文/英文清洗模块的框架。药品清洗后续可参照此模式补充。

### 4.3 纯英文清洗（Worker 6_eng_pure_cleansing）

调用 `utils/name_eng_pure.py` 的 `clean_eng_pure_name()`。

> **当前状态**：药品的纯英文清洗函数为 TODO 桩实现，仅做 `strip()` 处理。

**当前处理步骤**：

| 序号 | 步骤 | 说明 |
|------|------|------|
| 1 | 空值校验 | `None` 或空字符串返回 `""` |
| 2 | 去首尾空白 | `strip()` |

**输入输出示例**：

```
输入：clean_name="pfizer inc"
输出："pfizer inc"（当前无额外清洗逻辑）
```

> **参考**：机构名称的纯英文清洗（`apps/institution/utils/name_eng_pure.py`）已实现完整 10 步清洗流程，药品清洗后续可参照补充：
>
> | 序号 | 步骤 | 说明 | 示例 |
> |------|------|------|------|
> | 1 | 去首尾空白 | `strip()` | |
> | 2 | 统一标点和空白 | 不间断空格→空格，逗号/分号→空格，去句点 | `"amcr institute, inc."` → `"amcr institute inc"` |
> | 3 | 去除完整名称连续重复 | 前后半段相同则取半段 | `"hospital a hospital a"` → `"hospital a"` |
> | 4 | 去除工商说明尾巴 | dba / formerly / fka 等 | `"abc dba xyz"` → `"abc"` |
> | 5 | 去除科室/病区/研究点尾巴 | department / division / clinical trial site 等 | `"asan medical center department of endocrinology"` → `"asan medical center"` |
> | 6 | 去除末尾括号备注 | 末尾 `(...)` | `"pku hospital (pumch)"` → `"pku hospital"` |
> | 7 | hospital 截断 | 保留 hospital 及之前部分 | `"pku hospital east"` → `"pku hospital"` |
> | 8 | medical center 截断 | 保留 medical center 及之前部分 | `"UCSF Medical Center Department"` → `"UCSF Medical Center"` |
> | 9 | inc 结尾截断 | 保留 inc 结尾 | `"Acme inc"` → `"Acme inc"` |
> | 10 | 去除法人后缀 | inc / llc / ltd / corp 等 | `"amcr institute inc"` → `"amcr institute"` |

### 4.4 无语言清洗（Worker 7_none_lang_cleansing）

调用 `utils/name_none_lang.py` 的 `clean_none_lang_name()`。

> **当前状态**：无语言清洗函数为 TODO 桩实现，仅做 `strip()` 处理。

**当前处理步骤**：

| 序号 | 步骤 | 说明 |
|------|------|------|
| 1 | 空值校验 | `None` 或空字符串返回 `""` |
| 2 | 去首尾空白 | `strip()` |

**输入输出示例**：

```
输入：clean_name="123"
输出："123"（当前无额外清洗逻辑）
```

---

## 阶段五：分组合并

### Worker 8_group_merge：分组聚合药品标准表

按 `clean_name` 对 `trials_drug_name` 中的已清洗候选记录分组，将每组聚合后写入 `trials_drug` 标准表。

**处理步骤**：

| 序号 | 步骤 | 说明 |
|------|------|------|
| 1 | 加载配置和初始化 | 读取数据库路径 |
| 2 | 获取候选记录 | 从 `trials_drug_name` 获取所有已清洗候选记录 |
| 3 | 按 clean_name 分组 | 同一 `clean_name` 的记录归为一组 |
| 4 | 合并别名 | 每组内原始 `name` 去重后合并为 `aliases` JSON 数组 |
| 5 | 写入标准表 | upsert 到 `trials_drug`，字段：`name`、`clean_name`、`aliases` |

**输入输出示例**：

```
trials_drug_name 中：
  id=1, name="阿莫西林胶囊", clean_name="阿莫西林"
  id=2, name="阿莫西林片",   clean_name="阿莫西林"
  id=3, name="阿莫西林",     clean_name="阿莫西林"

trials_drug 写入：
  name="阿莫西林", clean_name="阿莫西林", aliases='["阿莫西林胶囊","阿莫西林片","阿莫西林"]'
```

---

## 阶段六：匹配

### Worker 9_cn_match：药品中文匹配

对 `trials_drug_name` 中 `is_manual=0` 的记录，通过**双重匹配策略**将别名/简称匹配为正式药品通用名。

**双重匹配策略**：

| 优先级 | 策略 | 说明 | 命中条件 |
|--------|------|------|----------|
| 1 | 标准索引精确匹配 | 在预加载的 `trials_drug` 索引中查找 | `clean_name` 完全匹配索引中的 `raw_clean_name` |
| 2 | LLM API 兜底匹配 | 调用第三方大模型 API（阿里云 DashScope） | API 返回的 `full_name` 在索引中命中 |

**处理步骤**：

| 序号 | 步骤 | 说明 |
|------|------|------|
| 1 | 加载配置 | 读取 API 密钥、URL、模型名 |
| 2 | 预加载标准药品索引 | 从 `trials_drug` 加载所有记录，构建 `raw_clean_name → 标准药品字段` 索引 |
| 3 | 创建 API 客户端 | 初始化 OpenAI 兼容客户端 |
| 4 | 获取候选记录总数 | `is_manual=0` 的记录 |
| 5 | 划分任务范围 | 按 ID 区间分片 |
| 6 | 多线程处理 | 每条记录依次尝试精确匹配 → API 匹配 |

**精确匹配流程**：

```
clean_name ∈ standard_index?
  ├─ 是 → 回写 clean_name、drug_type、dosage_form、specification，标记 is_manual=1
  └─ 否 → 调用 LLM API
            ├─ API 返回 full_name ∈ standard_index?
            │    ├─ 是 → 回写匹配结果，标记 is_manual=1
            │    └─ 否 → 跳过
            └─ API 调用失败 → 跳过
```

**LLM API 调用详情**：

- **接口**：OpenAI 兼容 `chat.completions`
- **模型**：`qwen3.5-plus`（默认，支持联网检索）
- **Prompt**：`你是药品名称规范化助手。用户输入可能是别名/简称/商品名/英文名等，请尽量通过联网检索或权威信息匹配正式药品通用名。`
- **返回格式**：`{"full_name":"...", "drug_type":"...", "dosage_form":"...", "specification":"..."}`
- **联网检索**：`enable_search: True`

**输入输出示例**：

```
输入：clean_name="可瑞达"，标准索引含 raw_clean_name="帕博利珠单抗"
精确匹配：未命中（"可瑞达" ≠ "帕博利珠单抗"）
API 匹配：API 返回 full_name="帕博利珠单抗"，命中索引
输出：回写 clean_name="帕博利珠单抗"，drug_type="单抗"，is_manual=1
```

---

## 数据流向总览

```
spider-cde.db (11 张表)  ──┐
                           ├──→ trials_drug_name ──→ normalize ──→ classify ──→ 按类别清洗
spider-cde-trial.db (1 张表) ┘                                                          │
                                                                                       ↓
                                                                      8_group_merge (按 clean_name 分组)
                                                                                       │
                                                                                       ↓
                                                                      trials_drug (标准药品表)
                                                                                       │
                                                                                       ↓
                                                                      9_cn_match (精确+API 匹配)
```

## 关键表结构

### trials_drug_name（药品名称明细表）

| 字段 | 说明 |
|------|------|
| id | 主键 |
| name | 原始药品名称 |
| clean_name | 清洗后名称 |
| category | 语言分类（cn_pure / eng_pure / cn_eng_mixed / none_lang） |
| source | 来源表名 |
| third_party_id | 第三方唯一 ID |
| drug_type | 药品类型 |
| dosage_form | 剂型 |
| specification | 规格 |
| is_manual | 是否已人工/匹配确认（0=待处理，1=已确认） |

### trials_drug（药品标准表）

| 字段 | 说明 |
|------|------|
| id | 主键 |
| name | 标准药品名 |
| clean_name | 清洗后名称 |
| aliases | 别名 JSON 数组 |
| drug_type | 药品类型 |
| dosage_form | 剂型 |
| specification | 规格 |
