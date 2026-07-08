# 机构相似度匹配方案

## 一、方案背景

当前 `trials-spider` 中已经存在机构标准化相关数据表和 Worker：

- `trials_institution`：机构基础表，存放标准机构主体信息，`aliases` 字段保存多个别名。
- `trials_institution_project`：所有机构项目表，`clean_name` 字段已经经过机构名称清洗。
- `trials_institution_similarity`：相似度候选结果表，用于承接自动计算出的候选匹配。
- `apps/institution/workers/12_cn_similarity`：负责计算中文机构相似度并写入候选结果。
- `apps/institution/workers/13_cn_similarity_apply`：负责读取高可信相似度结果并回写标准机构字段。
- `apps/institution/utils/similarity.py`：负责相似度计算、名称降噪、省市分桶和惩罚规则。

目标是将 `trials_institution_project.clean_name` 与 `trials_institution.aliases` 中的别名进行相似度计算，判断是否属于同一个机构，并结合省份规则、惩罚机制和自动落库阈值，降低误匹配风险。

## 二、总体方案

建议保留现有 `12_cn_similarity -> 13_cn_similarity_apply` 双 Worker 流程，但升级 `similarity.py` 的职责，使其成为“标准别名索引 + 地区候选池 + 统一评分规则 + 评分解释”的核心模块。

整体流程如下：

1. 从 `trials_institution` 读取标准机构，展开 `clean_name`、`name`、`aliases`，构建标准别名候选池。
2. 从 `trials_institution_project` 读取 `category=cn_pure`、`is_manual=0`、`clean_name` 非空的候选机构。
3. 按 `clean_name + province + city + district` 分组，避免同一名称重复计算。
4. 先按省市规则缩小候选池，再执行相似度计算。
5. 对基础相似度应用数字、前缀、机构类型、长度、省市一致性等调整规则。
6. 写入 `trials_institution_similarity`，保留 topN 候选和评分解释。
7. `13_cn_similarity_apply` 只自动落库高可信结果；中低可信结果保留给人工复核。

## 三、现有问题

### 1. 别名映射可能被覆盖

当前 `build_cn_similarity_standard_indexes` 使用 `match_name -> 标准机构信息` 的字典结构。如果多个标准机构拥有相同别名，后写入的记录会覆盖前一条记录。

风险示例：

- “人民医院”
- “中心医院”
- “妇幼保健院”
- “第一医院”

这些别名可能在不同省市存在多个机构，不能简单映射到唯一机构。

### 2. 省市分桶粒度不够稳定

当前分桶主要使用 `(省, 市)`。如果项目表有省但市为空，或者标准机构市为空，会产生空桶并回退全量。

这会导致计算阶段出现大量跨省高分候选，后续再依赖 apply 阶段过滤，性能和准确性都不理想。

### 3. 名称降噪规则过于粗糙

当前 `denoise_cn_institution_text` 会删除 `"院"`、`"市"`、`"区"`、`"保健院"`、`"学院"` 等关键词。

这些词有些是有效机构类型，不建议简单全局删除。例如“学院”“保健院”本身可能决定机构性质，直接删除可能提高误匹配概率。

### 4. 按记录行计算存在重复

`trials_institution_project` 中同一个 `clean_name` 可能对应多条项目记录。当前按分页行处理会重复计算相同名称，浪费性能。

### 5. 只保留最佳候选不利于审核

当前计算时只保留一个最佳目标。对于自动落库需要判断 `top1` 与 `top2` 的差距，否则两个候选分数接近时容易误合并。

## 四、标准别名索引设计

建议将 `trials_institution` 展开为标准别名实体，每个可匹配名称是一条候选记录。

字段建议：

| 字段 | 来源 | 说明 |
| --- | --- | --- |
| `uid` | `trials_institution.uid` | 标准机构唯一标识 |
| `institution_name` | `trials_institution.name` | 标准机构名称 |
| `standard_clean_name` | `trials_institution.clean_name` | 标准清洗名 |
| `alias_name` | `clean_name/name/aliases` 展开 | 实际参与相似度计算的名称 |
| `alias_type` | 计算字段 | `clean_name`、`name`、`alias` |
| `province` | 标准机构省份 | 地区规则使用 |
| `city` | 标准机构城市 | 地区规则使用 |
| `district` | 标准机构区县 | 地区规则使用 |

