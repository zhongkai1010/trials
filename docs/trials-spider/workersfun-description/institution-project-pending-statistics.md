# 机构待处理项目名称统计 Worker 方案

## 一、方案目标

新增一张统计表，用于汇总 `trials_institution_project` 中 `is_manual=0` 的待处理机构名称数据。

该表不保存明细，不替代 `trials_institution_project`，只按 `clean_name` 做分组统计，方便后续开发：

1. 快速查看还有哪些机构名称未完成标准化或人工确认。
2. 识别高频待处理机构名称，优先处理影响面大的数据。
3. 识别跨来源、跨省份、地区字段混乱的名称。
4. 为后续前端待处理池、人工确认页面、相似度优化提供数据基础。

统计 worker 每次执行采用“清空后全量重算”模式，保证统计结果和当前 `trials_institution_project` 状态一致。

## 二、数据口径

统计来源表：

```text
trials_institution_project
```

过滤条件：

```sql
WHERE is_manual = 0
  AND TRIM(COALESCE(clean_name, '')) != ''
```

分组字段：

```text
clean_name
```

不建议按 `province/city/district/source/category` 作为主分组字段，原因：

1. 当前需求是“按机构名称查看待处理池”，一行对应一个 `clean_name` 更适合后续页面查询。
2. 同一个 `clean_name` 可能来自 CDE 和 CTR，来源应作为分布字段而不是拆成多行。
3. `province` 数据存在中文、省名简写、城市名、英文、境外地区等混杂情况，适合做质量分析字段，不适合作为主分组。
4. `district` 覆盖率低，不适合作为统计主维度。

当前数据概览：

| 指标 | 数量 |
| --- | ---: |
| `is_manual=0` 且 `clean_name` 非空记录数 | 291,467 |
| `clean_name` 分组数 | 87,175 |
| 来源数 | 2 |
| 分类数 | 3 |
| 跨来源 `clean_name` 数 | 1,659 |
| 跨省份 `clean_name` 数 | 20,064 |

分类来源分布：

| category | source | 记录数 | `clean_name` 数 |
| --- | --- | ---: | ---: |
| `eng_pure` | `cde_trial` | 225,545 | 68,319 |
| `cn_pure` | `ctr_trial` | 47,080 | 15,948 |
| `cn_pure` | `cde_trial` | 15,736 | 2,656 |
| `cn_eng_mixed` | `cde_trial` | 1,803 | 955 |
| `eng_pure` | `ctr_trial` | 1,274 | 931 |
| `cn_eng_mixed` | `ctr_trial` | 29 | 25 |

## 三、表设计

### 3.1 表名

建议表名：

```text
trials_institution_project_pending_statistic
```

模型文件：

```text
trials-spider/database/models/institution/trials_institution_project_pending_statistic.py
```

模型类：

```python
TrialInstitutionProjectPendingStatistic
```

Repository 文件：

```text
trials-spider/database/repositories/institution/trials_institution_project_pending_statistic.py
```

Repository 类：

```python
TrialInstitutionProjectPendingStatisticRepository
```

### 3.2 字段建议

模型继承 `BaseModel`，自动拥有：

```text
uid, is_deleted, created_at, updated_at
```

业务字段建议：

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `id` | `Integer` | 自增主键 |
| `clean_name` | `String` | 分组名称，唯一索引 |
| `clean_name_len` | `Integer` | `clean_name` 长度 |
| `category` | `String` | 主分类，取该分组内出现次数最多的 category |
| `category_count` | `Integer` | 该 `clean_name` 对应的分类去重数量 |
| `category_values` | `Text` | 分类分布 JSON，例如 `{"cn_pure": 10}` |
| `project_count` | `Integer` | 该 `clean_name` 对应的项目记录总数 |
| `source_count` | `Integer` | 来源去重数量 |
| `source_values` | `Text` | 来源分布 JSON，例如 `{"cde_trial": 8, "ctr_trial": 2}` |
| `cde_trial_count` | `Integer` | CDE 来源记录数 |
| `ctr_trial_count` | `Integer` | CTR 来源记录数 |
| `province_count` | `Integer` | 省份去重数量 |
| `primary_province` | `String` | 出现次数最多的省份 |
| `province_values` | `Text` | 省份分布 JSON，建议只保存 topN |
| `city_count` | `Integer` | 城市去重数量 |
| `primary_city` | `String` | 出现次数最多的城市 |
| `city_values` | `Text` | 城市分布 JSON，建议只保存 topN |
| `district_count` | `Integer` | 区县去重数量 |
| `primary_district` | `String` | 出现次数最多的区县 |
| `district_values` | `Text` | 区县分布 JSON，建议只保存 topN |
| `address_count` | `Integer` | 非空地址数量 |
| `sample_name` | `String` | 样例原始机构名 |
| `sample_source` | `String` | 样例来源 |
| `sample_third_party_id` | `String` | 样例第三方 ID |
| `first_project_id` | `Integer` | 该分组最小项目表 ID |
| `last_project_id` | `Integer` | 该分组最大项目表 ID |

