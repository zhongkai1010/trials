# 企业名称清洗方案

## 整体流程

企业名称清洗分为 4 个阶段，按顺序执行，前一阶段的输出是后一阶段的输入：

```
采集 → 规范化 → 分类 → 按类别清洗
```

| 阶段 | Worker | 输入 | 输出 | 依赖 |
|------|--------|------|------|------|
| 一、采集 | `1_cde` / `2_cde_trial` | CDE / CDE Trial 原始数据 | `trials_company_name.name` | 无 |
| 二、规范化 | `3_normalize_name` | `name` 原始字段 | `name` 规范化后 + `lang` 分类字段 | 阶段一 |
| 三、分类 | `3_normalize_name`（内含） | 规范化后 `name` | `lang` 字段 | 阶段二 |
| 四、按类别清洗 | `4_cn_eng_mixed` / `5_cn_pure` / `6_eng_pure` / `7_none_lang` | 规范化 + 分类后的记录 | `name` 清洗后 | 阶段三 |

---

## 阶段一：采集

**Worker**：`1_cde`、`2_cde_trial`

从 CDE 和 CDE Trial 数据源采集企业名称，写入 `trials_company_name` 表的 `name` 字段。

| 数据源 | Worker | 说明 |
|--------|--------|------|
| CDE | `1_cde` | 采集 CDE 登记的企业名称 |
| CDE Trial | `2_cde_trial` | 采集 CDE 试验登记的企业名称 |

**输出示例**：

| name |
|------|
| 津药达仁堂集团股份有限公司达仁堂制药厂 |
| 默 沙 东 研 发 (中国) 有 限 公 司 |
| array biopharma inc a wholly owned subsidiary of pfizer inc |

---

## 阶段二：规范化

**Worker**：`3_normalize_name`

调用 `common/name_normalize.py` 的 `normalize_name()` 进行基础规范化，再调用 `classify_name()` 进行语言分类。

### 规范化步骤（`normalize_name()`）

| 步骤 | 操作 | 输入示例 | 输出示例 |
|------|------|----------|----------|
| 1 | 繁体转简体 | `臨牀醫藥` | `临床医药` |
| 2 | 全角转半角 | `ＡＢＣ１２３` | `ABC123` |
| 3 | 专用符号替换 | — | — |
| 4 | 转小写 | `Pfizer Inc` | `pfizer inc` |
| 5 | 拉丁字符脱敏 | — | — |
| 6 | 符号替换为空格 | — | — |
| 7 | 合并多余空白 | `a  b   c` | `a b c` |

### 分类步骤（`classify_name()`）

与机构名称分类规则相同，将名称分为 4 类：

| 分类 | 含义 | 判定规则 |
|------|------|----------|
| `cn_pure` | 纯中文 | 仅含中文字符与中文标点 |
| `eng_pure` | 纯英文 | 仅含英文字母、数字与英文标点 |
| `cn_eng_mixed` | 中英混合 | 同时含中文与英文字符 |
| `none_lang` | 无语言 | 不属于以上任何类别 |

**输出示例**：

| name | lang |
|------|------|
| 津药达仁堂集团股份有限公司达仁堂制药厂 | cn_pure |
| 默 沙 东 研 发 (中国) 有 限 公 司 | cn_eng_mixed |
| array biopharma inc a wholly owned subsidiary of pfizer inc | eng_pure |

---

## 阶段三：分类

分类在阶段二的 `3_normalize_name` Worker 中一并完成，分类结果写入 `lang` 字段。后续阶段四的各 Worker 根据 `lang` 值路由到对应清洗逻辑。

| lang 值 | 路由到 Worker |
|---------|--------------|
| `cn_pure` | `5_cn_pure_cleansing` |
| `cn_eng_mixed` | `4_cn_eng_mixed_cleansing` |
| `eng_pure` | `6_eng_pure_cleansing` |
| `none_lang` | `7_none_lang_cleansing` |

---

## 阶段四：按类别清洗

### 4.1 纯中文清洗