索引建议：

| 索引 | 结构 | 用途 |
| --- | --- | --- |
| 精确别名索引 | `alias_name -> list[entry]` | 判断唯一精确命中或歧义命中 |
| 省市桶 | `(province, city) -> list[entry]` | 高优先级候选池 |
| 省桶 | `province -> list[entry]` | 市缺失时的候选池 |
| 无地区桶 | `province为空 -> list[entry]` | 标准机构地区缺失时的补充候选 |
| 歧义别名集合 | `alias_name -> 多个 uid` | 阻止高风险自动落库 |

关键规则：

- 一个 `alias_name` 对应多个 `uid` 时，标记为 `is_ambiguous=1`。
- 歧义别名可以写入候选结果，但不允许自动落库。
- 精确别名唯一命中时，可视为高可信结果，但仍需检查省份冲突。

## 五、候选数据读取与分组

候选来源建议：

```sql
SELECT clean_name, province, city, district, category, COUNT(*) AS project_count
FROM trials_institution_project
WHERE category = 'cn_pure'
  AND is_manual = 0
  AND TRIM(COALESCE(clean_name, '')) != ''
GROUP BY clean_name, province, city, district, category;
```

分组目的：

- 同一 `clean_name` 不重复计算。
- 同一名称在不同省份可能指向不同标准机构，不能只按 `clean_name` 分组。
- 后续自动落库时仍按 `old_clean_name` 或 `old_clean_name + province/city` 回写，避免跨地区误更新。

如果当前 `bulk_update_cn_match_by_clean_name` 只按 `clean_name` 更新，建议后续增强为支持省市条件：

```text
old_clean_name
source_province
source_city
```

这样可以避免“同名不同省”的记录被一次性全部改掉。

## 六、候选池选择规则

建议替换当前简单的 `(省, 市)` 分桶为分层候选池：

1. 候选有省+市时，优先使用 `(省, 市)` 桶。
2. 如果省市桶为空，使用同省桶。
3. 合并标准机构省份为空的候选，但降低可信度。
4. 如果候选项目没有省份，才允许全量候选。
5. 全量候选只用于生成候选结果，不建议直接自动落库。

地区匹配等级建议：

| 等级 | 条件 | 自动落库建议 |
| --- | --- | --- |
| `same_city` | 省、市均一致 | 允许自动落库 |
| `same_province` | 省一致，市缺失或不同 | 允许但阈值提高 |
| `standard_region_missing` | 标准机构省份为空 | 进入候选，谨慎落库 |
| `source_region_missing` | 项目机构省份为空 | 进入候选，阈值提高 |
| `cross_province` | 双方省份非空且不同 | 默认不自动落库 |

## 七、相似度评分规则

基础分建议使用 rapidfuzz 组合分，而不是单一 `token_set_ratio`：

```text
raw_score = max(
  fuzz.ratio(query, alias),
  fuzz.partial_ratio(query, alias) * 0.95,
  fuzz.token_set_ratio(query, alias)
)
```

分数归一化为 `0.0 ~ 1.0` 后再应用调整规则。

### 1. 精确命中

如果 `source_clean_name == alias_name`：

- 唯一命中：`adjusted_score = 1.0`
- 歧义命中：写入候选，但 `is_ambiguous=1`，不自动落库

### 2. 数字一致性惩罚

继续保留当前数字规则：

- 双方都无数字：不惩罚。
- 双方都有数字且集合一致：不惩罚。
- 双方都有数字但集合不同：强惩罚，例如 `* 0.35`。
- 仅一侧有数字：中惩罚，例如 `* 0.60`。

适用场景：

- “第一附属医院” vs “第二附属医院”
- “301医院” vs “302医院”

### 3. 前缀一致性调整

保留前 2 字规则，但建议降低权重：

- 前 2 字相同：`+0.03`
- 前 2 字不同：`*0.90`

前缀规则对中文机构名称有效，但不能权重过大，否则会误导“北京/北大”等短前缀。

### 4. 长度一致性惩罚

新增长度惩罚，防止短别名误匹配长机构名。

建议规则：

```text
length_ratio = min(len(source), len(target)) / max(len(source), len(target))
```

