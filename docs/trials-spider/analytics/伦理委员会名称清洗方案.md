# 伦理委员会名称清洗方案

## 整体流程

伦理委员会名称清洗分为 **6 个阶段**，由 10 个 Worker 依次执行：

```
采集 → 规范化 → 分类 → 按类别清洗 → 分组合并 → 匹配关联
 1~2      3        3      4~7         8          9~10
```

| 阶段 | Worker | 职责 | 依赖 |
|------|--------|------|------|
| 一、采集 | 1_cde, 2_chictr | 从数据源采集伦理委员会名称 | 无 |
| 二、规范化 | 3_normalize_name | 基础文本规范化 | 阶段一 |
| 三、分类 | 3_normalize_name | 语言分类（cn_pure / eng_pure / cn_eng_mixed / none_lang） | 阶段二 |
| 四、按类别清洗 | 4~7 | 根据分类调用不同清洗函数 | 阶段三 |
| 五、分组合并 | 8_group_merge | 按 clean_name 分组合并，生成标准记录 | 阶段四 |
| 六、匹配关联 | 9_match_institution, 10_match_ethic | 关联标准机构 / 标准伦理委员会 | 阶段五 |

---

## 阶段一：采集

### Worker 1_cde

- **数据源**：CDE（中国药物临床试验登记与信息公示平台）
- **写入目标**：`trials_ethic_committee_approval` 表的 `name` 字段

### Worker 2_chictr

- **数据源**：ChiCTR（中国临床试验注册中心）
- **分两阶段采集**：
  1. `ctr_trial_ethic`：试验-伦理关联数据
  2. `ctr_trial_detail`：试验详情中的伦理信息
- **写入目标**：`trials_ethic_committee_approval` 表的 `name` 字段

---

## 阶段二：规范化（Worker 3_normalize_name）

调用 `common/name_normalize.py` 的 `normalize_name()` 对原始 `name` 做基础规范化，结果写入 `clean_name` 字段。

### 规范化步骤

| 步骤 | 操作 | 说明 | 输入示例 | 输出示例 |
|------|------|------|----------|----------|
| 1 | 繁体转简体 | `traditional_to_simplified()` | `臺北協和醫院` | `台北协和医院` |
| 2 | 全角转半角 | `fullwidth_to_halfwidth()` | `ＡＢＣ１２３` | `ABC123` |
| 3 | 专用符号替换 | `_replace_institution_name_symbols()`：右单引号 `'` → `'`，左右双引号删除，罗马数字 Ⅰ → `I`，白圈 ○ → 〇 | `解放军第○一医院` | `解放军第〇一医院` |
| 4 | 小写归一 | `to_lowercase()` | `Sangini Hospital` | `sangini hospital` |
| 5 | 拉丁变音脱敏 | `_strip_latin_accents()`：ü→u、ç→c、á→a 等 | `Hôpital Universitaire` | `Hopital Universitaire` |
| 6 | 符号替换空格 | `replace_symbols_with_space()`：将非字母数字符号替换为空格 | `北京-协和(分院)` | `北京 协和 分院` |
| 7 | 合并空白 | `collapse_whitespace()`：连续空白折叠为单个空格 | `北京  协和   分院` | `北京 协和 分院` |

---

## 阶段三：分类（Worker 3_normalize_name）

规范化完成后，调用 `common/name_classify.py` 的 `classify_name()` 对 `clean_name` 做语言分类，结果写入 `category` 字段。

### 分类规则

```
输入: clean_name（已规范化）
         │
         ▼
    是否为空/纯空白？ ──是──→ none_lang
         │否
         ▼
    同时含中文和英文？ ──是──→ cn_eng_mixed
         │否
         ▼
    仅含中文？ ──是──→ 去首尾空白后仅含汉字及「〇」？ ──是──→ cn_pure
         │否                                        │否
         │                                          ▼
         │                                    cn_eng_mixed
         ▼
    仅含英文？ ──是──→ 去首尾空白后仅含字母/空白/句点？ ──是──→ eng_pure
         │否                                        │否
         │                                          ▼
         │                                    cn_eng_mixed
         ▼
    既无中文也无英文 ──→ none_lang
```

| 分类 | 含义 | 示例 |
|------|------|------|
| `cn_pure` | 纯中文（仅汉字及「〇」） | `北京协和医院`、`中国人民解放军第三〇二医院` |
| `eng_pure` | 纯英文（仅字母、空白、句点） | `sangini hospital`、`pfizer inc.` |
| `cn_eng_mixed` | 中英混合或含数字/标点 | `北京协和（分院）`、`abc123`、`3号车间` |
| `none_lang` | 空名称或无中英文 | `""`、`---`、`123` |

