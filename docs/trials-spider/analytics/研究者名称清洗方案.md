# 研究者名称清洗方案

## 整体流程

研究者名称清洗分为 4 个阶段：**采集 → 规范化 → 分类 → 按类别清洗**。

```
┌─────────────┐     ┌──────────────┐     ┌──────────┐     ┌───────────────────┐
│  阶段一：采集  │ ──► │ 阶段二：规范化 │ ──► │ 阶段三：分类 │ ──► │ 阶段四：按类别清洗  │
│  Worker 1~4  │     │  Worker 5    │     │  Worker 5 │     │  Worker 6~9      │
└─────────────┘     └──────────────┘     └──────────┘     └───────────────────┘
```

各阶段之间的依赖关系：

| 上游阶段 | 下游阶段 | 依赖说明 |
|---------|---------|---------|
| 阶段一（采集） | 阶段二（规范化） | 阶段二读取 `name` / `clean_name` 字段 |
| 阶段二（规范化） | 阶段三（分类） | 分类基于规范化后的 `clean_name` |
| 阶段三（分类） | 阶段四（按类别清洗） | `category` 决定走哪条清洗路径 |

---

## 阶段一：采集

**Worker**：1_standard、2_cde_trial、3_ctr、4_institution_name

从 CDE Trial、ChiCTR 等数据源采集研究者名称，写入 `trials_investigator_project` 表的 `name` 字段。Worker 4_institution_name 同步更新 `institution_name` 和 `institution_clean_name` 字段。

| Worker | 数据源 | 写入字段 |
|-------|-------|---------|
| 1_standard | 标准数据源 | `name` |
| 2_cde_trial | CDE 试验 | `name` |
| 3_ctr | ChiCTR | `name` |
| 4_institution_name | 多源 | `name`、`institution_name`、`institution_clean_name` |

---

## 阶段二：规范化

**Worker**：5_normalize_name
**调用函数**：`utils/name_normalize.py` → `normalize_name_row()`

### 步骤

| # | 步骤 | 说明 | 输入示例 | 输出示例 |
|---|------|------|---------|---------|
| 1 | 解析源文本 | 优先使用已有 `clean_name`，为空则回退为 `name` | `clean_name="张三"` | `"张三"` |
| 2 | 基础规范化 | 调用 `common/name_normalize.py` 的 `normalize_name()`，详见下方子步骤 | `"臺北張三（PI）"` | `"台北张三"` |
| 3 | 语言分类 | 对规范化后的 `clean_name` 调用 `common/name_classify.py` 的 `classify_name()` | `"张三"` | `"cn_pure"` |

### 步骤 2 详细：`normalize_name()` 子步骤

| # | 子步骤 | 说明 | 输入示例 | 输出示例 |
|---|-------|------|---------|---------|
| 2.1 | 繁转简 | 繁体中文 → 简体中文 | `"臺北"` | `"台北"` |
| 2.2 | 全角转半角 | 全角字母/数字/符号 → 半角 | `"Ｄｒ"` | `"Dr"` |
| 2.3 | 专用符号替换 | `○→〇`、`'→'`、去左右引号、`ⅰ→I` | `"张○"` | `"张〇"` |
| 2.4 | 小写 | 所有字母转小写 | `"Dr"` | `"dr"` |
| 2.5 | 拉丁脱敏 | 变音符号归一化（ü→u、ç→c、á→a） | `"Müller"` | `"muller"` |
| 2.6 | 符号替换空格 | 非字母数字的标点符号替换为空格 | `"张三（PI）"` | `"张三 pi "` |
| 2.7 | 合并空白 | 连续空白折叠为单个空格，去除首尾空白 | `"张三  pi "` | `"张三 pi"` |
| 2.8 | 去噪声词 | 调用 `remove_trial_institution_terms()` 移除常见噪声词（导师、博士、教授等） | `"张三导师"` | `"张三"` |

### 步骤 3 详细：`classify_name()` 分类规则

| 优先级 | 条件 | 分类结果 | 示例 |
|-------|------|---------|------|
| 1 | 空名称或仅空白 | `none_lang` | `""`、`"   "` |
| 2 | 同时含中文与英文 | `cn_eng_mixed` | `"张三 PI"`、`"ABC123"` |
| 3 | 仅含中文，且去首尾空白后仅含汉字及「〇」 | `cn_pure` | `"张三"`、`"第三〇二"` |
| 4 | 仅含中文，但含数字/标点/括号等 | `cn_eng_mixed` | `"张三（主任）"`、`"3号"` |
| 5 | 仅含英文，且去首尾空白后仅含字母、空白与 `.` | `eng_pure` | `"John Smith"`、`"Pfizer Inc."` |
| 6 | 仅含英文，但含数字/其他标点 | `cn_eng_mixed` | `"Smith123"` |
| 7 | 既无中文也无英文 | `none_lang` | `"---"`、`"123"` |