- `length_ratio < 0.50`：`*0.75`
- `0.50 <= length_ratio < 0.70`：`*0.85`
- 其他：不惩罚

### 5. “中心/中”误匹配惩罚

保留当前规则：

- source 含“中心”
- target 不含“中心”
- target 仅含“中”

触发时乘 `0.85`。

### 6. 地区一致性调整

新增地区规则：

| 条件 | 调整 |
| --- | --- |
| 省市一致 | `+0.03` |
| 省一致、市缺失 | `+0.02` |
| 省一致、市不同 | 不加分或 `*0.98` |
| 双方省份非空且不同 | 分数封顶 `0.86` |
| 一方省份缺失 | 不加分，自动落库阈值提高 |

### 7. 通用短名保护

对高风险通用名称提高门槛：

- 人民医院
- 中心医院
- 第一医院
- 第二医院
- 妇幼保健院
- 中医院
- 医科大学附属医院

如果 source 或 target 属于通用短名：

- 不允许仅凭高分自动落库。
- 必须满足同省，最好同市。
- `top1 - top2` 差距必须足够大。

## 八、结果表字段建议

当前 `trials_institution_similarity` 已有基础字段，但建议增加以下字段，便于审核和追溯：

| 字段 | 说明 |
| --- | --- |
| `target_uid` | 标准机构 uid，避免只依赖名称 |
| `target_clean_name` | 标准机构 clean_name |
| `alias_type` | 命中的候选来源：`clean_name/name/alias` |
| `raw_similarity` | 原始相似度 |
| `adjusted_similarity` | 调整后相似度 |
| `region_match_level` | 地区匹配等级 |
| `is_ambiguous` | 是否为歧义别名 |
| `penalty_reasons` | JSON 数组，记录扣分/加分原因 |
| `rank_no` | topN 排名 |
| `score_gap_to_next` | 与下一名分差 |

如果短期不改表，也建议至少在现有表中补充 `target_uid`、`raw_similarity`、`region_match_level`、`is_ambiguous`。

## 九、自动落库规则

建议将结果分为三档。

### A 档：自动落库

满足以下条件之一：

- 精确 alias 唯一命中，且省份不冲突。
- `adjusted_similarity >= 0.92`，且同省。

同时必须满足：

- `is_ambiguous = 0`
- `region_match_level` 不是 `cross_province`
- `top1 - top2 >= 0.03`
- 标准机构 `target_uid` 非空

### B 档：人工复核

满足任一条件：

- `0.86 <= adjusted_similarity < 0.92`
- 省份缺失但分数较高
- `top1` 与 `top2` 分差过小
- alias 对应多个标准机构
- 命中通用短名

这类结果建议保留在 `trials_institution_similarity`，后续通过 UI 人工确认。

### C 档：忽略

满足以下条件：

- `adjusted_similarity < 0.86`
- 跨省且不是唯一精确命中
- 缺少关键字段，无法判断

## 十、Worker 实现建议

### 12_cn_similarity

建议改造点：

1. 预加载标准机构时构建 `StandardAliasEntry` 列表，而不是简单 `match_name -> tuple`。
2. 候选项目改为按 `clean_name + province + city + district` 分组计算。
3. 每个候选保留 topN，例如 top5。
4. 每个 topN 候选都写入 similarity 表，携带 `rank_no` 和评分解释。
5. 写入前根据 `min_similarity_to_insert` 过滤低分结果。

### 13_cn_similarity_apply

建议改造点：

1. 只读取 A 档结果。
2. 自动落库时以 `target_uid` 定位标准机构，而不是只用 `target_name`。
3. 回写 `trials_institution_project` 时建议增加地区条件，避免同名跨省批量误改。
4. 回写 `trials_institution.aliases` 时追加：
   - 项目原始 `name`
   - 旧 `clean_name`
5. 自动落库成功后可清空 A 档结果，B 档保留用于人工复核。

## 十一、similarity.py 调整清单

建议新增或改造以下函数。

### 1. 标准别名实体

```python
@dataclass(frozen=True)
class StandardAliasEntry:
    uid: str
    institution_name: str
    standard_clean_name: str
    alias_name: str
    alias_type: str
    province: str
    city: str
    district: str
```

### 2. 构建标准别名索引

