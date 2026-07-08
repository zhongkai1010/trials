# 机构相似度匹配设计方案

## 一、整体目标

当前机构标准化链路已经具备基础能力：`trials_institution` 存放标准机构，`trials_institution_project` 存放各来源项目机构，`trials_institution_similarity` 存放相似度候选结果，`12_cn_similarity` 负责计算候选，`13_cn_similarity_apply` 负责把高分结果回写。

本方案的目标不是推翻现有链路，而是在现有数据库模型、Repository 接口和 Worker 编排基础上，把“项目机构 clean_name 与标准机构 aliases/clean_name 的相似度匹配”做得更安全、可解释、可逐步落地。

核心目标有四个：

1. 避免同名别名覆盖导致误匹配。
2. 以省份字段为主要约束降低跨地区误匹配，城市只做弱辅助，区县暂不作为自动落库条件。
3. 保留现有 `12_cn_similarity -> 13_cn_similarity_apply` 两段式流程。
4. 区分“不改表即可做的兼容优化”和“需要改表后才能做的增强优化”。

## 二、当前接口现状

### 1. 标准机构表 `trials_institution`

模型文件：`trials-spider/database/models/institution/trials_institution.py`

该表继承 `BaseModel`，所以除了模型文件显式字段外，还拥有 `uid`、`is_deleted`、`created_at`、`updated_at`。

| 字段 | 当前用途 |
| --- | --- |
| `uid` | 标准机构唯一标识，由 `BaseModel` 提供，Repository 已经在使用；但当前阶段 `trials_institution` 经常清空重建，`uid` 会重新生成，不能作为跨批次稳定业务键 |
| `name` | 标准机构名称 |
| `clean_name` | 标准清洗名称 |
| `aliases` | 标准机构别名 JSON 数组 |
| `country/province/city/district/address` | 标准机构地区与地址 |
| `is_manual` | 是否人工维护 |

当前 Repository 关键接口：

| 接口 | 当前行为 | 需要注意的问题 |
| --- | --- | --- |
| `fetch_all_names_with_region_and_uid()` | 返回 `(uid, province, city, district, match_name, institution_name)`，其中 `match_name` 来自 `clean_name + aliases` | 不包含 `name`；同一个 `match_name` 可能属于多个标准机构 |
| `fetch_all_for_cn_match()` | 返回 aliases 平铺结果，用于精确中文匹配 | 只展开 aliases，不展开 clean_name/name |
| `fetch_by_name_map()` | 以 `name` 为 key 返回标准机构快照 | `13_cn_similarity_apply` 现在依赖 `target_name` 查标准机构 |
| `fetch_by_uid_map()` | 以 `uid` 为 key 返回标准机构快照 | 适合单次执行过程内使用，不适合作为历史候选长期引用 |
| `update_aliases_by_uid()` | 按 `uid` 更新标准机构 aliases | 现有代码可继续使用；若标准表经常重建，执行前后必须保证同一批标准表未被清空重建 |

### 2. 项目机构表 `trials_institution_project`

模型文件：`trials-spider/database/models/institution/trials_institution_project.py`

| 字段 | 当前用途 |
| --- | --- |
| `name` | 来源原始机构名称 |
| `clean_name` | 清洗后的项目机构名称 |
| `category` | 名称分类，例如 `cn_pure` |
| `country/province/city/district/address` | 项目机构地区与地址 |
| `source` | 来源，例如 `cde_trial/ctr_trial` |
| `third_party_id` | 来源侧唯一 ID |
| `is_manual` | 是否已人工或标准化处理 |

当前 Repository 关键接口：

| 接口 | 当前行为 | 需要注意的问题 |
| --- | --- | --- |
| `count_candidates(category, is_manual)` | 统计候选行数 | 当前相似度 worker 用它分页 |
| `fetch_candidates_range(offset, limit, category, is_manual)` | 按 OFFSET 拉取候选行 | `12_cn_similarity` 当前逐行计算，会重复计算相同 clean_name |
| `fetch_candidate_clean_name_groups(category, is_manual)` | 按 `clean_name` 分组 | 只按 clean_name 分组，未区分省份 |
| `bulk_update_cn_match_by_clean_name(...)` | 按 `clean_name + category + is_manual=0` 批量回写标准字段 | 没有省份过滤，同名不同省可能被一起更新 |

### 3. 相似度结果表 `trials_institution_similarity`

模型文件：`trials-spider/database/models/institution/trials_institution_similarity.py`

当前字段已经可以支撑基础候选结果，但可解释性不足。

