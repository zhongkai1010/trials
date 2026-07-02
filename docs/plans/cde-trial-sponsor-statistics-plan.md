# CDE 试验申办方统计方案

## 目标

建设一张 CDE 临床试验申办方维度的统计表，供 `trials-web-api` 分页查询、`trials-web-admin` 列表展示。

页面需要支持按申办方查看：

- 申办方累计登记的试验项目数量。
- 首次登记试验项目时间、最近登记试验项目时间。
- 试验分类、试验分期、设计类型、试验范围、试验状态等固定维度统计。
- 国内试验数量、国际多中心试验数量、已完成数量、进行中数量、终止数量等列表字段。

## 数据来源

新表数据只读取 `spider-cde-trial.db` 中的 `cde_trial_sponsor` 表。

| 来源表 | 用途 |
| --- | --- |
| `cde_trial_sponsor` | 提供统计主体、申办方名称、清洗名称、登记号、首次公示信息日期、试验分类、试验分期原始值、试验分期清洗值、设计类型、试验范围、试验状态 |

`cde_trial_sponsor` 需要先由 `7_sponsor` Worker 从 `cde_trial` 同步以下项目维度字段：

| `cde_trial_sponsor` 字段 | 来源字段 |
| --- | --- |
| `first_public_info_date` | `cde_trial.first_public_info_date` |
| `trial_classification` | `cde_trial.trial_classification` |
| `trial_phase` | `cde_trial.trial_phase` |
| `trial_phase_clean` | 初始值同 `cde_trial.trial_phase`，后续可通过规则或人工维护为统一分期值 |
| `design_type` | `cde_trial.design_type` |
| `trial_scope` | `cde_trial.trial_scope` |
| `trial_status` | `cde_trial.trial_status` |

统计 Worker 不再回连 `cde_trial`。后续统计、分页、筛选均以 `cde_trial_sponsor` 为唯一明细来源。
试验分期统计优先读取 `cde_trial_sponsor.trial_phase_clean`；当清洗值为空时，再使用 `cde_trial_sponsor.trial_phase` 兜底。

当前全库维度分布仍基于 `cde_trial.is_parsed = 1` 的已解析项目测算，用于确定固定字段口径。当前数据中 `cde_trial` 共 35624 条，`is_parsed = 1` 也是 35624 条。

## 统计主体

统计主体是申办方，不是试验项目。

每一行统计结果表示一个申办方在 CDE 临床试验中的项目统计。

主体分组字段来自 `cde_trial_sponsor.clean_name`：

```text
sponsor_group_key = nullif(trim(cde_trial_sponsor.clean_name), '')
```

当 `clean_name` 为空时，使用原始名称兜底：

```text
sponsor_group_key = coalesce(
  nullif(trim(cde_trial_sponsor.clean_name), ''),
  nullif(trim(cde_trial_sponsor.name), '')
)
```

因此，新表的主体数据是通过 `cde_trial_sponsor.clean_name` 进行归并得到的；`name` 只作为 `clean_name` 缺失时的兜底分组键。

为便于后续排查清洗质量，新表需要保留：

- `sponsor_clean_name`：最终分组键。
- `sponsor_name`：展示名称，取该分组下出现次数最多的原始 `name`。
- `raw_sponsor_name_count`：该分组下包含多少个不同原始申办方名称。
- `fallback_name_used`：是否因为 `clean_name` 为空而使用 `name` 兜底，0/1。

## 前置明细表字段要求

统计 Worker 只读取 `cde_trial_sponsor`，因此 `cde_trial_sponsor` 必须先具备以下字段：

| 字段 | 用途 |
| --- | --- |
| `registration_number` | 试验项目去重 |
| `name` | 原始申办方名称、展示名称兜底 |
| `clean_name` | 申办方统计主体 |
| `first_public_info_date` | 统计最早和最近登记时间 |
| `trial_classification` | 试验分类统计 |
| `trial_phase` | 试验分期原始值留存和清洗值兜底 |
| `trial_phase_clean` | 试验分期统计主字段，可在后续规则或人工清洗后修正 |
| `design_type` | 设计类型统计 |
| `trial_scope` | 试验范围统计 |
| `trial_status` | 试验状态统计 |