### 3.3 索引建议

| 索引 | 字段 | 说明 |
| --- | --- | --- |
| 唯一索引 | `clean_name` | 一名一行 |
| 普通索引 | `category` | 按分类筛选 |
| 普通索引 | `project_count` | 高频待处理名称排序 |
| 普通索引 | `source_count` | 识别跨来源名称 |
| 普通索引 | `province_count` | 识别地区混乱名称 |
| 普通索引 | `primary_province` | 按主要省份筛选 |

### 3.4 字段取值规则

`category`、`primary_province`、`primary_city`、`primary_district` 取分组内出现次数最多的值。

如果出现次数相同，建议按字符串升序取第一个，保证每次全量重算结果稳定。

`source_values`、`category_values`、`province_values`、`city_values`、`district_values` 使用 JSON 对象保存：

```json
{
  "四川省": 100,
  "四川": 20,
  "成都": 5
}
```

地区分布字段建议只保存 topN，避免单个英文机构名称跨大量国家/省份时 JSON 过大。

## 四、Worker 设计

### 4.1 Worker 位置

用户建议该统计 worker 放在 `13_cn_similarity_apply` 后面。推荐最终执行顺序：

```text
12. cn_similarity
13. cn_similarity_apply
14. project_pending_statistics      新增：待处理机构名称统计
15. clean_cde_trial                 原 14 顺延
16. cde_trial_institution_statistics 原 15 顺延
17. clean_ctr                       原 16 顺延
```

推荐新目录：

```text
trials-spider/apps/institution/workers/14_project_pending_statistics
```

Worker key：

```text
project_pending_statistics
```

Worker 类：

```python
InstitutionProjectPendingStatisticsWorker
```

配置节点：

```ini
[project_pending_statistics]
name = 待处理机构名称统计
enabled = True
log_filename = institution.project_pending_statistics.log
batch_size = 1000
top_region_limit = 30
```

### 4.2 为什么放在 13 后面

`13_cn_similarity_apply` 会把高可信相似度结果自动落库，落库后 `trials_institution_project` 中仍然 `is_manual=0` 的数据，才是当前阶段真正剩余的待处理池。

因此统计顺序应为：

```text
精确匹配 -> 百度百科补充 -> 相似度计算 -> 相似度落库 -> 待处理池统计
```

如果放在 `12_cn_similarity` 前或 `13_cn_similarity_apply` 前，统计结果会包含即将被自动落库的数据，不适合作为后续人工处理依据。

### 4.3 是否必须重排目录编号

长期建议重排目录编号，使目录编号与执行顺序一致：

```text
14_project_pending_statistics
15_clean_cde_trial
16_cde_trial_institution_statistics
17_clean_ctr
```

如果开发阶段希望减少文件移动，也可以暂时使用：

```text
17_project_pending_statistics
```

但必须在 `apps/institution/main.py` 的 `_WORKER_CLASSES` 中把它插入 `CnSimilarityApplyWorker` 后面。否则目录编号虽然靠后，执行顺序也会靠后，不符合本方案目标。

## 五、执行流程

Worker 每次执行全量刷新：

| 步骤 | 名称 | 说明 |
| --- | --- | --- |
| 1 | 加载配置和初始化 | 读取 `[project_pending_statistics]` 和数据库配置 |
| 2 | 清空统计表 | 清空 `trials_institution_project_pending_statistic` |
| 3 | 读取待处理分组 | 从 `trials_institution_project` 读取 `is_manual=0` 且 `clean_name` 非空的分组数据 |
| 4 | 聚合统计字段 | 计算来源、分类、省市区、样例字段、记录数等 |
| 5 | 批量写入统计表 | 按 `batch_size` 批量写入统计表 |
| 6 | 汇总结果 | 输出分组总数、写入数、错误数 |

统计 SQL 逻辑可由 Repository 封装，Worker 不直接写 SQL。

核心分组逻辑：

```sql
SELECT clean_name
FROM trials_institution_project
WHERE is_manual = 0
  AND TRIM(COALESCE(clean_name, '')) != ''
GROUP BY clean_name;
```

实际实现中建议一次性在 Repository 中聚合基础字段，再由 Python 处理 JSON 分布字段。

## 六、Repository 设计

### 6.1 `TrialsInstitutionProjectRepository`

建议新增读取方法：

```python
list_pending_statistic_groups(
    *,
    top_region_limit: int = 30,
) -> list[dict[str, object]]
```

职责：

1. 查询 `is_manual=0` 且 `clean_name` 非空的项目记录。
2. 按 `clean_name` 分组。
3. 返回每组的基础聚合数据和分布数据。