| 字段 | 当前含义 |
| --- | --- |
| `name` | 项目机构原始名称 |
| `source_name` | 项目机构 clean_name |
| `source_province/source_city/source_district` | 项目机构地区 |
| `target_aliase_name` | 命中的标准机构 clean_name 或 alias |
| `target_province/target_city/target_district` | 标准机构地区 |
| `similarity` | 调整后的相似度 |
| `source/third_party_id` | 来源信息 |
| `target_name` | 标准机构 `trials_institution.name` |

当前 Repository 关键接口：

| 接口 | 当前行为 | 需要注意的问题 |
| --- | --- | --- |
| `insert_similarity_rows(rows)` | 批量插入 15 个字段的相似度结果 | 不能保存原始分、歧义标记、topN 排名、地区匹配等级 |
| `fetch_followup_deduped_rows_all(threshold)` | 读取 `similarity >= threshold`、省份一致、`target_name` 非空的数据，并按 `source_name` 去重 | 只按 `source_name` 去重，没有区分省份和来源；只保留最高分一条 |
| `clear()` | 清空相似度表 | 当前 apply 成功后会清空整表 |

## 三、当前数据核对结果

基于当前机构库只读查询，和相似度 worker 实际处理范围 `category='cn_pure' AND is_manual=0` 对齐后，数据现状如下：

| 对象 | 总量 | 省份有值 | 城市有值 | 区县有值 |
| --- | ---: | ---: | ---: | ---: |
| `trials_institution` | 2,334 | 2,314 | 2,264 | 1,748 |
| `trials_institution_project` 全表 | 772,323 | 770,704 | 646,319 | 30,663 |
| `trials_institution_project` 待相似度处理 | 92,321 | 92,273 | 86,931 | 30,338 |
| `trials_institution_similarity` 当前结果 | 91,890 | 源省 91,880 / 目标省 78,962 | 源市 86,731 / 目标市 78,327 | 源区 30,270 / 目标区 61,890 |

数据结论：

1. `province` 是当前最可靠的地区字段，待处理记录中基本都有省份。
2. `city` 有较多值，但不能作为强约束；来源字段里存在直辖市、市辖区、外文或境外地区混入省份字段的情况。
3. `district` 覆盖率不足，不适合参与自动落库硬判断。
4. `cn_pure/is_manual=0` 待处理数据中有 20,644 个 `clean_name` 分组，按 `clean_name + province` 后是 21,107 组，说明存在同名跨省情况。
5. 待处理数据中有 328 个 `clean_name` 跨多个省份出现，`bulk_update_cn_match_by_clean_name()` 只按名称回写存在误更新风险。
6. 标准机构 `clean_name` 重复很少，但 aliases 中存在少量“一别名对应多标准机构”的情况，例如“安徽省立医院”“武汉市中心医院”等，需要按省份和歧义规则处理。

## 四、当前执行流程

### 1. 精确匹配 worker：`10_cn_match`

`10_cn_match` 先做精确匹配：

1. 从 `trials_institution.aliases` 展开标准机构别名。
2. 构建 `raw_clean_name -> 标准机构字段` 的索引。
3. 从 `trials_institution_project` 按 `clean_name` 分组。
4. 如果 `clean_name` 精确命中标准别名，则批量回写标准字段。
5. 把命中的项目原始 `name` 追加到标准机构 aliases。

这说明相似度 worker 不应该处理已经能精确命中的数据，它应该只补充“精确匹配剩余记录”的模糊匹配。

### 2. 相似度候选 worker：`12_cn_similarity`

当前流程：

1. 清空 `trials_institution_similarity`。
2. 调用 `fetch_all_names_with_region_and_uid()` 读取标准机构 `clean_name + aliases`。
3. 使用 `build_cn_similarity_standard_indexes()` 构建名称池和省市桶；但实际策略应调整为省份优先。
4. 读取 `category=cn_pure` 且 `is_manual=0` 的项目机构。
5. 按候选行逐条计算 rapidfuzz top5。
6. 对 top5 应用数字、前缀、“中心/中”等调整。
7. 只保存最高分的一条到 `trials_institution_similarity`。

### 3. 相似度落库 worker：`13_cn_similarity_apply`

当前流程：

1. 读取 `similarity >= similarity_followup_above` 的结果。
2. 要求 `source_province` 和 `target_province` 都不为空且一致。
3. 按 `source_name` 去重，只保留最高分。
4. 通过 `target_name` 查标准机构。
5. 按 `old_clean_name` 批量更新 `trials_institution_project`。
6. 把项目 `name` 和 `source_name` 追加到标准机构 aliases。
7. 成功后按配置清空相似度表。

## 五、当前主要问题

### 1. 标准别名索引会覆盖同名别名

`build_cn_similarity_standard_indexes()` 当前使用：

```text
standard_region_by_name[match_name] = (uid, province, city, district, institution_name)
```

