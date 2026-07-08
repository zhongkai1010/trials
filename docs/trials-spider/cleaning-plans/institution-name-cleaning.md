# 机构名称清洗方案

## 整体流程

机构名称清洗分为 **4 个阶段**，各阶段严格按顺序执行，后续阶段依赖前序阶段的输出：

```
采集 → 规范化 → 分类 → 按类别清洗
 ①       ②        ③         ④
```

| 阶段 | Worker | 输入字段 | 输出字段 | 依赖 |
|------|--------|---------|---------|------|
| 一、采集 | 1_standard / 2_cde_trial / 3_ctr | — | `name` | 无 |
| 二、规范化 | 4_normalize_name | `name` | `clean_name` | 阶段一 |
| 三、分类 | 9_classify | `clean_name` | `category` | 阶段二 |
| 四、按类别清洗 | 5~8 号 Worker | `clean_name` + `category` | `clean_name`（覆写） | 阶段三 |

---

## 阶段一：采集

**Worker**：`1_standard`、`2_cde_trial`、`3_ctr`

从 CDE Trial、ChiCTR、CFDI 等数据源采集机构名称，写入 `trials_institution_name` 表的 `name` 字段。

> 本阶段为数据入口，不涉及清洗逻辑。

---

## 阶段二：规范化

**Worker**：`4_normalize_name`
**调用函数**：`common/name_normalize.py` → `normalize_name()`
**输入**：`name` → **输出**：`clean_name`

### 步骤

| 序号 | 步骤 | 说明 | 输入示例 | 输出示例 |
|------|------|------|---------|---------|
| 1 | 繁体转简体 | 将繁体中文字符转为简体 | `臺北協和醫院` | `台北协和医院` |
| 2 | 全角转半角 | 全角字母/数字转为半角 | `ＡＢＣ１２３` | `ABC123` |
| 3 | 专用符号替换 | 右单引号→标准撇号；左右双引号删除；罗马数字Ⅰ替换；○→〇 | `Ⅰ类"试验"` | `I类试验` |
| 4 | 转小写 | 统一为小写 | `ABC Hospital` | `abc hospital` |
| 5 | 拉丁变音脱敏 | 去除变音符号：ü→u、ç→c、á→a | `universität` | `universitat` |
| 6 | 符号替换为空格 | 标点符号替换为空格 | `北京,协和.医院` | `北京 协和 医院` |
| 7 | 合并空白 | 多个空白字符合并为一个 | `北京  协和   医院` | `北京 协和 医院` |

---

## 阶段三：分类

**Worker**：`9_classify`
**调用函数**：`common/name_classify.py` → `classify_name()`
**输入**：`clean_name` → **输出**：`category`

### 分类规则（按优先级从高到低）

| 优先级 | 条件 | 分类结果 | 示例 |
|--------|------|---------|------|
| 1 | 空名称 | `none_lang` | `""` |
| 2 | 同时含中文与英文 | `cn_eng_mixed` | `"北京abc医院"` |
| 3a | 仅含中文，去空白后仅汉字及「〇」 | `cn_pure` | `"北京协和医院"` |
| 3b | 仅含中文，含数字/标点/括号 | `cn_eng_mixed` | `"北京协和(分院)"` |
| 4a | 仅含英文，去空白后仅字母/空白/句点 | `eng_pure` | `"abc hospital"` |
| 4b | 仅含英文，含数字/其他标点 | `cn_eng_mixed` | `"hospital no.1"` |
| 5 | 既无中文也无英文 | `none_lang` | `"1234"` |

---

## 阶段四：按类别清洗

根据 `category` 字段路由到不同的清洗 Worker，清洗结果覆写 `clean_name` 字段。

### 4.1 纯中文清洗

**Worker**：`6_cn_pure_cleansing`
**调用函数**：`utils/name_cn_pure.py` → `clean_cn_pure_name()`
**适用分类**：`cn_pure`

| 序号 | 步骤 | 说明 | 输入示例 | 输出示例 |
|------|------|------|---------|---------|
| 1 | 移除所有空白 | 删除名称中的所有空白字符 | `北京 协和 医院` | `北京协和医院` |
| 2 | ○→〇 | 圈字符替换为汉字〇 | `二○二医院` | `二〇二医院` |
| 3 | 临床试验中心截断 | 截断「临床试验中心」及其后内容 | `北京协和医院药物临床试验中心` | `北京协和医院` |
| 4 | 按最后一次「中心」截断 | 截断最后一个「中心」之后的内容；含括号时跳过；「中心」后紧跟「医院/人民医院/中央医院/附属医院」时不截断 | `某某医疗中心门诊部` | `某某医疗中心` |
| 5 | 按「医院」截断 | 截断「医院」之后的内容；含「中心」或括号时跳过 | `上海市第一人民医院分院` | `上海市第一人民医院` |
| 6 | 按第一个括号截断 | 括号内文本 ≥ 3 字符时截断括号及后续；< 3 字符保留 | `三亚中心医院(海南省第三人民医院)` | `三亚中心医院` |
| 7 | 再次按「医院」截断 | 清理括号处理后可能残留的尾缀 | `北京协和医院东院区` | `北京协和医院` |
| 8 | 去除重复医院尾缀 | 去除重复出现的「医院」尾缀 | `华中科技大学同济医学院附属协和医院协和医院` | `华中科技大学同济医学院附属协和医院` |