其中 `first_public_info_date`、`trial_classification`、`trial_phase`、`trial_phase_clean`、`design_type`、`trial_scope`、`trial_status` 由 `7_sponsor` 从 `cde_trial` 同步写入。
`trial_phase_clean` 初始值与 `trial_phase` 一致，后续可单独维护；重新运行 `7_sponsor` 时需要避免覆盖已人工修正的清洗值，除非显式执行重置。

`cde_trial_sponsor` 仍是申办方明细表，不保存聚合结果字段。

## 项目去重口径

同一申办方下的试验项目按 `registration_number` 去重。

如果 `cde_trial_sponsor` 中同一个申办方和同一个登记号出现重复记录，只计为一个试验项目。

联合申办场景下，同一个登记号可以分别计入多个申办方。也就是说，试验项目总表中一条 `registration_number` 可能贡献给多个申办方统计行。

## 低频类别归并口径

试验分类、试验分期、设计类型、试验范围、试验状态采用固定枚举字段，不使用 `_json` 字段。

低频类别归并规则：

1. 固定枚举字段基于全库 `cde_trial.is_parsed = 1` 数据确定。
2. 原始分组全库数量 `< 100` 的类别统一归入 `其他`。
3. 这个 `< 100` 阈值是全库维度枚举阈值，不是每个申办方单独判断。
4. Worker 计算每个申办方统计时，从 `cde_trial_sponsor` 读取已同步的维度字段，并使用同一份全库枚举映射表；试验分期读取 `trial_phase_clean`，为空时用 `trial_phase` 兜底。
5. 字段值需要先做 `trim`，空字符串统一为 `未填写`。

这样可以保证字段稳定，不会因为某个申办方自身项目数少导致所有类别都落入 `其他`。

## 当前维度数据分布

以下分布基于 `data/spider-cde-trial.db` 的 `cde_trial` 表，筛选条件为 `is_parsed = 1`。

### 试验分类

原始分组共 805 个，其中 799 个分组数量 `< 100`，合计 1604 条。

| 固定字段 | 原始分类 | 全库数量 |
| --- | --- | ---: |
| `trial_classification_be_ba_count` | 生物等效性试验/生物利用度试验 | 15062 |
| `trial_classification_safety_effectiveness_count` | 安全性和有效性 | 12943 |
| `trial_classification_pk_pd_count` | 药代动力学/药效动力学试验 | 3940 |
| `trial_classification_safety_count` | 安全性 | 1654 |
| `trial_classification_effectiveness_count` | 有效性 | 245 |
| `trial_classification_other_count` | 其他、其他说明为空、全库数量小于 100 的分类 | 1780 |

`trial_classification_other_count` 包含：

- 全库数量 `< 100` 的 799 个原始分类，合计 1604 条。
- 原始值为 `其他` 且 `其他说明` 为空的分类，176 条。

### 试验分期

原始分组共 622 个，其中 608 个分组数量 `< 100`，合计 2040 条。

| 固定字段 | 原始分期 | 全库数量 |
| --- | --- | ---: |
| `trial_phase_1_count` | I期 | 8670 |
| `trial_phase_other_bioequivalence_trial_count` | 其它说明:生物等效性试验 | 8479 |
| `trial_phase_3_count` | III期 | 5022 |
| `trial_phase_2_count` | II期 | 4283 |
| `trial_phase_other_unspecified_count` | 其它说明为空 | 3747 |
| `trial_phase_other_bioequivalence_count` | 其它说明:生物等效性 | 984 |
| `trial_phase_4_count` | IV期 | 517 |
| `trial_phase_other_be_count` | 其它说明:BE | 401 |
| `trial_phase_other_be_trial_count` | 其它说明:BE试验 | 390 |
| `trial_phase_other_1_2_count` | 其它说明:I/II期 | 349 |
| `trial_phase_other_count` | 其它说明:生物等效性研究、其它说明:Ib/II期、其它说明:生物等效性临床试验、其它说明:人体生物等效性试验，以及全库数量小于 100 的分期 | 2782 |

