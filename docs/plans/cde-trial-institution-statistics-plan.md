# CDE 试验机构统计方案

## 目标

建设一张 CDE 临床试验机构维度的统计表，供 `trials-web-api` 分页查询、`trials-web-admin` 列表展示。

页面需要支持按机构查看：

- 机构累计参与的试验项目数量。
- 作为组长单位参与的试验项目数量。
- 首次登记试验项目时间、最近登记试验项目时间。
- 试验分类、试验分期、设计类型、试验范围、试验状态等固定维度统计。
- 国内试验数量、国际多中心试验数量、已完成数量、进行中数量、终止数量等列表字段。

## 数据来源

新表数据只读取 `spider-cde-trial.db` 中的 `cde_trial_institution` 表。

| 来源表 | 用途 |
| --- | --- |
| `cde_trial_institution` | 提供统计主体、机构名称、机构清洗名称、登记号、是否组长单位、首次公示信息日期、试验分类、试验分期原始值、试验分期清洗值、设计类型、试验范围、试验状态 |

`cde_trial_institution` 需要先由 `5_institution` Worker 从 `cde_trial` 同步以下项目维度字段：

| `cde_trial_institution` 字段 | 来源字段 |
| --- | --- |
| `first_public_info_date` | `cde_trial.first_public_info_date` |
| `trial_classification` | `cde_trial.trial_classification` |
| `trial_phase` | `cde_trial.trial_phase` |
| `trial_phase_clean` | 初始值同 `cde_trial.trial_phase`，后续可通过规则或人工维护为统一分期值 |
| `design_type` | `cde_trial.design_type` |
| `trial_scope` | `cde_trial.trial_scope` |
| `trial_status` | `cde_trial.trial_status` |

统计 Worker 不再回连 `cde_trial`。后续统计、分页、筛选均以 `cde_trial_institution` 为唯一明细来源。
试验分期统计优先读取 `cde_trial_institution.trial_phase_clean`；当清洗值为空时，再使用 `cde_trial_institution.trial_phase` 兜底。

固定枚举字段和低频类别归并口径沿用 `cde-trial-sponsor-statistics-plan.md`，当前阈值为全库分组数量 `< 100` 归入 `其他`。

## 统计主体

统计主体是机构，不是试验项目。

每一行统计结果表示一个机构在 CDE 临床试验中的项目统计。

主体分组字段来自 `cde_trial_institution.institution_clean_name`：

```text
institution_group_key = nullif(trim(cde_trial_institution.institution_clean_name), '')
```

当 `institution_clean_name` 为空时，使用原始机构名称兜底：

```text
institution_group_key = coalesce(
  nullif(trim(cde_trial_institution.institution_clean_name), ''),
  nullif(trim(cde_trial_institution.institution_name), '')
)
```

因此，新表的主体数据是通过 `cde_trial_institution.institution_clean_name` 进行归并得到的；`institution_name` 只作为 `institution_clean_name` 缺失时的兜底分组键。

为便于后续排查清洗质量，新表需要保留：

- `institution_clean_name`：最终分组键。
- `institution_name`：展示名称，取该分组下出现次数最多的原始 `institution_name`。
- `raw_institution_name_count`：该分组下包含多少个不同原始机构名称。
- `fallback_name_used`：是否因为 `institution_clean_name` 为空而使用 `institution_name` 兜底，0/1。

## 前置明细表字段要求

统计 Worker 只读取 `cde_trial_institution`，因此 `cde_trial_institution` 必须先具备以下字段：

| 字段 | 用途 |
| --- | --- |
| `registration_number` | 试验项目去重 |
| `institution_name` | 原始机构名称、展示名称兜底 |
| `institution_clean_name` | 机构统计主体 |
| `is_lead_unit` | 组长单位项目数量统计 |
| `first_public_info_date` | 统计最早和最近登记时间 |
| `trial_classification` | 试验分类统计 |
| `trial_phase` | 试验分期原始值留存和清洗值兜底 |
| `trial_phase_clean` | 试验分期统计主字段，可在后续规则或人工清洗后修正 |
| `design_type` | 设计类型统计 |
| `trial_scope` | 试验范围统计 |
| `trial_status` | 试验状态统计 |

其中 `first_public_info_date`、`trial_classification`、`trial_phase`、`trial_phase_clean`、`design_type`、`trial_scope`、`trial_status` 由 `5_institution` 从 `cde_trial` 同步写入。
`trial_phase_clean` 初始值与 `trial_phase` 一致，后续可单独维护；重新运行 `5_institution` 时需要避免覆盖已人工修正的清洗值，除非显式执行重置。

`cde_trial_institution` 仍是机构明细表，不保存聚合结果字段。

## 项目去重口径

同一机构下的试验项目按 `registration_number` 去重。