如果多个标准机构都有同一个别名，例如“人民医院”“中心医院”“妇幼保健院”，后写入的机构会覆盖前面的机构。这样 rapidfuzz 命中 `match_name` 后，无法知道它其实对应多个标准机构。

风险：候选名称本身分数很高，但目标机构可能是同名别名中的错误机构。

### 2. 当前不应把 `target_uid` 作为长期稳定字段

当前结果表只保存 `target_name`，apply 阶段通过 `fetch_by_name_map()` 查标准机构。结合当前数据维护方式，这个设计在现阶段是合理的：`trials_institution` 经常清空重建，`uid` 会重新生成，而标准机构 `name` 更稳定。

因此本方案不再建议把 `target_uid` 作为必须新增字段，也不建议用 `uid` 作为历史候选长期引用。更适合的策略是：

- 相似度候选结果继续以 `target_name` 作为标准机构业务锚点。
- `uid` 只作为单次执行过程内的辅助字段，例如本轮预加载、本轮 aliases 回写。
- 不建议新增 `target_uid` 作为相似度结果字段，避免后续误把会重建的 `uid` 当成稳定业务键。
- 真正需要控制的是 `target_name` 是否唯一、同名 alias 是否歧义、源省份和目标省份是否一致。

### 3. 候选项目按行计算，重复计算较多

`12_cn_similarity` 当前用 `fetch_candidates_range()` 按行分页，若同一个 `clean_name` 在项目表中出现几百次，会重复计算几百次。

更合理的粒度是：

```text
clean_name + province + source
```

当前应优先按 `clean_name + province + source` 分组。`city` 可作为辅助字段保留在样本记录里，但不建议作为第一阶段分组硬条件；`district` 覆盖率不足，暂不参与分组和自动落库判断。因为同名机构在不同省份可能指向不同标准机构，不能只按 `clean_name` 分组。

### 4. 回写项目机构缺少地区过滤

`13_cn_similarity_apply` 最终调用：

```text
bulk_update_cn_match_by_clean_name(old_clean_name=source_name, ...)
```

该接口只按 `clean_name + category + is_manual=0` 更新。如果“中心医院”在多个省份都有记录，一旦某省份候选通过，就可能把其他省份同名记录也改掉。

### 5. apply 阶段只按 `source_name` 去重

当前 `fetch_followup_deduped_rows_all()` 使用：

```text
PARTITION BY source_name
```

如果同一个 `source_name` 在多个省份出现，只会保留其中最高分的一条。这与机构匹配需要地区参与判断的目标不一致。

建议改为至少：

```text
PARTITION BY source_name, source_province
```

如果后续保存 `source` 并且来源差异会影响回写，也可以加上 `source`。`source_city` 暂时只建议作为排序和加分因素，不作为去重主键。

### 6. 名称去噪规则过强

当前默认去噪词：

```text
["院", "市", "区", "保健院", "学院"]
```

这些词并不都是真正噪声。“学院”“保健院”可能是机构类型，“市/区”可能参与地区语义，“院”虽然常见，但直接删除会放大短名误匹配。

建议后续把去噪从“硬删除”改成“可配置弱化规则”，至少不要默认删除“学院”“保健院”这类强业务词。

## 六、总体设计

继续保留现有双 worker：

```mermaid
flowchart LR
    A["10_cn_match 精确匹配"] --> B["12_cn_similarity 生成相似候选"]
    B --> C["trials_institution_similarity 候选结果"]
    C --> D["13_cn_similarity_apply 高可信自动落库"]
    C --> E["后续人工复核页面"]
```

整体原则：

1. 精确匹配先执行，相似度匹配只处理剩余 `category=cn_pure,is_manual=0` 的记录。
2. 相似度计算必须先按省份缩小候选池，再计算名称相似度。
3. 自动落库必须比候选写入更保守。
4. 兼容方案不改表，优先降低误匹配。
5. 增强方案改表，补齐 topN、歧义、评分解释和地区等级；不新增 `target_uid` 作为结果表稳定字段。

## 七、兼容优先方案：不改表即可实施

该方案适合先快速修正当前风险，不涉及数据库迁移。

### 1. 修正标准别名索引覆盖问题

保持 `fetch_all_names_with_region_and_uid()` 返回结构不变，但 `similarity.py` 内部不再把 `match_name` 映射为单个目标，而是映射为列表：

```text
match_name -> [StandardAliasCandidate, StandardAliasCandidate, ...]
```

内部候选结构建议：

| 字段 | 来源 |
| --- | --- |
| `uid` | `fetch_all_names_with_region_and_uid()[0]`，仅用于本次执行内辅助判断 |
| `province/city/district` | 标准机构地区 |
| `alias_name` | `match_name` |
| `institution_name` | `trials_institution.name` |