### 设计类型

原始分组共 5 个，其中 2 个分组数量 `< 100`，合计 45 条。

| 固定字段 | 原始设计类型 | 全库数量 |
| --- | --- | ---: |
| `design_type_crossover_count` | 交叉设计 | 16262 |
| `design_type_parallel_count` | 平行分组 | 13065 |
| `design_type_single_arm_count` | 单臂试验 | 6252 |
| `design_type_other_count` | 析因设计、未填写等全库数量小于 100 的设计类型 | 45 |

### 试验范围

原始分组共 35 个，其中 32 个分组数量 `< 100`，合计 97 条。

| 固定字段 | 原始试验范围 | 全库数量 |
| --- | --- | ---: |
| `trial_scope_domestic_count` | 国内试验 | 32368 |
| `trial_scope_international_count` | 国际多中心试验 | 2832 |
| `trial_scope_unknown_count` | 未填写 | 327 |
| `trial_scope_other_count` | 全库数量小于 100 的试验范围 | 97 |

### 试验状态

原始分组共 6 个，其中 2 个分组数量 `< 100`，合计 4 条。

| 固定字段 | 原始试验状态 | 全库数量 |
| --- | --- | ---: |
| `trial_status_completed_count` | 已完成 | 20945 |
| `trial_status_running_count` | 进行中 | 12741 |
| `trial_status_terminated_count` | 主动终止 | 1442 |
| `trial_status_paused_count` | 主动暂停 | 492 |
| `trial_status_other_count` | 全库数量小于 100 的试验状态 | 4 |

## 新表设计

新增表：

```text
cde_trial_sponsor_statistic
```

### 基础字段

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | Integer | 自增主键 |
| `sponsor_clean_name` | String | 申办方统计主体，来自 `cde_trial_sponsor.clean_name`，为空时由 `name` 兜底 |
| `sponsor_name` | String | 展示名称，取该主体下出现次数最多的原始 `name` |
| `raw_sponsor_name_count` | Integer | 同一主体下不同原始申办方名称数量 |
| `fallback_name_used` | Integer | 是否使用 `name` 作为兜底分组键，0/1 |
| `trial_count` | Integer | 试验项目数量，按 `registration_number` 去重 |
| `first_public_info_date_min` | Date | 最早首次公示信息日期，来自 `cde_trial_sponsor.first_public_info_date` |
| `first_public_info_date_max` | Date | 最近首次公示信息日期，来自 `cde_trial_sponsor.first_public_info_date` |

### 试验分类字段

| 字段 | 说明 |
| --- | --- |
| `trial_classification_be_ba_count` | 生物等效性试验/生物利用度试验数量 |
| `trial_classification_safety_effectiveness_count` | 安全性和有效性数量 |
| `trial_classification_pk_pd_count` | 药代动力学/药效动力学试验数量 |
| `trial_classification_safety_count` | 安全性数量 |
| `trial_classification_effectiveness_count` | 有效性数量 |
| `trial_classification_other_count` | 其他分类数量 |

### 试验分期字段

| 字段 | 说明 |
| --- | --- |
| `trial_phase_1_count` | I期数量 |
| `trial_phase_2_count` | II期数量 |
| `trial_phase_3_count` | III期数量 |
| `trial_phase_4_count` | IV期数量 |
| `trial_phase_other_bioequivalence_trial_count` | 其它说明:生物等效性试验数量 |
| `trial_phase_other_unspecified_count` | 其它说明为空数量 |
| `trial_phase_other_bioequivalence_count` | 其它说明:生物等效性数量 |
| `trial_phase_other_be_count` | 其它说明:BE数量 |
| `trial_phase_other_be_trial_count` | 其它说明:BE试验数量 |
| `trial_phase_other_1_2_count` | 其它说明:I/II期数量 |
| `trial_phase_other_count` | 其他试验分期数量 |