如果 `cde_trial_institution` 中同一个机构和同一个登记号出现重复记录，只计为一个试验项目。

多中心试验场景下，同一个登记号可以分别计入多个机构。也就是说，试验项目总表中一条 `registration_number` 可能贡献给多个机构统计行。

`lead_trial_count` 统计该机构作为组长单位参与的试验项目数，同一机构同一登记号下只要存在 `is_lead_unit = 1`，该项目即计入组长单位项目数。

## 低频类别归并口径

试验分类、试验分期、设计类型、试验范围、试验状态采用固定枚举字段，不使用 `_json` 字段。

低频类别归并规则：

1. 固定枚举字段基于全库 `cde_trial.is_parsed = 1` 数据确定，沿用申办方统计方案中的字段口径。
2. 原始分组全库数量 `< 100` 的类别统一归入 `其他`。
3. 这个 `< 100` 阈值是全库维度枚举阈值，不是每个机构单独判断。
4. Worker 计算每个机构统计时，从 `cde_trial_institution` 读取已同步的维度字段，并使用同一份全库枚举映射表；试验分期读取 `trial_phase_clean`，为空时用 `trial_phase` 兜底。
5. 字段值需要先做 `trim`，空字符串统一为 `未填写`。

## 新表设计

新增表：

```text
cde_trial_institution_statistic
```

### 基础字段

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | Integer | 自增主键 |
| `institution_clean_name` | String | 机构统计主体，来自 `cde_trial_institution.institution_clean_name`，为空时由 `institution_name` 兜底 |
| `institution_name` | String | 展示名称，取该主体下出现次数最多的原始 `institution_name` |
| `raw_institution_name_count` | Integer | 同一主体下不同原始机构名称数量 |
| `fallback_name_used` | Integer | 是否使用 `institution_name` 作为兜底分组键，0/1 |
| `trial_count` | Integer | 试验项目数量，按 `registration_number` 去重 |
| `lead_trial_count` | Integer | 作为组长单位参与的试验项目数量，按 `registration_number` 去重 |
| `first_public_info_date_min` | Date | 最早首次公示信息日期，来自 `cde_trial_institution.first_public_info_date` |
| `first_public_info_date_max` | Date | 最近首次公示信息日期，来自 `cde_trial_institution.first_public_info_date` |

### 试验分类字段

字段同 `cde_trial_sponsor_statistic` 的试验分类字段：

- `trial_classification_be_ba_count`
- `trial_classification_safety_effectiveness_count`
- `trial_classification_pk_pd_count`
- `trial_classification_safety_count`
- `trial_classification_effectiveness_count`
- `trial_classification_other_count`

### 试验分期字段

字段同 `cde_trial_sponsor_statistic` 的试验分期字段：

- `trial_phase_1_count`
- `trial_phase_2_count`
- `trial_phase_3_count`
- `trial_phase_4_count`
- `trial_phase_other_bioequivalence_trial_count`
- `trial_phase_other_unspecified_count`
- `trial_phase_other_bioequivalence_count`
- `trial_phase_other_be_count`
- `trial_phase_other_be_trial_count`
- `trial_phase_other_1_2_count`
- `trial_phase_other_count`

### 设计类型字段

- `design_type_crossover_count`
- `design_type_parallel_count`
- `design_type_single_arm_count`
- `design_type_other_count`

### 试验范围字段

- `trial_scope_domestic_count`
- `trial_scope_international_count`
- `trial_scope_unknown_count`
- `trial_scope_other_count`

### 试验状态字段

- `trial_status_completed_count`
- `trial_status_running_count`
- `trial_status_terminated_count`
- `trial_status_paused_count`
- `trial_status_other_count`

### 计算版本字段

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `calc_version` | String | 统计规则版本，例如 `1.0` |

## 字段映射规则

Worker 计算前需要建立固定映射函数，将 `cde_trial_institution` 中已同步的项目维度字段转换为新表字段。

文本标准化规则沿用申办方统计方案：

1. `None` 转为空字符串。
2. 去除首尾空白。
3. 合并连续空白、换行、制表符。
4. 空值转为 `未填写`。

试验分期映射时使用以下取值顺序：

```text
phase_value = coalesce(
  nullif(trim(cde_trial_institution.trial_phase_clean), ''),
  nullif(trim(cde_trial_institution.trial_phase), ''),
  '未填写'
)
```

`trial_phase` 保存 CDE 原始值，主要用于追溯和兜底；`trial_phase_clean` 是后续统计的主字段，用于把不符合统一口径的分期内容修正为内部统一值。

## Worker 设计

新增 Worker：

```text
trials-spider/apps/cde_trial/workers/12_institution_statistics
```

Worker 职责：