因为当前结果表不能保存歧义标记，所以兼容方案建议：

- 如果 `alias_name` 对应多个不同 `uid`，计算时可以参与候选池。
- 但如果最高分命中的是歧义 alias，并且无法通过同省唯一确定目标，则不要写入相似度表。
- 如果歧义 alias 中只有一个候选与源省份匹配，可以写入该唯一候选。
- 最终写入表时仍保存 `target_name`，不依赖 `target_uid` 做长期引用。

这样可以避免“同名别名被覆盖后误写成另一个机构”。

### 2. 候选池选择改为分层地区规则

当前 `standard_name_pool_for_row()` 只使用 `(province, city)` 桶，并合并无省标准名。结合当前项目表数据，建议改为“省份优先、城市弱辅助”的分层选择：

| 优先级 | 条件 | 候选池 |
| --- | --- | --- |
| 1 | 源省份有效 | 同省标准机构 |
| 2 | 同省中城市也一致 | 同分时优先，或给小幅加分 |
| 3 | 标准机构省份缺失 | 可参与候选，但不自动落库 |
| 4 | 源省份缺失或省份不规范 | 允许全量候选，但只生成候选，不自动落库 |
| 5 | 跨省 | 默认不进入自动落库 |

兼容当前表结构时，可以仍然只保存最终目标的一条记录，但目标选择必须在内存里先完成省份过滤。`city` 可以用于同分排序、加分或日志解释，`district` 暂不作为自动落库条件。

### 3. 候选项目先做地区分组

短期可以不新增 Repository 接口，先在 `12_cn_similarity` 中把当前分页结果做线程内局部去重：

```text
(clean_name, province, source) -> 第一条代表记录
```

这样改动小，但只能减少同一分页内重复。

更推荐新增 Repository 方法：

```text
fetch_candidate_region_groups(category, is_manual, offset, limit)
```

返回：

| 字段 | 说明 |
| --- | --- |
| `clean_name` | 项目机构清洗名 |
| `province` | 项目机构省份，自动落库硬条件 |
| `city/district` | 项目机构城市和区县，作为展示、日志和辅助评分字段 |
| `source` | 来源 |
| `sample_name` | 代表原始名称 |
| `sample_third_party_id` | 代表第三方 ID |
| `project_count` | 该组记录数 |

SQL 逻辑：

```sql
SELECT
  clean_name,
  province,
  source,
  MIN(city) AS sample_city,
  MIN(district) AS sample_district,
  MIN(name) AS sample_name,
  MIN(third_party_id) AS sample_third_party_id,
  COUNT(*) AS project_count
FROM trials_institution_project
WHERE category = 'cn_pure'
  AND is_manual = 0
  AND TRIM(COALESCE(clean_name, '')) != ''
GROUP BY clean_name, province, source;
```

### 4. apply 阶段去重逻辑先改为地区维度

在不改表的情况下，`fetch_followup_deduped_rows_all()` 可以调整为：

```text
PARTITION BY source_name, source_province
```

过滤条件继续保留：

```text
similarity >= threshold
source_province 非空
target_province 非空
source_province = target_province
target_name 非空
```

这样不会因为另一个省份同名机构分数更高而吞掉当前省份的候选。`source_city` 暂不纳入分区，避免城市字段缺失或不规范导致同一省内拆分过细。

### 5. 项目机构回写增加地区条件

建议新增 Repository 接口：

```text
bulk_update_cn_match_by_clean_region(
    old_clean_name,
    source_province,
    new_clean_name,
    country,
    province,
    city,
    district,
    address,
    category="cn_pure",
    mark_manual=False,
    source_city=None,
    source_district=None,
)
```

过滤条件：

```text
clean_name = old_clean_name
category = category
is_manual = 0
source_province 非空时，province = source_province
source_city 仅在启用严格城市匹配时作为可选过滤
source_district 暂不作为过滤条件
```

如果源省份为空或省份不在标准省级行政区列表中，不建议自动落库，只保留候选。

### 6. 自动落库阈值更保守

当前配置 `similarity_followup_above = 0.9` 可以保留，但建议附加以下逻辑：

| 条件 | 建议 |
| --- | --- |
| 同省，且城市一致 | `similarity >= 0.90` 可自动落库 |
| 同省，城市缺失或不一致 | `similarity >= 0.93` 才自动落库 |
| 源或目标省份缺失 | 不自动落库，只保留候选 |
| 跨省 | 不自动落库 |
| alias 歧义且无法唯一定位 | 不自动落库 |
| 名称属于通用短名 | 不自动落库或提高到 `0.96` |

通用短名包括：