---

## 阶段四：按类别清洗

根据 `category` 字段路由到不同 Worker，调用对应清洗函数处理 `clean_name`。

### 4.1 纯中文清洗（Worker 5_cn_pure_cleansing）

调用 `apps/ethic/utils/name_cn_pure.py` 的 `clean_cn_pure_name()`。

**清洗目标**：从伦理委员会全称中提取宿主机构名称（医院/中心/大学/疾控等），去掉伦理委员会后缀、临床试验职能尾缀与误入的试验标题。

#### 清洗步骤

| 步骤 | 操作 | 说明 | 输入示例 | 输出示例 |
|------|------|------|----------|----------|
| 1 | 去空白 | `remove_all_spaces()`：去除所有空白字符 | `复旦大学 附属 肿瘤医院` | `复旦大学附属肿瘤医院` |
| 2 | 符号规范化 | `normalize_special_symbols()`：白圈 ○ → 中文数字 〇 | `解放军第○一医院` | `解放军第〇一医院` |
| 3 | 空值/无效名检查 | 命中 `_INVALID_STANDALONE_NAMES`（如 `伦理委员会`、`伦理审查批件`）直接返回空 | `伦理审查批件` | `""` |
| 4 | 截断临床试验机构尾缀 | `truncate_before_clinical_trial_center()`：在 `国家药物临床试验机构` 等关键词处截断，保留前缀机构名 | `华中科技大学国家药物临床试验机构伦理委员会` | `华中科技大学` |
| 5 | 剥离伦理委员会后缀 | `_strip_suffixes_from_end()`：按长度降序从尾部迭代剥离 `_ETHIC_SUFFIXES`（含 120+ 条伦理后缀） | `复旦大学附属肿瘤医院医学伦理委员会` | `复旦大学附属肿瘤医院` |
| 6 | 去除嵌入伦理短语 | `_remove_embedded_ethic_phrases()`：去除嵌在机构名中间的伦理短语（`临床试验伦理委员会`、`医学伦理委员会`、`伦理委员会`）及噪声片段（`医学伦理医院`、`生物医院`） | `德阳市临床试验伦理委员会人民医院` | `德阳市人民医院` |
| 7 | 剥离职能尾缀 | `_strip_functional_suffixes()`：从尾部剥离 `_FUNCTIONAL_SUFFIXES`（如 `临床医学`、`临床研究`、`疫苗临床` 等），但以 `学院`/`研究所`/`研究院` 结尾时不剥 | `湖南省妇幼保健院临床医学` | `湖南省妇幼保健院` |
| 8 | 按「中心」截断 | `apply_separator_center()`：按最后一次出现的「中心」截断，保留中心及之前部分；若「中心」后紧跟医院主体（如 `中心人民医院`）则不裁剪；含括号时跳过 | `中山大学肿瘤防治中心伦理委员会` | `中山大学肿瘤防治中心` |
| 9 | 按「医院」截断 | `apply_separator_hospital()`：按最后一次「医院」截断，保留医院及之前部分；含「中心」或括号时跳过 | `北京协和医院东院区伦理委员会` | `北京协和医院` |
| 10 | 括号截断 | `truncate_at_first_parenthesis()`：若括号内文本长度 ≥ 3，在第一个左括号处截断 | `上海市东方医院(同济大学附属东方医院)` | `上海市东方医院` |
| 11 | 再次按「医院」截断 | `apply_separator_hospital()`：二次处理截断后残留 | — | — |
| 12 | 重复医院去重 | `remove_repeated_hospital_suffix()`：去掉 `完整医院名 + 短医院名` 形式的重复 | `四川省人民医院人民医院` | `四川省人民医院` |
| 13 | 规范重复 token | `normalize_duplicate_hospital_token()`：`医院医院` → `医院`，`中心中心` → `中心` | `肿瘤医院医院` | `肿瘤医院` |
| 14 | 最终校验 | `_finalize()`：再次剥离残留伦理后缀 → 嵌入伦理短语 → 职能尾缀 → 重复 token → 检查是否命中无效名 → 是否像试验标题 → 是否含机构关键词 | `华中科技大学药物临床试验伦理委员会` | `华中科技大学` |

#### 最终校验规则

`_finalize()` 内部依次执行：