1. 初始化数据库连接。
2. 读取 `cde_trial_institution` 基础数据。
3. 以 `institution_clean_name` 为主体分组，缺失时使用 `institution_name` 兜底。
4. 对每个主体下的 `registration_number` 去重。
5. 基于 `is_lead_unit` 统计组长单位项目数。
6. 基于 `first_public_info_date` 统计日期范围。
7. 基于 `trial_classification`、`trial_phase_clean`、`design_type`、`trial_scope`、`trial_status` 统计固定枚举字段，其中 `trial_phase_clean` 为空时用 `trial_phase` 兜底。
8. 写入 `cde_trial_institution_statistic`。

### 执行顺序

建议统一统计 Worker 顺序：

1. `11_sponsor_statistics`
2. `12_institution_statistics`
3. `13_investigator_statistics`

`12_institution_statistics` 放在 `5_institution`、`10_statistics` 之后执行，可以保证：

- `cde_trial` 已完成解析。
- `5_institution` 已将 `first_public_info_date`、项目维度字段和 `trial_phase_clean` 同步到 `cde_trial_institution`。
- `cde_trial_institution` 已具备机构统计所需的全部明细字段。

## Repository 设计

新增 Repository：

```text
trials-spider/database/repositories/cde_trial_institution_statistic.py
```

需要提供方法：

| 方法 | 说明 |
| --- | --- |
| `clear_all()` | 重新统计前清空旧统计结果 |
| `upsert_rows(rows, commit=False)` | 按 `institution_clean_name` 批量写入统计结果 |
| `list_for_page(...)` | 如 spider 内部需要调试分页，可提供只读分页查询 |

统计表属于派生表，Worker 每次执行可以采用“清空后全量重建”的方式，避免增量统计带来的旧分类残留问题。

## Web API 设计

新增分页接口：

```text
GET /api/admin/cde-trials/institution-statistic/list
```

查询参数：

| 参数 | 说明 |
| --- | --- |
| `keyword` | 匹配 `institution_name` 或 `institution_clean_name` |
| `institutionName` | 机构展示名称 |
| `institutionCleanName` | 机构清洗名称 |
| `firstPublicInfoDateStart` | 最早首次公示日期范围起点 |
| `firstPublicInfoDateEnd` | 最早首次公示日期范围终点 |
| `minTrialCount` | 最小试验项目数 |
| `minLeadTrialCount` | 最小组长单位项目数 |
| `sort` | 排序字段 |
| `order` | 排序方向 |
| `page` | 页码 |
| `limit` | 每页条数 |

返回字段直接对应 `cde_trial_institution_statistic` 表字段，不返回 `_json` 分布字段。

可选详情接口：

```text
GET /api/admin/cde-trials/institution-statistic/trials
```

用于查询某个 `institution_clean_name` 关联的试验项目明细。

## Web Admin 页面设计

菜单：

```text
CDE 临床试验 / 机构统计
```

列表默认列：

- 机构名称
- 清洗名称
- 试验项目数
- 组长单位项目数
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

详情弹窗可展示全部固定字段。

## 实施步骤

1. 按 `cde-trial-institution-worker-refactor-plan.md` 重构 `5_institution`。
2. 在 `cde_trial_institution` 增加 `first_public_info_date`、`trial_classification`、`trial_phase`、`trial_phase_clean`、`design_type`、`trial_scope`、`trial_status` 字段。
3. 运行 `5_institution`，将历史机构明细补齐项目维度字段。
4. 在 `trials-spider/database/models/` 新增 `cde_trial_institution_statistic.py`。
5. 在 `trials-spider/database/repositories/` 新增 `cde_trial_institution_statistic.py`。
6. 在 `database/models/__init__.py` 和 `database/repositories/__init__.py` 注册。
7. 新增 `apps/cde_trial/workers/12_institution_statistics/run.py`。
8. 更新 `apps/cde_trial/workers/__init__.py`。
9. 更新 `apps/cde_trial/main.py` 的 Worker 顺序。
10. 在 `trials-web-api` 增加 ORM、Repository、Service、Router、Schema。
11. 在 `trials-web-admin` 增加 API 定义和列表页面。

## 注意事项

- `institution_clean_name` 是统计主体的关键字段，数据质量会直接影响机构归并结果。
- `institution_clean_name` 为空时使用 `institution_name` 兜底，但需要通过 `fallback_name_used` 标识出来。
- `first_public_info_date` 必须先同步到 `cde_trial_institution`，否则统计 Worker 无法只读 `cde_trial_institution` 完成日期统计。
- 试验分期统计优先使用 `trial_phase_clean`，该字段用于后续统一清洗和人工修正；`trial_phase` 保留 CDE 原始值，不建议直接改写。
- 固定字段来自当前全库分布，后续如 CDE 新增稳定大类，需要通过迁移新增字段。
- 统计表是派生表，不建议人工编辑。
- Web API 不做实时聚合，只查询 Worker 生成后的统计表。