> **步骤依赖**：步骤 4 与步骤 5 互斥跳过（含括号/中心时步骤 5 不执行）；步骤 6 的输出可能产生新的尾缀，由步骤 7 清理；步骤 8 处理步骤 7 之后仍残留的重复。

---

### 4.2 中英混合清洗

**Worker**：`5_cn_eng_mixed_cleansing`
**调用函数**：`utils/name_cn_eng_mixed.py` → `clean_cn_eng_mixed_name()`
**适用分类**：`cn_eng_mixed`

根据名称是否含汉字，路由到两条子路径：

#### 路径 A：含汉字

**调用函数**：`utils/name_cn_eng_mixed_cn.py`

| 序号 | 步骤 | 说明 | 输入示例 | 输出示例 |
|------|------|------|---------|---------|
| 1 | 修复断裂中文关键词 | 合并被空白打断的中文词 | `医 院` | `医院` |
| 2 | 去掉末尾括号说明 | 删除末尾的括号及其内容 | `北京协和(分院)` | `北京协和` |
| 3 | 按空格取含医院/中心的片段 | 选取包含「医院」或「中心」的空格分段 | `北京 协和医院 东院` | `协和医院` |
| 4 | 截断第一个「医院」之后 | 保留到第一个「医院」为止 | `贵州省人民医院东院` | `贵州省人民医院` |
| 5 | 再次去掉末尾括号说明 | 清理步骤 4 后可能残留的括号 | `某某医院(东院)` | `某某医院` |
| 6 | 去掉孤立右括号 | 删除无匹配左括号的右括号 | `山西省中医院）` | `山西省中医院` |
| 7 | 去掉孤立左括号 | 删除无匹配右括号的左括号及其后内容 | `河北省精神卫生中心(河北省第六人民医院` | `河北省精神卫生中心` |
| 8 | em dash→一 | 将破折号替换为汉字「一」 | `蚌埠医学院第—附属医院` | `蚌埠医学院第一附属医院` |
| 9 | 连续2位及以上数字→中文 | 将连续数字转为中文数字 | `307医院` | `三〇七医院` |
| 10 | 连续2个及以上o→〇 | 将连续小写 o 转为〇 | `第九oo医院` | `第九〇〇医院` |
| 11 | 孤立数字→中文 | 将单个数字转为中文 | `第7医学中心` | `第七医学中心` |
| 12 | 孤立o/ο→〇 | 将单个 o 或希腊 ο 转为〇 | `第三o二医院` | `第三〇二医院` |
| 13 | 仅含o时全部→〇 | 名称中仅含 o 字符时全部替换 | `第o医院` | `第〇医院` |
| 14 | cdc→疾病预防控制中心 | 展开缩写 | `永福县cdc` | `永福县疾病预防控制中心` |
| 15 | 去掉起始连续拉丁字母前缀 | 删除开头的连续英文字母 | `hospital马偕纪念医院` | `马偕纪念医院` |
| 16 | 仅含i时按i截断 | 以 i 为截断点 | `中南大学湘雅三院i期临床研究室` | `中南大学湘雅三院` |

#### 路径 B：无汉字

**调用函数**：`utils/name_cn_eng_mixed_en.py`