### 设计类型字段

| 字段 | 说明 |
| --- | --- |
| `design_type_crossover_count` | 交叉设计数量 |
| `design_type_parallel_count` | 平行分组数量 |
| `design_type_single_arm_count` | 单臂试验数量 |
| `design_type_other_count` | 其他设计类型数量 |

### 试验范围字段

| 字段 | 说明 |
| --- | --- |
| `trial_scope_domestic_count` | 国内试验数量 |
| `trial_scope_international_count` | 国际多中心试验数量 |
| `trial_scope_unknown_count` | 试验范围未填写数量 |
| `trial_scope_other_count` | 其他试验范围数量 |

### 试验状态字段

| 字段 | 说明 |
| --- | --- |
| `trial_status_completed_count` | 已完成数量 |
| `trial_status_running_count` | 进行中数量 |
| `trial_status_terminated_count` | 主动终止数量 |
| `trial_status_paused_count` | 主动暂停数量 |
| `trial_status_other_count` | 其他试验状态数量 |

### 计算版本字段

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `calc_version` | String | 统计规则版本，例如 `1.0` |

## 字段映射规则

Worker 计算前需要建立固定映射函数，将 `cde_trial_sponsor` 中已同步的项目维度字段转换为新表字段。

### 文本标准化

所有维度字段统一做以下处理：

1. `None` 转为空字符串。
2. 去除首尾空白。
3. 合并连续空白、换行、制表符。
4. 空值转为 `未填写`。

### 其他说明处理

`trial_classification` 和试验分期字段存在大量 `其他说明:` 文本。

处理规则：

- `其他说明:` 后没有实际内容时，归入对应维度的 `other` 或 `unspecified` 字段。
- 全库数量 `< 100` 的 `其他说明:` 明细值，归入对应维度的 `other_count`。
- 全库数量 `>= 100` 的 `其他说明:` 明细值，按上文固定字段单独统计。

试验分期映射时使用以下取值顺序：

```text
phase_value = coalesce(
  nullif(trim(cde_trial_sponsor.trial_phase_clean), ''),
  nullif(trim(cde_trial_sponsor.trial_phase), ''),
  '未填写'
)
```

`trial_phase` 保存 CDE 原始值，主要用于追溯和兜底；`trial_phase_clean` 是后续统计的主字段，用于把不符合统一口径的分期内容修正为内部统一值。

## Worker 设计

新增 Worker：

```text
trials-spider/apps/cde_trial/workers/11_sponsor_statistics
```

Worker 职责：

1. 初始化数据库连接。
2. 读取 `cde_trial_sponsor` 基础数据。
3. 以 `sponsor_clean_name` 为主体分组。
4. 对每个主体下的 `registration_number` 去重。
5. 基于 `first_public_info_date` 统计日期范围。
6. 基于 `trial_classification`、`trial_phase_clean`、`design_type`、`trial_scope`、`trial_status` 统计固定枚举字段，其中 `trial_phase_clean` 为空时用 `trial_phase` 兜底。
7. 写入 `cde_trial_sponsor_statistic`。

### 执行顺序

`11_sponsor_statistics` 放在现有 `10_statistics` 之后执行：

1. `1_scraper`
2. `2_update`
3. `3_erratum`
4. `4_parser`
5. `5_institution`
6. `6_investigator`
7. `7_sponsor`
8. `8_drug`
9. `9_ethics`
10. `10_statistics`
11. `11_sponsor_statistics`
12. `12_archive`
13. `13_unregister`
14. `14_compare`

放在 `10_statistics` 之后可以保证：

- `cde_trial` 已完成解析。
- `7_sponsor` 已将 `first_public_info_date`、项目维度字段和 `trial_phase_clean` 同步到 `cde_trial_sponsor`。
- `cde_trial_sponsor` 已具备申办方统计所需的全部明细字段。

## Repository 设计

新增 Repository：

```text
trials-spider/database/repositories/cde_trial_sponsor_statistic.py
```