```text
人民医院、中心医院、第一医院、第二医院、中医院、妇幼保健院、医科大学附属医院
```

## 八、增强方案：需要改表和接口

如果希望后续 UI 能人工复核，并能解释为什么匹配或为什么不落库，建议扩展 `trials_institution_similarity`。

### 1. 新增字段详细说明

增强方案已在 `trials_institution_similarity` 中补充评分解释字段。这些字段只描述“本次候选为什么被生成、能不能自动落库”，不改变当前业务锚点：`target_name` 仍然保存标准机构 `trials_institution.name`，不使用会随标准机构重建变化的 `uid` 作为长期引用。

| 字段 | 类型建议 | 写入来源 | 详细说明 | 自动落库用途 |
| --- | --- | --- | --- | --- |
| `target_clean_name` | `String` | `StandardAliasEntry.standard_clean_name` | 目标标准机构的 `clean_name`。`target_aliase_name` 表示本次命中的具体别名或名称，`target_clean_name` 表示该候选最终归属标准机构的标准清洗名。两者可能不同，例如命中 alias“安徽省立医院”，但标准清洗名是“安徽省立医院某院区”或其它维护后的 clean_name。 | 回写 `trials_institution_project.clean_name` 时使用标准机构 clean_name；也方便 UI 同时展示“命中词”和“标准名”。 |
| `alias_type` | `String` | 标准候选展开阶段 | 记录 `target_aliase_name` 的来源类型，取值为 `clean_name`、`name`、`alias`。`clean_name` 表示命中标准清洗名，`name` 表示命中标准机构原始名称，`alias` 表示命中 aliases JSON 中的别名。 | 用于解释命中可靠性；命中 `clean_name/name` 通常比命中通用 alias 更可信，后续 UI 可按类型筛选。 |
| `raw_similarity` | `Float` | rapidfuzz 复合原始分 | 规则调整前的原始名称相似度，当前按 `max(fuzz.ratio, fuzz.partial_ratio * 0.95, fuzz.token_set_ratio)` 归一化到 `0~1`。该字段保留算法原始判断，便于后续排查规则是否过度加分或扣分。 | 不直接作为自动落库条件，主要用于审计和调参。 |
| `adjusted_similarity` | `Float` | `apply_cn_similarity_adjustments_with_reasons()` | 应用数字一致性、前缀一致性、“中心/中”惩罚、长度差异惩罚、地区一致性加分或跨省封顶后的分数。当前 `similarity` 与该字段保持一致，用于兼容原有列表和阈值逻辑。 | 自动落库主分数；同城、同省分别使用不同阈值。 |
| `region_match_level` | `String` | `region_match_level(source_province, source_city, target)` | 来源项目机构与目标标准机构的地区关系。取值包括：`same_city`、`same_province`、`source_region_missing`、`target_region_missing`、`cross_province`。当前省份是硬约束，城市只做弱辅助，区县暂不进入自动落库判断。 | 只有 `same_city` 和 `same_province` 允许进入自动落库；缺省份或跨省只保留候选供人工复核。 |
| `is_ambiguous` | `Integer` | `alias_to_entries` 歧义检测 | 标记命中的 `target_aliase_name` 是否在标准库中对应多个标准机构。`0` 表示在当前省份约束下可唯一定位，`1` 表示仍存在多个可能目标。例如“中心医院”“人民医院”这类通用名称容易触发歧义。 | `is_ambiguous = 1` 不自动落库；管理端批量处理也应拒绝直接处理，避免同名 alias 误写。 |
| `penalty_reasons` | `Text` | 评分规则返回的原因列表 | JSON 数组字符串，记录本次评分调整原因，例如 `["前缀一致加分","同省加分"]`、`["数字标记不一致","名称长度差异较大"]`、`["命中别名存在多个标准机构"]`。字段只保存原因，不保存复杂对象，方便 SQLite/MySQL 同步和 UI 展示。 | 不直接作为硬条件，但用于人工复核解释“为什么匹配”或“为什么没有自动处理”。 |
| `rank_no` | `Integer` | TopN 排序结果 | 当前来源分组下候选的排名，从 `1` 开始。一个 `clean_name + province + source` 分组会保存多个候选，`rank_no=1` 是当前算法认为最优的候选。 | 自动落库只允许 `rank_no = 1`；其它候选保留给 UI 对比。 |
| `score_gap_to_next` | `Float` | TopN 排序后相邻候选分差 | 当前候选与下一名候选的 `adjusted_similarity` 差值。最后一名候选没有下一名时按 `当前分数 - 0` 记录。分差越小，说明多个候选竞争激烈，自动落库风险越高。 | 自动落库要求 `score_gap_to_next >= min_score_gap_for_auto_apply`，当前建议默认 `0.03`。 |
| `project_count` | `Integer` | `fetch_candidate_region_groups()` 分组统计 | 当前候选来源分组代表的项目机构记录数，即同一 `clean_name + province + source` 下有多少条 `trials_institution_project` 记录。因为相似度计算按组执行，该字段用于展示本次处理会影响多少来源记录。 | 不直接作为自动落库条件，但可用于 UI 排序和风险判断；数量越大，误匹配影响面越大。 |