如果一次性聚合内存压力较大，可改成分页版本：

```python
count_pending_statistic_groups() -> int
fetch_pending_statistic_groups(offset: int, limit: int, *, top_region_limit: int) -> list[dict[str, object]]
```

### 6.2 `TrialInstitutionProjectPendingStatisticRepository`

建议提供：

```python
clear_all() -> int
bulk_insert(rows: list[dict[str, object]], *, batch_size: int = 1000) -> int
replace_all(rows: list[dict[str, object]], *, batch_size: int = 1000) -> tuple[int, int]
```

职责：

1. 清空统计表。
2. 批量写入统计结果。
3. 写入失败时抛异常，由 Worker 记录日志和错误数。

## 七、注册与配置改动

### 7.1 模型注册

需要更新：

```text
trials-spider/database/models/institution/__init__.py
trials-spider/database/models/__init__.py
```

确保 `create_tables()` 能创建新表。

### 7.2 Repository 注册

需要更新：

```text
trials-spider/database/repositories/institution/__init__.py
trials-spider/database/repositories/__init__.py
```

如果当前项目没有在 `__init__.py` 显式导出所有 Repository，则按现有模式保持一致。

### 7.3 Worker 注册

如果采用推荐编号，需要调整：

```text
trials-spider/apps/institution/workers/__init__.py
trials-spider/apps/institution/main.py
```

推荐 `_WORKER_CLASSES` 顺序：

```python
CnSimilarityWorker,
CnSimilarityApplyWorker,
InstitutionProjectPendingStatisticsWorker,
CleanCdeTrialWorker,
CdeTrialInstitutionStatisticsWorker,
CleanCtrWorker,
```

### 7.4 配置文件

需要更新：

```text
trials-spider/apps/institution/config.ini
```

新增：

```ini
; ============================================================================
; 待处理机构名称统计配置
; ============================================================================
[project_pending_statistics]

; 任务名称
name = 待处理机构名称统计

; 是否启用任务
enabled = True

; 日志文件名
log_filename = institution.project_pending_statistics.log

; 批量写入条数
batch_size = 1000

; 地区分布 JSON 最多保留多少个值
top_region_limit = 30
```

## 八、页面和后续用途

这张表后续可以支撑一个“待处理机构名称”页面。

建议筛选条件：

| 筛选项 | 说明 |
| --- | --- |
| 关键字 | 模糊匹配 `clean_name` |
| 分类 | `category` |
| 主要省份 | `primary_province` |
| 来源 | 可查 `source_values` 或用后端辅助筛选 |
| 最小项目数 | 筛选高频名称 |
| 跨来源 | `source_count > 1` |
| 地区混乱 | `province_count > 1` |

建议列表字段：

| 字段 | 说明 |
| --- | --- |
| `clean_name` | 待处理机构名称 |
| `category` | 主分类 |
| `project_count` | 项目数 |
| `source_values` | 来源分布 |
| `primary_province` | 主要省份 |
| `province_count` | 省份数量 |
| `sample_name` | 样例原始名称 |
| `updated_at` | 统计更新时间 |

后续操作可以扩展：

1. 查看该 `clean_name` 对应的项目明细。
2. 创建人工确认任务。
3. 加入标准机构别名。
4. 触发单个名称的相似度重算。

## 九、验证建议

开发完成后建议验证：

1. 执行前后统计表能清空并重建。
2. 统计表行数等于：

```sql
SELECT COUNT(*)
FROM (
  SELECT clean_name
  FROM trials_institution_project
  WHERE is_manual = 0
    AND TRIM(COALESCE(clean_name, '')) != ''
  GROUP BY clean_name
);
```

3. `SUM(project_count)` 等于：

```sql
SELECT COUNT(*)
FROM trials_institution_project
WHERE is_manual = 0
  AND TRIM(COALESCE(clean_name, '')) != '';
```

4. 高频样本如“中国医学科学院北京协和医院”“university hospital”等统计结果与明细一致。
5. `source_values/category_values/province_values` JSON 能正常解析。
6. 多次执行结果稳定，不重复插入。

## 十、总结

该 worker 的核心价值是把 `trials_institution_project` 中 `is_manual=0` 的剩余待处理池沉淀成一张轻量统计表。

执行顺序应紧跟 `13_cn_similarity_apply`，因为只有相似度落库完成后，剩余 `is_manual=0` 才是真正需要后续人工处理、规则优化或进一步匹配的数据。

表设计按 `clean_name` 一名一行，保存项目数量、来源分布、分类分布、地区分布和样例字段。后续无论做待处理页面、人工确认流程，还是优化相似度匹配，都可以直接读取这张统计表，避免每次对 `trials_institution_project` 做大表分组查询。