**Worker**：`5_cn_pure_cleansing`
**调用函数**：`utils/name_cn_pure.py` → `clean_cn_pure_name()`

| 步骤 | 操作 | 输入示例 | 输出示例 |
|------|------|----------|----------|
| 1 | 去首尾空白 | `  甲公司  ` | `甲公司` |
| 2 | 句号分隔时取最长段 | `甲公司。乙有限责任公司` | `乙有限责任公司` |
| 3 | 重复公司名前缀去重 | `印度太阳药业有限公司印度太阳药业有限公司上海代表处` | `印度太阳药业有限公司` |
| 4 | 「株式会社」开头日式公司名去分支工厂 | `株式会社富士药品富山工厂` | `株式会社富士药品` |
| 4 | 「株式会社」开头日式公司名去代表处 | `株式会社xxx北京代表处` | `株式会社xxx` |
| 5 | 按法人实体标记截取第一家主体 | `津药达仁堂集团股份有限公司达仁堂制药厂` | `津药达仁堂集团股份有限公司` |

**步骤5 法人标记匹配规则**：按标记长度降序匹配，确保长标记优先命中：

| 优先级 | 法人标记 |
|--------|----------|
| 1 | 股份有限公司 |
| 2 | 有限责任公司 |
| 3 | 有限公司 |
| 4 | 株式会社 |
| 5 | 公司 |

**步骤间依赖**：1 → 2 → 3 → 4 → 5（严格顺序，每步依赖上一步输出）

---

### 4.2 中英混合清洗

**Worker**：`4_cn_eng_mixed_cleansing`
**调用函数**：`utils/name_cn_eng_mixed.py` → `clean_cn_eng_mixed_name()`

根据字符组成路由到 4 条路径：

```
输入名称
  ├─ 仅中文与括号 ─────→ 路径A（约93%样本）
  ├─ 无汉字、含英文 ────→ 路径B
  ├─ 中英混排 ──────────→ 路径C
  └─ 仅中文但含空格/数字 → 路径D
```

#### 路径A：仅中文与括号（`_clean_cn_paren_only`）

| 步骤 | 操作 | 输入示例 | 输出示例 |
|------|------|----------|----------|
| 1 | 修复断裂中文关键词 | `默 沙 东 研 发 (中国) 有 限 公 司` | `默沙东研发(中国)有限公司` |
| 2 | 按空格选取含「公司」的片段 | `制剂生产企业 诺和诺德(中国)制药有限公司` | `诺和诺德(中国)制药有限公司` |
| 3 | 句号分隔时取最长段 | `甲公司。乙有限公司` | `乙有限公司` |
| 4 | 多机构连写时截取至第一个「公司」 | `甲有限公司乙有限公司` | `甲有限公司` |
| 5 | 未闭合括号说明截断 | `甲公司(中国` | `甲公司` |

**步骤间依赖**：1 → 2 → 3 → 4 → 5（严格顺序）

#### 路径B：无汉字、含英文（`_clean_en_company`）

| 步骤 | 操作 | 输入示例 | 输出示例 |
|------|------|----------|----------|
| 1 | 编号列表取第一家 | `1 msd ireland 2 merck llc` | `msd ireland` |
| 2 | 多机构时在第一个法人后缀处截断 | `novartis pharma gmbh novartis manufacturing llc` | `novartis pharma gmbh` |
| 3 | 兜底：limited llc 等相邻后缀 | `amgen manufacturing limited llc` | `amgen manufacturing limited` |
| 4 | 第二段 llc 实体截断 | — | — |
| 5 | 未闭合括号截断 | `pfizer (china` | `pfizer` |
| 6 | 去掉末尾噪声括号 | `novartis ( )` | `novartis` |

**步骤间依赖**：1 → 2 → 3 → 4 → 5 → 6（严格顺序）

#### 路径C：中英混排（`_clean_mixed_company`）