字段之间的关系需要特别注意：

1. `target_aliase_name` 是“本次命中的词”，`target_clean_name` 是“命中词所属标准机构的标准清洗名”，`target_name` 是“标准机构稳定业务锚点”。
2. `raw_similarity` 用于保留算法原始分，`adjusted_similarity`/`similarity` 用于业务判断。
3. `rank_no + score_gap_to_next` 共同判断候选竞争关系；只有第一名且分差足够大才适合自动落库。
4. `region_match_level + is_ambiguous` 是安全闸门；跨省、缺省份、歧义 alias 都不能自动落库。

示例：

| source_name | source_province | target_aliase_name | target_clean_name | target_name | alias_type | raw_similarity | adjusted_similarity | region_match_level | is_ambiguous | rank_no | score_gap_to_next | project_count | 处理建议 |
| --- | --- | --- | --- | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| 安徽省立医院 | 安徽省 | 安徽省立医院 | 中国科学技术大学附属第一医院 | 中国科学技术大学附属第一医院 | alias | 1.0000 | 1.0000 | same_city | 0 | 1 | 0.1200 | 23 | 可自动落库 |
| 中心医院 | 湖北省 | 武汉市中心医院 | 武汉市中心医院 | 武汉市中心医院 | alias | 0.9300 | 0.9500 | same_province | 1 | 1 | 0.0100 | 8 | 歧义且分差小，人工复核 |
| 人民医院 | 广东省 | 湖南省人民医院 | 湖南省人民医院 | 湖南省人民医院 | alias | 0.9100 | 0.8600 | cross_province | 1 | 1 | 0.0400 | 5 | 跨省，不自动落库 |

其中最关键的是：

1. `region_match_level`
2. `is_ambiguous`
3. `rank_no`
4. `score_gap_to_next`
5. `target_clean_name`

没有这些字段时，自动落库只能通过阈值和省份一致做粗判断。`target_name` 继续作为当前阶段的稳定业务锚点，`uid` 只允许在单次执行内辅助排查和更新，不写入相似度结果表作为长期引用。

### 2. Repository 接口调整

#### `TrialInstitutionRepository`

建议新增：

```text
fetch_all_similarity_candidates()
```

返回标准机构完整候选：

| 字段 | 说明 |
| --- | --- |
| `uid` | 标准机构 uid，本次执行内辅助字段 |
| `name` | 标准机构名称 |
| `clean_name` | 标准清洗名称 |
| `aliases` | aliases JSON |
| `country/province/city/district/address` | 地区与地址 |
| `is_manual` | 是否人工维护 |

由 `similarity.py` 负责展开成候选别名实体，避免 Repository 返回 tuple 后在工具函数里语义不清。

#### `TrialsInstitutionProjectRepository`

建议新增：

```text
count_candidate_region_groups(category, is_manual)
fetch_candidate_region_groups(offset, limit, category, is_manual)
bulk_update_cn_match_by_clean_region(...)
```

这样 `12_cn_similarity` 能按组计算，`13_cn_similarity_apply` 能按省份安全回写。

#### `TrialsInstitutionSimilarityRepository`

建议新增：

```text
insert_similarity_candidates(rows)
fetch_auto_apply_rows(threshold, min_score_gap)
fetch_review_rows(...)
```

`fetch_auto_apply_rows()` 需要过滤：

```text
adjusted_similarity >= threshold
rank_no = 1
is_ambiguous = 0
region_match_level IN ('same_city', 'same_province')
score_gap_to_next >= min_score_gap
target_name 非空
```

## 九、`similarity.py` 设计

建议让 `similarity.py` 从“若干分散函数”升级为“候选索引 + 评分入口 + 规则解释”的工具模块。

### 1. 标准候选实体

```python
@dataclass(frozen=True)
class StandardAliasEntry:
    uid: str  # 本次执行内辅助字段，不作为长期稳定键
    institution_name: str
    standard_clean_name: str
    alias_name: str
    alias_type: str
    province: str
    city: str
    district: str
```

### 2. 标准索引实体

```python
@dataclass(frozen=True)
class StandardAliasIndexes:
    entries: list[StandardAliasEntry]
    alias_to_entries: dict[str, list[StandardAliasEntry]]
    entries_by_province: dict[str, list[StandardAliasEntry]]
    entries_by_province_city: dict[tuple[str, str], list[StandardAliasEntry]]
    entries_without_province: list[StandardAliasEntry]
```