1. 再次剥离伦理后缀 `_ETHIC_SUFFIXES`
2. 再次去除嵌入伦理短语
3. 再次剥离职能尾缀
4. 再次剥离伦理后缀（二次清理）
5. 规范重复 token
6. 命中 `_INVALID_STANDALONE_NAMES` → 返回 `""`
7. `_looks_like_trial_title()` 识别为试验标题 → 返回 `""`
8. `_has_institution_marker()` 不含机构关键词 → 返回 `""`

#### 端到端示例

| 输入 | 输出 |
|------|------|
| `复旦大学附属肿瘤医院医学伦理委员会` | `复旦大学附属肿瘤医院` |
| `中山大学肿瘤防治中心伦理委员会` | `中山大学肿瘤防治中心` |
| `华中科技大学药物临床试验伦理委员会` | `华中科技大学` |
| `湖南省妇幼保健院临床医学伦理审查委员会` | `湖南省妇幼保健院` |
| `伦理审查批件` | `""` |
| `他达拉非片在健康人体空腹餐后状态下的生物等效性试验` | `""` |

---

### 4.2 中英混合清洗（Worker 4_cn_eng_mixed_cleansing）

调用 `apps/ethic/utils/name_cn_eng_mixed.py` 的 `clean_cn_eng_mixed_name()`。

**清洗目标**：从伦理批件/委员会全称中提取受托机构主体名称，去掉伦理后缀、试验题目噪声与英文说明。

#### 清洗步骤

| 步骤 | 操作 | 说明 | 输入示例 | 输出示例 |
|------|------|------|----------|----------|
| 1 | 折叠空白 | `collapse_whitespace()` | `上海市  东方医院` | `上海市 东方医院` |
| 2 | 试验题目/乱码识别 | `_is_trial_title_or_garbage()`：识别误分类的试验题目、十六进制乱码、纯英文伦理组织名，命中则直接返回空 | `一项评价…多中心随机双盲…临床试验` | `""` |
| 3 | 无汉字走英文路径 | `_has_cjk()` 判断无汉字时调用 `_clean_english_ethic_name()` | `neelima hospital ethics committee` | `neelima hospital` |
| 4 | 修复断裂关键词 | `_normalize_broken_cn_keywords()`：修复 `医 院`、`中 心`、`伦 理`、`肿 瘤`、`医 学` 等被空格断开的关键词 | `复旦大学附属肿瘤医 院` | `复旦大学附属肿瘤医院` |
| 5 | 去首部乱码 | `_strip_leading_non_cjk_prefix()`：去掉首部非中文编号/乱码前缀 | `1上海市公共卫生临床中心` | `上海市公共卫生临床中心` |
| 6 | 去伦理/试验后缀 | `_strip_ethic_noise_suffixes()`：按长度降序将 `_ETHIC_NOISE_SUFFIXES`（含 55 条后缀）替换为空格 | `中日友好医院药物临床试验伦理委员会` | `中日友好医院` |
| 7 | 去中间业务噪声 | `_strip_middle_trial_noise()`：将机构名与伦理后缀之间的 `药物 器械`、`科技伦理` 等噪声替换为空格 | `上海市东方医院药物 器械临床试验` | `上海市东方医院 临床试验` |
| 8 | 折叠空白 | `collapse_whitespace()` | — | — |
| 9 | 去尾部括号说明 | `_strip_trailing_paren_suffix()` | `复旦大学附属肿瘤医院(组长单位伦理委员会)` | `复旦大学附属肿瘤医院` |
| 10 | 去尾部英文 | `_strip_trailing_english_after_cjk()`：保留最后一个汉字及其之前的片段 | `首都医科大学附属北京佑安医院 ethics committee` | `首都医科大学附属北京佑安医院` |
| 11 | 按空格选机构片段 | `_pick_institution_segment()`：按空白拆分，优先选取含 `医院` > `研究所` > `中心` 的片段 | `国家癌症中心 中国医学科学院肿瘤医院伦理委员会` | `中国医学科学院肿瘤医院伦理委员会` |
| 12 | 按锚点截断 | `_truncate_institution_anchor()`：按优先级 `医院 > 疾控中心 > 中心 > 研究所 > 卫生院/保健院/防治所` 在括号外截断 | `上海市东方医院(同济大学附属东方医院)医学伦理` | `上海市东方医院` |
| 13 | 再次去尾部括号 | `_strip_trailing_paren_suffix()` | — | — |
| 14 | 处理孤左括号 | `_strip_orphan_opening_paren()`：仅有左括号无右括号时截断 | `北京协和医院(分院` | `北京协和医院` |
| 15 | 处理孤右括号 | `_strip_orphan_closing_paren()`：仅有右括号无左括号时截断 | `山西省中医院)` | `山西省中医院` |
| 16 | 按逗号截断 | `_truncate_by_comma()`：取第一个逗号前的片段 | `北京协和医院,东院` | `北京协和医院` |
| 17 | 连续数字转中文 | `_convert_multi_digits_to_chinese()`：连续 2 位及以上 ASCII 数字逐位转中文 | `中国人民解放军307医院` | `中国人民解放军三〇七医院` |
| 18 | 连续 o 转 〇 | `_convert_multi_o_to_zero()`：连续 2 个及以上 o/ο → 〇 | `第九oo医院` | `第九〇〇医院` |
| 19 | 孤立数字转中文 | `_convert_isolated_ascii_digit_to_chinese()`：孤立 ASCII 数字逐位转中文 | `第7医学中心` | `第七医学中心` |
| 20 | 孤立 o 转 〇 | `_convert_isolated_o_to_zero()`：孤立 o/ο → 〇 | `第三o七医院` | `第三〇七医院` |
| 21 | 去起始拉丁字母 | `_strip_leading_latin_prefix()`：去掉以拉丁字母开头的噪声前缀 | `hospital马偕纪念医院` | `马偕纪念医院` |
| 22 | 再次去伦理后缀 | `_strip_ethic_noise_suffixes()` | — | — |
| 23 | 折叠空白 | `collapse_whitespace()` | — | — |