---

## 阶段三：分类

分类在阶段二的步骤 3 中完成，`category` 字段写入 `trials_investigator_project` 表。后续阶段四根据 `category` 路由到不同 Worker。

```
                    ┌── cn_pure ──────► Worker 7_cn_pure_cleansing
                    │
classify_name() ────├── cn_eng_mixed ──► Worker 6_cn_eng_mixed_cleansing
                    │
                    ├── eng_pure ─────► Worker 8_eng_pure_cleansing
                    │
                    └── none_lang ────► Worker 9_none_lang_cleansing
```

---

## 阶段四：按类别清洗

### 4.1 纯中文清洗

**Worker**：7_cn_pure_cleansing
**调用函数**：`utils/name_cn_pure.py` → `clean_cn_pure_name()`

#### 清洗步骤

| # | 步骤 | 函数 | 说明 | 输入示例 | 输出示例 |
|---|------|------|------|---------|---------|
| 1 | 基础归一 | `_normalize_base()` | 繁转简→全角转半角→中文括号半角化→`·`/`•`/`.`→空格→特殊符号替换空格→合并空白 | `"張三（主任）"` | `"张三(主任)"` |
| 2 | 无效占位检测 | `_is_invalid_name()` | 检测"无"、"暂无"、"未知"、"不详"、"无研究者"等占位值 | `"无"` | → 返回 `""` |
| 3 | 去括号说明 | `_remove_bracket_content()` | 删除 `()`/`[]` 及其中内容 | `"张三(主要研究者)"` | `"张三"` |
| 4 | 多人分隔取首个 | `_take_first_by_separator()` | 按 `/` `\` `;` `,` `，` `；` `、` `&` `\|` `?` `？` 分隔，取第一段 | `"张三/李四"` | `"张三"` |
| 5 | 连接词拆分取左 | `_take_first_by_connector()` | 匹配 `^(.{2,4})[和及与](.{2,4})$` 模式，两侧各 ≥2 字时取左侧 | `"张三和李四"` | `"张三"` |
| 6 | 去学历职称描述 | `_strip_descriptors()` | 删除学历（博士/硕士/学士等）、职称（教授/主任/研究员等）、专业（药理学/内科学等）、机构词 | `"张三主任医师"` | `"张三"` |
| 7 | 只保留汉字和空白 | `_keep_cjk_and_space()` | 移除非 CJK 字符（保留空格） | `"张三pi"` | `"张三"` |
| 8 | 空格姓名解析 | `_resolve_space_separated_name()` | 空格可能是名内空格或多人分隔：全为单字→合并；单字+二字总长≤3→合并；否则取第一段 | `"张 三"` | `"张三"` |
| 9 | 最终校验 | `_finalize_cn_name()` | 无效占位→空；疑似机构名→空；去职称后仅剩单字→空 | `"教授张"` | `""` |

#### 额外步骤：多人名拆分（步骤 4）

**调用函数**：`split_cn_pure_name()`

在步骤 3 规范化之后，按分隔符轮次拆分 `clean_name`，每段再经 `clean_cn_pure_name()` 规范化后 upsert 为独立记录。

| 轮次 | 分隔符 | 别名 | 说明 |
|------|-------|------|------|
| 1 | `/` | `／` | 斜杠 |
| 2 | `;` | `；` | 分号 |
| 3 | `&` | `＆` | 与符 |
| 4 | `、` | `、` | 顿号 |
| 5 | ` ` | ` ` | 空格 |
| 6 | `\` | `＼` | 反斜杠 |

示例：`"张三/李四"` → `["张三", "李四"]`

#### 额外步骤：杂符号清除（步骤 5）

**调用函数**：`strip_cn_pure_name()`

在步骤 3 结果基础上再次归一并去描述词，清除问号、引号、带圈数字等残留杂符号。

| 输入示例 | 输出示例 |
|---------|---------|
| `"张三？"` | `"张三"` |
| `"李四："` | `"李四"` |
| `"王五①"` | `"王五"` |

#### 完整示例

| 输入 | 输出 | 说明 |
|------|------|------|
| `"张三(主要研究者)"` | `"张三"` | 去括号说明 |
| `"李四/王五"` | `"李四"` | 多人分隔取首个 |
| `"赵六和李七"` | `"赵六"` | 连接词拆分 |
| `"周八主任医师"` | `"周八"` | 去职称 |
| `"博士张三"` | `"张三"` | 去学位前缀 |
| `"张 三"` | `"张三"` | 名内空格合并 |
| `"无"` | `""` | 无效占位 |
| `"北京协和医院"` | `""` | 疑似机构名 |
| `"教授张"` | `""` | 去职称后仅剩单字 |

---

### 4.2 中英混合清洗

**Worker**：6_cn_eng_mixed_cleansing
**调用函数**：`utils/name_cn_eng_mixed.py` → `clean_cn_eng_mixed_name()`

#### 路由逻辑

```
clean_cn_eng_mixed_name(text)
        │
        ▼
  _normalize_base()
        │
        ▼
   _has_cjk()?
    ┌────┴────┐
   Yes       No
    │         │
    ▼         ▼