| 序号 | 步骤 | 说明 | 输入示例 | 输出示例 |
|------|------|------|---------|---------|
| 1 | 规范化 | 调用 normalize_name 统一大小写/符号/重音 | `UNIVERSITÄT` | `universitat` |
| 2 | 归一英文特殊符号 | β→ss、′→空格等 | `β-hospital` | `ss-hospital` |
| 3 | 去掉开头括号内缩写 | 删除开头的括号缩写 | `(nsabp) abington memorial hospital` | `abington memorial hospital` |
| 4 | 去掉全文外层括号 | 整个名称被括号包裹时去除 | `(hospital de txagorritxu)` | `hospital de txagorritxu` |
| 5 | 去掉末尾孤立右括号 | 删除无匹配的右括号 | `abc hospital)` | `abc hospital` |
| 6 | 左括号未闭合时截断 | 左括号无匹配时截断左括号及后续 | `abc (hospital` | `abc` |
| 7 | 去掉末尾括号说明 | 删除末尾括号缩写/说明 | `centre hospitalier (chum)` | `centre hospitalier` |
| 8 | 去掉中间短括号缩写 | 删除中间的短括号缩写 | `istituto europeo (ieo) emato` | `istituto europeo emato` |
| 9 | 去掉 dba/formerly 尾部 | 删除 dba/formerly 等及后续 | `abc hospital formerly known as old` | `abc hospital` |
| 10 | 去掉科室/病区尾部 | 删除 department of/ward 等及后续 | `asan medical center department of endocrinology` | `asan medical center` |
| 11 | 去掉 campus 尾部 | 删除 campus 及后续 | `abc hospital campus north` | `abc hospital` |
| 12 | 去掉法人后缀 | 删除 inc/ltd/corp 等后缀 | `columbus oncology inc` | `columbus oncology` |
| 13 | 按核心机构关键词截断 | 按 hospital/medical center 等关键词截断 | `kaiser permanente medical center sacramento` | `kaiser permanente medical center` |
| 14 | 去掉编号噪声 | 清理残留的编号信息 | `hospital no. 3` | `hospital` |
| 15 | 再次去掉法人后缀 | 清理截断后可能新出现的法人后缀 | `abc medical center inc` | `abc medical center` |
| 16 | 收尾清理 | 去除首尾空白、多余标点 | ` abc hospital ` | `abc hospital` |

---

### 4.3 纯英文清洗

**Worker**：`7_eng_pure_cleansing`
**调用函数**：`utils/name_eng_pure.py` → `clean_eng_pure_name()`
**适用分类**：`eng_pure`

| 序号 | 步骤 | 说明 | 输入示例 | 输出示例 |
|------|------|------|---------|---------|
| 1 | 去除首尾空白 | strip | ` abc hospital ` | `abc hospital` |
| 2 | 统一英文标点和空白 | 逗号/分号→空格，句末句点删除，多余空白合并 | `abc, hospital; clinic.` | `abc hospital clinic` |
| 3 | 去除完整名称连续重复 | 名称中重复的完整段去除 | `hospital xxx hospital xxx` | `hospital xxx` |
| 4 | 去除 dba/formerly/fka 尾部 | 删除 dba/formerly/fka 及后续 | `abc hospital dba xyz` | `abc hospital` |
| 5 | 去除科室/病区/研究点尾部 | 删除 department/ward/site 等及后续 | `asan medical center department of endocrinology` | `asan medical center` |
| 6 | 去除末尾括号备注 | 删除末尾括号内容 | `pku hospital (pumch)` | `pku hospital` |
| 7 | 按 hospital 截断 | 截断 hospital 之后的内容；National 开头不截；hospital 后紧跟 of/de 等不截 | `pku hospital outpatient` | `pku hospital` |
| 8 | 按 medical center 截断 | 截断 medical center 之后的内容 | `UCSF Medical Center Department` | `UCSF Medical Center` |
| 9 | 处理 inc 结尾 | 清理 inc 后缀 | `abc hospital inc` | `abc hospital` |
| 10 | 去除法人后缀 | 删除 inc/ltd/corp 等后缀 | `amcr institute inc` | `amcr institute` |

---

### 4.4 无语言清洗

**Worker**：`8_none_lang_cleansing`
**调用函数**：`utils/name_none_lang.py` → `clean_none_lang_name()`
**适用分类**：`none_lang`

| 序号 | 步骤 | 说明 | 输入示例 | 输出示例 |
|------|------|------|---------|---------|
| 1 | 返回空字符串 | 直接返回空字符串，便于后续按空名重算分类或人工处理 | `1234` | `""` |

---

## 步骤依赖关系总览

```
阶段一（采集）
  │
  ▼ name
阶段二（规范化）
  │  步骤1→2→3→4→5→6→7（严格顺序，每步依赖前步输出）
  ▼ clean_name
阶段三（分类）
  │  依赖 clean_name，按优先级匹配分类规则
  ▼ category
阶段四（按类别清洗）
  ├─ cn_pure      → 步骤1→2→3→4→5→6→7→8（步骤4/5互斥跳过；步骤7依赖步骤6；步骤8依赖步骤7）
  ├─ cn_eng_mixed
  │   ├─ 含汉字 → 步骤1→2→…→16（步骤5依赖步骤4；步骤6/7依赖步骤5）
  │   └─ 无汉字 → 步骤1→2→…→16（步骤15依赖步骤13截断后可能新出现的法人后缀）
  ├─ eng_pure     → 步骤1→2→…→10（步骤7/8依赖步骤6清理括号；步骤10依赖步骤9）
  └─ none_lang    → 直接返回空字符串
```