#### 试验题目/乱码识别规则

`_is_trial_title_or_garbage()` 命中以下任一条件则返回空：

1. 空白文本
2. 含十六进制乱码（连续 8 组以上 2 位十六进制）
3. 以试验题目常见开头（`一项`、`评价`、`评估`、`比较`、`关于`、`在健康`、`随机`、`双盲` 等）
4. 无汉字且拉丁词块 ≥ 8 个
5. 无机构锚点且长度 > 24
6. 含 `临床试验` 但无机构锚点
7. 含试验体标记（`生物等效`、`有效性`、`安全性`、`药代动力学`、`注射液`、`胶囊` 等）且无伦理委员会关键词且无机构锚点

#### 纯英文路径（无汉字时）

`_clean_english_ethic_name()` 在以下分隔符前截断：

| 分隔符 | 示例 |
|--------|------|
| `institutional ethics` | `jamia hamdard institutional ethics committee` → `jamia hamdard` |
| `institutional review` | — |
| `ethics committee` | `sangini hospital ethics committee` → `sangini hospital` |
| `ethics review` | — |
| `independent ethics` | `conscience independent ethics committee` → `conscience` |
| `irb` | `advarra irb` → `advarra` |
| `iec` | — |

#### 端到端示例

| 输入 | 输出 |
|------|------|
| `河南(郑州)中汇心血管病医院伦理委员会` | `河南(郑州)中汇心血管病医院` |
| `上海市东方医院药物 器械临床试验伦理委员会` | `上海市东方医院` |
| `中国人民解放军第三o七医院药物临床试验伦理委员会` | `中国人民解放军第三〇七医院` |
| `湖北省疾病预防控制中心(湖北省预防医学科学院)伦理委员会` | `湖北省疾病预防控制中心` |
| `人纤维蛋白原(fch)治疗…多中心临床研究` | `""` |

---

### 4.3 纯英文清洗（Worker 6_eng_pure_cleansing）

调用 `apps/ethic/utils/name_eng_pure.py` 的 `clean_eng_pure_name()`。

**清洗目标**：从英文伦理委员会全称中提取机构或伦理组织主体名称，去掉 ethics committee / IRB / IEC 等后缀及乱序前缀。

#### 清洗步骤