### 3. 评分结果实体

```python
@dataclass(frozen=True)
class SimilarityScoreResult:
    target: StandardAliasEntry
    raw_similarity: float
    adjusted_similarity: float
    region_match_level: str
    is_ambiguous: bool
    penalty_reasons: list[str]
```

### 4. 主要函数

| 函数 | 职责 |
| --- | --- |
| `build_standard_alias_indexes(rows)` | 展开标准机构 clean_name/name/aliases，构建地区索引和歧义索引 |
| `select_standard_alias_pool(source_region, indexes, config)` | 按省市分层选择候选池 |
| `calculate_similarity_candidates(source, pool, config)` | 计算 topN 候选 |
| `apply_cn_similarity_adjustments(...)` | 保留现有数字、前缀、中心词惩罚，并返回原因 |
| `apply_region_consistency_adjustment(...)` | 根据地区一致性调整分数或设置自动落库等级 |

兼容阶段可以不一次性引入全部 dataclass，但内部逻辑应向这个结构靠拢。

## 十、相似度规则

### 1. 基础分

建议继续使用 rapidfuzz，但不要只依赖 `token_set_ratio`。可以取以下分数的最大值：

```text
raw_score = max(
  fuzz.ratio(query, target),
  fuzz.partial_ratio(query, target) * 0.95,
  fuzz.token_set_ratio(query, target)
)
```

短期兼容也可以继续用 `token_set_ratio`，先把地区和歧义问题修正。

### 2. 数字一致性

保留当前规则：

| 情况 | 调整 |
| --- | --- |
| 双方都无数字 | 不调整 |
| 双方数字集合一致 | 不调整 |
| 双方都有数字但集合不同 | 强惩罚 |
| 仅一侧有数字 | 中等惩罚 |

用于避免：

```text
第一附属医院 vs 第二附属医院
301医院 vs 302医院
```

### 3. 前缀一致性

当前前 2 字一致加分、前 2 字不一致降分可以保留，但建议把加分从 `0.05` 降到 `0.03`。

原因：很多机构前两个字是地区名或大学简称，权重过高会放大误匹配。

### 4. “中心/中”惩罚

当前规则可以保留：

```text
source 包含“中心”
target 不包含“中心”
target 包含“中”
```

触发时降低分数。

### 5. 长度差异惩罚

建议新增：

```text
length_ratio = min(len(source), len(target)) / max(len(source), len(target))
```

| 条件 | 调整 |
| --- | --- |
| `< 0.50` | 乘 `0.75` |
| `0.50 - 0.70` | 乘 `0.85` |
| `>= 0.70` | 不调整 |

用于避免短别名误匹配长机构名。

### 6. 地区一致性

| 地区关系 | 说明 | 自动落库建议 |
| --- | --- | --- |
| `same_city` | 省、市均一致 | 可自动落库 |
| `same_province` | 省一致，市缺失或不同 | 提高阈值，可自动落库 |
| `source_region_missing` | 项目机构省份为空 | 只保留候选 |
| `target_region_missing` | 标准机构省份为空 | 只保留候选或提高阈值 |
| `cross_province` | 双方省份非空且不同 | 不自动落库 |

## 十一、Worker 调整方案

### 1. `12_cn_similarity`

兼容阶段建议调整：

1. 保留清空相似度表的行为。
2. 标准机构索引不再让同名 alias 覆盖。
3. 候选池按同省优先、城市辅助、无省、全量分层选择。
4. 对歧义 alias 做唯一化判断，不能唯一定位则跳过写入。
5. 仍然只写当前表支持的 15 个字段。
6. 日志增加跳过原因统计，例如：
   - 歧义别名跳过数
   - 跨省跳过数
   - 无候选池跳过数
   - 低于阈值跳过数

增强阶段建议调整：

1. 按 `clean_name + province + source` 分组计算，保留 city/district 作为样本字段。
2. 保存 topN 候选，而不是只保存 top1。
3. 写入 `raw_similarity/adjusted_similarity/rank_no/score_gap_to_next/is_ambiguous/penalty_reasons`。
4. 不再对所有低风险、中风险结果混在一张不可解释的结果里。

### 2. `13_cn_similarity_apply`

兼容阶段建议调整：

1. `fetch_followup_deduped_rows_all()` 改为按 `source_name + source_province` 去重。
2. 读取结果时保留 `source_province/source_city/source_district`。
3. 回写 `trials_institution_project` 时使用新的地区过滤更新接口。
4. 源省份为空的候选不自动落库。
5. 命中通用短名的候选提高阈值或跳过。