```python
def build_standard_alias_indexes(rows: list[dict[str, object]]) -> StandardAliasIndexes:
    ...
```

职责：

- 展开 `clean_name`、`name`、`aliases`。
- 构建省市桶、省桶、无地区桶。
- 标记歧义 alias。

### 3. 获取候选池

```python
def select_standard_alias_pool(
    source_province: str,
    source_city: str,
    indexes: StandardAliasIndexes,
    *,
    allow_global_fallback: bool,
) -> list[StandardAliasEntry]:
    ...
```

职责：

- 优先省市桶。
- 回退同省桶。
- 合并无地区候选。
- 控制是否允许全量回退。

### 4. 统一评分入口

```python
def calculate_institution_similarity(
    source_name: str,
    target: StandardAliasEntry,
    source_province: str,
    source_city: str,
    source_district: str,
) -> SimilarityResult:
    ...
```

返回：

```python
@dataclass(frozen=True)
class SimilarityResult:
    raw_score: float
    adjusted_score: float
    region_match_level: str
    penalty_reasons: list[str]
```

### 5. 地区一致性调整

```python
def apply_region_consistency_adjustment(
    score: float,
    source_region: RegionInfo,
    target_region: RegionInfo,
) -> tuple[float, str, list[str]]:
    ...
```

### 6. 长度一致性惩罚

```python
def apply_length_consistency_penalty(
    score: float,
    source_name: str,
    target_name: str,
) -> tuple[float, list[str]]:
    ...
```

## 十二、配置建议

建议在 `apps/institution/config.ini` 的 `[cn_similarity]` 中增加：

```ini
top_n = 5
auto_apply_threshold = 0.92
review_threshold = 0.86
min_score_gap_for_auto_apply = 0.03
allow_cross_province_auto_apply = False
allow_global_fallback = True
same_city_boost = 0.03
same_province_boost = 0.02
cross_province_score_cap = 0.86
ambiguous_alias_auto_apply = False
```

`[cn_similarity_apply]` 中增加：

```ini
apply_only_auto_grade = True
require_same_province = True
require_score_gap = True
keep_review_rows = True
```

## 十三、落地步骤

建议按以下顺序实施：

1. 改造 `similarity.py`，新增标准别名实体、索引、地区规则、统一评分入口。
2. 改造 `TrialInstitutionRepository`，新增返回标准机构全量字段的方法，避免重复 JSON 解析散落在 Worker。
3. 改造 `12_cn_similarity`，从逐行计算改为分组计算，写入 topN 候选。
4. 按需扩展 `trials_institution_similarity` 表字段。
5. 改造 `13_cn_similarity_apply`，只自动处理 A 档高可信结果。
6. 增加人工复核入口或保留 B 档数据供后续 UI 使用。
7. 用历史数据抽样验证误匹配率，调整阈值。

## 十四、验证建议

验证时建议准备三类样本：

### 1. 明确同一机构

- 标准 clean_name 与项目 clean_name 完全一致。
- 项目 clean_name 是标准 aliases 中的唯一别名。
- 同省同市但名称略有差异。

预期：自动落库。

### 2. 易误匹配机构

- 不同省的“人民医院”。
- 不同省的“中心医院”。
- “第一附属医院” vs “第二附属医院”。
- “中心” vs “中”。

预期：不自动落库，进入复核或忽略。

### 3. 地区缺失机构

- 项目有省，标准无省。
- 标准有省，项目无省。
- 双方都无省。

预期：高分可保留候选，但自动落库应更谨慎。

## 十五、总结

当前相似度流程方向正确，但需要解决别名歧义、地区回退、重复计算和评分可解释性问题。

推荐保留现有 Worker 拆分：

- `12_cn_similarity`：负责生成候选结果。
- `13_cn_similarity_apply`：负责高可信结果自动落库。

核心改造点放在 `similarity.py`：

- 标准别名不再简单映射为单个目标，而是保留多候选和歧义信息。
- 候选池按省市分层选择，避免过早全量回退。
- 相似度评分保留原始分、调整分、地区等级和惩罚原因。
- 自动落库必须满足高分、同省、非歧义、top1 与 top2 分差足够。

这样可以在不破坏现有流程的前提下，提高机构标准化的准确率，并为后续人工复核页面预留数据基础。