| 步骤 | 操作 | 说明 | 输入示例 | 输出示例 |
|------|------|------|----------|----------|
| 1 | 基础归一 | `_normalize_base()`：全角转半角 → 小写 → 引号统一 → 空白折叠 | `Sangini Hospital Ethics Committee` | `sangini hospital ethics committee` |
| 2 | 拼写修正 | `_fix_common_typos()`：`commitiee` → `committee`、`ethiecs` → `ethics`、`idependent` → `independent`、`multispecialily` → `multispeciality` | `independent ethics commitiee` | `independent ethics committee` |
| 3 | 占位值检查 | `_is_invalid()`：命中 `na`、`n/a`、`iec`、`irb`、`none`、`null`、`unknown`、`tbd`、`tba` 等直接返回空 | `na` | `""` |
| 4 | 去尾部括号说明 | `_strip_trailing_parentheses()` | `jamia hamdard institutional ethics committee (jhiec)` | `jamia hamdard institutional ethics committee` |
| 5 | 剥离乱序伦理前缀 | `_extract_after_ethic_prefix()`：处理 `institutional ethics committee {org}` 等伦理短语在前、机构名在后的形态 | `institutional ethics committee sehgal nursing home` | `sehgal nursing home` |
| 6 | 从尾部剥离伦理后缀 | `_strip_suffixes_from_end()`：按长度降序迭代剥离 `_ETHIC_SUFFIXES`（含 17 条后缀） | `sangini hospital ethics committee` | `sangini hospital` |
| 7 | 按内嵌分隔符截断 | `_truncate_at_ethic_separator()`：在嵌入的 ethics / IRB / IEC 分隔符处截断，取最早命中位置 | `conscience independent ethics committee` | `conscience` |
| 8 | 再次尾部剥离 | `_strip_suffixes_from_end()`：二次清理残留后缀 | — | — |
| 9 | 最终校验 | `_is_invalid()`：再次检查占位值 | `iec` | `""` |

#### 乱序伦理前缀列表

| 前缀 | 说明 |
|------|------|
| `the ethics committee of ` | `the ethics committee of saint francis university` → `saint francis university` |
| `institutional ethics committee ` | `institutional ethics committee sehgal nursing home` → `sehgal nursing home` |
| `human research ethics committee ` | — |

#### 伦理后缀列表（按长度降序）

| 后缀 | 示例 |
|------|------|
| `institutional ethics committee` | `shanghai pulmonary hospital institutional ethics committee` → `shanghai pulmonary hospital` |
| `independent ethics committee` | `conscience independent ethics committee` → `conscience` |
| `biomedical research ethics committee` | — |
| `institutional review board` | — |
| `ethics review board` | `optimum clinical research inc ethics review board` → `optimum clinical research inc` |
| `ethics committee` | `sangini hospital ethics committee` → `sangini hospital` |
| `ethic committee` | — |
| `review board` | — |
| `independent ethics` | — |
| ` irb` | `advarra irb` → `advarra` |
| ` iec` | — |

#### 端到端示例

| 输入 | 输出 |
|------|------|
| `sangini hospital ethics committee` | `sangini hospital` |
| `conscience independent ethics committee` | `conscience` |
| `institutional ethics committee sehgal nursing home` | `sehgal nursing home` |
| `optimum clinical research inc ethics review board` | `optimum clinical research inc` |
| `advarra irb` | `advarra` |
| `na` | `""` |
| `iec` | `""` |

---

### 4.4 无语言清洗（Worker 7_none_lang_cleansing）

调用 `apps/ethic/utils/name_none_lang.py` 的 `clean_none_lang_name()`。

**清洗逻辑**：直接返回空字符串 `""`，不保留原始文本。

| 输入 | 输出 |
|------|------|
| `N/A` | `""` |
| `---` | `""` |
| `None` | `""` |
| 任意值 | `""` |

---

## 阶段五：分组合并（Worker 8_group_merge）

按 `clean_name` 分组，将同一 `clean_name` 的多条记录合并为一条标准伦理委员会记录。

- **分组键**：`clean_name`（非空）
- **别名收集**：同一 `clean_name` 下的不同原始 `name` 写入 `aliases` 字段
- **输出**：生成标准伦理委员会记录表

---

## 阶段六：匹配关联

### Worker 9_match_institution

- **目标**：匹配关联标准机构（跨库操作 institution 数据库）
- **依赖**：阶段五的分组结果

### Worker 10_match_ethic

- **目标**：匹配关联标准伦理委员会
- **依赖**：阶段五的分组结果

---

## 依赖关系总览

```
Worker 1_cde ──────────┐
                       ├──→ Worker 3_normalize_name ──→ Worker 4_cn_eng_mixed_cleansing ──┐
Worker 2_chictr ───────┘                              Worker 5_cn_pure_cleansing ────────┤
                                                      Worker 6_eng_pure_cleansing ───────┤
                                                      Worker 7_none_lang_cleansing ──────┤
                                                                                          ▼
                                                                   Worker 8_group_merge
                                                                          │
                                                          ┌───────────────┴───────────────┐
                                                          ▼                               ▼
                                                   Worker 9_match_institution    Worker 10_match_ethic
```