增强阶段建议调整：

1. 继续使用 `target_name` 定位标准机构，不依赖 `target_uid`。
2. 只读取 `rank_no=1` 且 `score_gap_to_next` 达标的数据。
3. `is_ambiguous=1` 的结果不自动落库。
4. `region_match_level` 为 `same_city/same_province` 才允许自动落库。
5. apply 成功后只清理已处理自动落库结果，保留人工复核结果。

## 十二、配置建议

当前已有配置：

```ini
[cn_similarity]
thread_count = 8
min_similarity_to_insert = 0.0
similarity_use_province_bucket = True
similarity_fallback_all_when_bucket_empty = True

[cn_similarity_apply]
thread_count = 8
similarity_followup_above = 0.9
clear_similarity_after_apply = True
```

建议后续补充：

```ini
[cn_similarity]
top_n = 5
review_threshold = 0.86
auto_apply_threshold_same_city = 0.90
auto_apply_threshold_same_province = 0.93
min_score_gap_for_auto_apply = 0.03
allow_global_fallback = True
allow_cross_province_auto_apply = False
skip_ambiguous_alias = True
same_city_boost = 0.02
same_province_boost = 0.02
cross_province_score_cap = 0.86

[cn_similarity_apply]
require_same_province = True
require_source_province = True
require_score_gap = True
keep_review_rows = True
```

如果暂时不改表，`top_n/min_score_gap/keep_review_rows` 可以先不启用。

## 十三、落地顺序

建议分两期做。

### 第一期：兼容优化，不改表

1. 调整 `similarity.py` 标准别名索引，解决同名 alias 覆盖。
2. 调整候选池选择逻辑，支持同省优先、城市辅助、无省、全量分层。
3. 调整 `12_cn_similarity`，歧义 alias 无法唯一定位时跳过。
4. 调整 `TrialsInstitutionSimilarityRepository.fetch_followup_deduped_rows_all()`，按 `source_name + source_province` 去重。
5. 新增 `bulk_update_cn_match_by_clean_region()`，让 `13_cn_similarity_apply` 按省份回写。
6. 增加日志统计，方便确认被跳过的原因。

第一期完成后，可以明显降低误匹配和跨地区批量回写风险。

### 第二期：增强优化，改表

1. 扩展 `trials_institution_similarity` 字段。
2. 新增标准机构完整候选读取接口。
3. 新增项目机构地区分组读取接口。
4. `12_cn_similarity` 改为按组计算并保存 topN。
5. `13_cn_similarity_apply` 改为用 `target_name + rank_no + score_gap + region_match_level` 自动落库，不依赖 `target_uid`。
6. 后续 UI 可以基于 B 档候选做人工复核。

第二期完成后，相似度结果会具备可解释性，也更适合做管理端审核页面。

## 十四、验证方案

### 1. 数据接口验证

需要确认：

1. `target_name` 是否能稳定映射到当前 `trials_institution.name`。
2. `fetch_all_names_with_region_and_uid()` 返回的 alias 是否对应多个标准机构。
3. `trials_institution_project` 中同一个 `clean_name` 是否跨省出现。
4. `bulk_update_cn_match_by_clean_name()` 当前会影响多少跨省同名记录。
5. `province` 是否属于标准省级行政区，异常省份不自动落库。

### 2. 样本验证

准备三类样本：

| 类型 | 示例 | 预期 |
| --- | --- | --- |
| 明确同一机构 | clean_name 与 alias 完全一致，同省，城市一致更优 | 自动落库 |
| 高风险同名 | 不同省的“人民医院”“中心医院” | 不自动落库 |
| 地区缺失 | 源或目标省份为空 | 只保留候选 |

### 3. 回写验证

重点检查：

1. 同一个 `clean_name` 不同省份是否被误批量更新。
2. aliases 是否追加到正确标准机构。
3. `is_manual` 是否按预期保持不变。
4. apply 成功后是否只清理应该清理的数据。

## 十五、总结

当前机构相似度链路的方向是对的，问题主要集中在“候选目标唯一性不足、地区条件参与不够、结果表可解释性不足、回写粒度过粗”。

建议先实施不改表的兼容优化：修正同名 alias 覆盖、按省份选择候选池、按省份去重和回写。这样可以在最小改动下先降低误匹配风险。

随后再进入增强阶段：给 `trials_institution_similarity` 补充 topN、歧义标记、地区等级、分差和评分解释字段。增强后，自动落库和人工复核就能共用同一套候选结果，UI 也能清楚展示“为什么匹配、为什么不自动处理”。当前阶段的稳定业务锚点仍然是 `target_name`，不是会随标准表重建而变化的 `uid`。