需要提供方法：

| 方法 | 说明 |
| --- | --- |
| `clear_all()` | 重新统计前清空旧统计结果 |
| `upsert_rows(rows, commit=False)` | 按 `sponsor_clean_name` 批量写入统计结果 |
| `list_for_page(...)` | 如 spider 内部需要调试分页，可提供只读分页查询 |

统计表属于派生表，Worker 每次执行可以采用“清空后全量重建”的方式，避免增量统计带来的旧分类残留问题。

## Web API 设计

新增分页接口：

```text
GET /api/admin/cde-trials/sponsor-statistic/list
```

查询参数：

| 参数 | 说明 |
| --- | --- |
| `keyword` | 匹配 `sponsor_name` 或 `sponsor_clean_name` |
| `sponsorName` | 申办方展示名称 |
| `sponsorCleanName` | 申办方清洗名称 |
| `firstPublicInfoDateStart` | 最早首次公示日期范围起点 |
| `firstPublicInfoDateEnd` | 最早首次公示日期范围终点 |
| `minTrialCount` | 最小试验项目数 |
| `sort` | 排序字段 |
| `order` | 排序方向 |
| `page` | 页码 |
| `limit` | 每页条数 |

返回字段直接对应 `cde_trial_sponsor_statistic` 表字段，不返回 `_json` 分布字段。

可选详情接口：

```text
GET /api/admin/cde-trials/sponsor-statistic/trials
```

用于查询某个 `sponsor_clean_name` 关联的试验项目明细。

## Web Admin 页面设计

菜单：

```text
CDE 临床试验 / 申办方统计
```

列表默认列：

- 申办方名称
- 清洗名称
- 试验项目数
- 最早首次公示日期
- 最近首次公示日期
- 国内试验
- 国际多中心试验
- 已完成
- 进行中
- 主动终止
- 主动暂停
- I期
- II期
- III期
- IV期
- 生物等效性试验/生物利用度试验
- 安全性和有效性
- 药代动力学/药效动力学试验

详情弹窗可展示全部固定字段。

## 实施步骤

1. 按 `cde-trial-sponsor-worker-refactor-plan.md` 重构 `7_sponsor`。
2. 在 `cde_trial_sponsor` 增加 `first_public_info_date`、`trial_classification`、`trial_phase`、`trial_phase_clean`、`design_type`、`trial_scope`、`trial_status` 字段。
3. 运行 `7_sponsor`，将历史申办方明细补齐项目维度字段。
4. 在 `trials-spider/database/models/` 新增 `cde_trial_sponsor_statistic.py`。
5. 在 `trials-spider/database/repositories/` 新增 `cde_trial_sponsor_statistic.py`。
6. 在 `database/models/__init__.py` 和 `database/repositories/__init__.py` 注册。
7. 新增 `apps/cde_trial/workers/11_sponsor_statistics/run.py`。
8. 更新 `apps/cde_trial/workers/__init__.py`。
9. 更新 `apps/cde_trial/main.py` 的 Worker 顺序。
10. 在 `trials-web-api` 增加 ORM、Repository、Service、Router、Schema。
11. 在 `trials-web-admin` 增加 API 定义和列表页面。

## 注意事项

- `clean_name` 是统计主体的关键字段，数据质量会直接影响企业归并结果。
- `clean_name` 为空时使用 `name` 兜底，但需要通过 `fallback_name_used` 标识出来。
- `first_public_info_date` 必须先同步到 `cde_trial_sponsor`，否则统计 Worker 无法只读 `cde_trial_sponsor` 完成日期统计。
- 试验分期统计优先使用 `trial_phase_clean`，该字段用于后续统一清洗和人工修正；`trial_phase` 保留 CDE 原始值，不建议直接改写。
- 固定字段来自当前全库分布，后续如 CDE 新增稳定大类，需要通过迁移新增字段。
- 统计表是派生表，不建议人工编辑。
- Web API 不做实时聚合，只查询 Worker 生成后的统计表。