_clean_cn_name()   _clean_en_name()
```

#### 中文路径：`_clean_cn_name()`

处理含 CJK 汉字的中英混合文本。

| # | 步骤 | 函数 | 说明 | 输入示例 | 输出示例 |
|---|------|------|------|---------|---------|
| 1 | 基础归一 | `_normalize_base()` | 全角转半角→小写→中文括号半角化→标点替换空格→合并空白 | `"Ｄｒ．张三；李四"` | `"dr 张三 李四"` |
| 2 | 括号中文名抽取 | `_extract_bracketed_chinese_when_needed()` | 英文在前且中文名在括号中时，优先取括号内中文名（去描述词后） | `"john smith (张三 博士)"` | `"张三"` |
| 3 | 去括号说明 | `_remove_bracket_content()` | 删除 `()`/`[]` 及其中内容 | `"张三(主要研究者)"` | `"张三"` |
| 4 | 去英文和数字 | `_remove_ascii_and_digits()` | 删除拉丁字母段和数字段（中文路径中英文多为噪声） | `"张三 pi123"` | `"张三"` |
| 5 | 去描述词（子串级） | `_strip_descriptive_terms()` | 先调 `remove_trial_institution_terms()` 去机构词，再按 `_DESCRIPTOR_MARKERS` 删除学历/角色描述 | `"张三博士研究生"` | `"张三"` |
| 6 | 去描述词（分段级） | `_drop_descriptor_segments()` | 按空格分段删除仍残留的描述词片段 | `"张三 博士 李四"` | `"张三 李四"` |
| 7 | 只保留汉字和空白 | `_keep_cjk_and_space()` | 移除非 CJK 字符（保留空格） | `"张三·pi"` | `"张三"` |
| 8 | 取第一个中文姓名 | `_take_first_cn_name()` | 多人名取第一个；单字间空格可合并；原文含英文时拼接全部 CJK 片段 | `"张三 李四"` | `"张三"` |

#### 英文路径：`_clean_en_name()`

处理不含 CJK 汉字的纯英文文本（落入 `cn_eng_mixed` 分类的英文部分）。

| # | 步骤 | 说明 | 输入示例 | 输出示例 |
|---|------|------|---------|---------|
| 1 | 去括号说明 | 删除 `()`/`[]` 及其中内容 | `"john smith (pi)"` | `"john smith"` |
| 2 | 去数字 | 删除阿拉伯数字 | `"john smith 123"` | `"john smith"` |
| 3 | 去英文头衔/学位 | 剔除 `dr`/`prof`/`phd`/`md`/`mbbs` 等 | `"dr john smith phd"` | `"john smith"` |
| 4 | 去角色/噪声词 | 剔除 `investigator`/`novartis`/`pharma` 等 | `"novartis pharmaceuticals"` | `""` |

#### 完整示例

| 输入 | 输出 | 路径 | 说明 |
|------|------|------|------|
| `"John Smith (张三)"` | `"张三"` | 中文 | 括号中文名优先 |
| `"张三(主要研究者)"` | `"张三"` | 中文 | 去括号说明 |
| `"李四 PI 硕士研究生"` | `"李四"` | 中文 | 去英文噪声+去描述词 |
| `"王五 赵六 博士"` | `"王五"` | 中文 | 多人名取第一个 |
| `"dr jane doe phd"` | `"jane doe"` | 英文 | 去头衔学位 |
| `None` | `""` | — | 空值保护 |

---

### 4.3 纯英文清洗

**Worker**：8_eng_pure_cleansing
**调用函数**：`utils/name_eng_pure.py` → `clean_eng_pure_name()`

#### 清洗步骤

| # | 步骤 | 函数 | 说明 | 输入示例 | 输出示例 |
|---|------|------|------|---------|---------|
| 1 | 基础归一 | `_normalize_base()` | 全角转半角→小写→中文括号半角化→标点替换空格→合并空白 | `"Dr. John Smith"` | `"dr john smith"` |
| 2 | 机构名检测 | `_is_institution_only_name()` | 整段为机构名时返回空串（匹配 `medical center`/`university`/`hospital` 等模式）；若剥离机构短语后仍剩 ≥2 个非机构词则保留 | `"sheba medical center"` | → 返回 `""` |
| 3 | 去括号说明 | `_remove_bracket_content()` | 删除 `()`/`[]` 及其中内容 | `"john smith (pi)"` | `"john smith"` |
| 4 | 去数字 | `_remove_digits()` | 删除阿拉伯数字 | `"john smith 123"` | `"john smith"` |
| 5 | 去英文头衔/学位 | `_filter_words(drop=_TITLE_WORDS)` | 剔除 `dr`/`prof`/`phd`/`md`/`mbbs`/`mr`/`mrs`/`ms` 等 | `"dr john smith phd"` | `"john smith"` |
| 6 | 去角色/噪声词 | `_filter_words(drop=_ROLE_NOISE_WORDS)` | 剔除 `investigator`/`novartis`/`pharma`/`research`/`clinical` 等 | `"novartis pharmaceuticals"` | `""` |
| 7 | 剥离机构尾部短语 | `_strip_institution_tail()` | 按长优先剥离 `university medical center`/`medical center`/`general hospital` 等尾部短语 | `"smo sarah cannon research inst"` | `"smo sarah cannon"` |
| 8 | 再次去角色噪声 | `_filter_words(drop=_ROLE_NOISE_WORDS)` | 剥离机构短语后可能暴露新的噪声词 | `"smo sarah cannon"` | `"sarah cannon"` |
| 9 | 去尾部机构词 | `_strip_trailing_institution_words()` | 剔除尾部连续的纯机构单词（`center`/`hospital`/`research`/`medical` 等） | `"sarah cannon research"` | `"sarah cannon"` |
| 10 | 占位值检测 | `_is_placeholder()` | `na`/`n a`/`n/a`/`none`/`null`/`tbd`/`tba`/`unknown`/`anon`/`anonymous`/`investigator` → 空串 | `"na"` | → 返回 `""` |
| 11 | 再次机构名检测 | `_is_institution_only_name()` | 清洗后可能暴露为纯机构名 | — | — |

#### 完整示例

| 输入 | 输出 | 说明 |
|------|------|------|
| `"dr john smith phd"` | `"john smith"` | 去头衔学位 |
| `"professor anna lee"` | `"anna lee"` | 去头衔 |
| `"dani castillo md"` | `"dani castillo"` | 去学位后缀 |
| `"dr anon"` | `""` | 占位值 |
| `"na"` / `"n a"` | `""` | 占位值 |
| `"novartis pharmaceuticals"` | `""` | 申办方噪声 |
| `"investigator"` | `""` | 角色噪声 |
| `"smo sarah cannon research inst"` | `"sarah cannon"` | 剥离机构尾部 |
| `"sheba medical center"` | `""` | 纯机构名 |
| `"alexander spira"` | `"alexander spira"` | 有效姓名保持不变 |
| `None` | `""` | 空值保护 |

---

### 4.4 无语言清洗

**Worker**：9_none_lang_cleansing
**调用函数**：`utils/name_none_lang.py` → `clean_none_lang_name()`

| # | 步骤 | 说明 | 输入示例 | 输出示例 |
|---|------|------|---------|---------|
| 1 | 直接返回空串 | 无语言记录不保留原始文本，统一写为空字符串 | 任意输入 | `""` |

---

## 数据流向总览

```
trials_investigator_project
│
├── name               ← 阶段一：采集写入
├── clean_name         ← 阶段二：规范化写入 → 阶段四：按类别清洗覆写
├── category           ← 阶段二/三：分类写入（阶段四可能修正为 none_lang）
├── institution_name        ← Worker 4 同步
└── institution_clean_name  ← Worker 4 同步
```

## 关键源文件索引

| 文件 | 职责 |
|------|------|
| `utils/name_normalize.py` | 阶段二入口，解析源文本 + 调用规范化 + 分类 |
| `common/name_normalize.py` | 基础规范化（繁简/全半角/符号/脱敏/去噪声词） |
| `common/name_classify.py` | 语言分类（cn_pure / eng_pure / cn_eng_mixed / none_lang） |
| `utils/name.py` | `remove_trial_institution_terms()` 噪声词移除 |
| `utils/name_cn_pure.py` | 纯中文清洗（步骤 3 规范化 / 步骤 4 拆分 / 步骤 5 杂符号清除） |
| `utils/name_cn_eng_mixed.py` | 中英混合清洗（中文路径 / 英文路径） |
| `utils/name_eng_pure.py` | 纯英文清洗（去头衔/学位/机构/噪声/占位） |
| `utils/name_none_lang.py` | 无语言清洗（返回空串） |