| 子路径 | 条件 | 操作 | 输入示例 | 输出示例 |
|--------|------|------|----------|----------|
| 英文开头 | 首字符为英文 | 括号外首个汉字前截断 → 英文法人规则 | `pfizer china 有限公司` | `pfizer` |
| 中文开头 | 首字符为中文 | 截取至第一个「公司」→ 空格分段与孤括号 | `辉瑞制药有限公司 pfizer inc` | `辉瑞制药有限公司` |

**步骤间依赖**：先判断首字符语言，再进入对应子路径，子路径内部步骤按顺序执行。

#### 路径D：仅中文但含空格/数字（`_clean_cn_with_noise`）

| 步骤 | 操作 | 输入示例 | 输出示例 |
|------|------|----------|----------|
| 1 | 修复断裂中文关键词 | `默 沙 东 有 限 公 司` | `默沙东有限公司` |
| 2 | 按空格选取含「公司」的片段 | `第3车间 甲有限公司` | `甲有限公司` |
| 3 | 句号分隔取最长段 | `甲公司。乙有限公司` | `乙有限公司` |
| 4 | 截取至第一个「公司」 | `甲有限公司乙公司` | `甲有限公司` |
| 5 | 数字转中文（含「号」时不转） | `第3制药厂` | `第三制药厂` |
| 6 | 未闭合括号截断 | `甲公司(中国` | `甲公司` |

**步骤间依赖**：1 → 2 → 3 → 4 → 5 → 6（严格顺序）

---

### 4.3 纯英文清洗

**Worker**：`6_eng_pure_cleansing`
**调用函数**：`utils/name_eng_pure.py` → `clean_eng_pure_name()`

| 步骤 | 操作 | 输入示例 | 输出示例 |
|------|------|----------|----------|
| 1 | 去首尾空白 | `  pfizer inc  ` | `pfizer inc` |
| 2 | 编号列表取第一家 | `1 msd ireland 2 merck llc` | `msd ireland` |
| 3 | subsidiary of 截断 | `array biopharma inc a wholly owned subsidiary of pfizer inc` | `array biopharma inc` |
| 4 | division of 截断 | `janssen r d a division of janssen pharmaceutica nv` | `janssen r d` |
| 5 | and company 连写取首段 | `eli lilly and company bsp pharmaceuticals s p a` | `eli lilly and company` |
| 6 | 多机构时在第一个强法人后缀处截断 | `novartis pharma gmbh novartis manufacturing llc` | `novartis pharma gmbh` |
| 7 | 相邻双后缀保留第一个 | `amgen manufacturing limited llc` | `amgen manufacturing limited` |
| 8 | 去掉 trading as 尾部 | `xyz trading as abc` | `xyz` |
| 9 | 按法人后缀标记去掉尾部法律形式 | `patheon inc` | `patheon` |
| 9 | 按法人后缀标记去掉尾部法律形式（多段） | `bayer weimar gmbh co kg` | `bayer weimar` |
| 10 | 去掉末尾短令牌法人形式 | `ge healthcare as` | `ge healthcare` |

**步骤间依赖**：1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10（严格顺序，每步依赖上一步输出）

---

### 4.4 无语言清洗

**Worker**：`7_none_lang_cleansing`
**调用函数**：`utils/name_none_lang.py` → `clean_none_lang_name()`

| 步骤 | 操作 | 输入示例 | 输出示例 |
|------|------|----------|----------|
| 1 | 直接返回空字符串 | 任意 | `""` |

无语言分类的名称被视为无效数据，统一清空。

---

## Worker 执行顺序与依赖关系

```
1_cde ─────────┐
               ├─→ 3_normalize_name ──→ 4_cn_eng_mixed_cleansing
2_cde_trial ───┘       │              ├─→ 5_cn_pure_cleansing
                       │              ├─→ 6_eng_pure_cleansing
                       │              └─→ 7_none_lang_cleansing
                       │
                   （分类结果路由）
```

- **阶段一**（`1_cde`、`2_cde_trial`）可并行执行，互不依赖。
- **阶段二、三**（`3_normalize_name`）依赖阶段一完成。
- **阶段四**的 4 个 Worker 依赖阶段三的分类结果，彼此可并行执行。
