# CDE Trial Institution Worker Refactor Plan

## 目标

重构 `trials-spider/apps/cde_trial/workers/5_institution`。

当前 `5_institution` 从 `cde_trial` 已解析记录中提取机构信息，写入 `cde_trial_institution`。现有写入字段主要包括：

- `registration_number`
- `institution_name`
- `institution_clean_name`
- `country_or_region`
- `province`
- `city`
- `postal_address`
- `is_lead_unit`

本次重构需要在写入 `cde_trial_institution` 时同步保存试验维度字段：

- `first_public_info_date`
- `trial_classification`
- `trial_phase`
- `trial_phase_clean`
- `design_type`
- `trial_scope`
- `trial_status`

其中 `trial_phase` 保存 CDE 原始试验分期，`trial_phase_clean` 保存后续可修正的统一分期值。这样 `cde_trial_institution` 可以直接作为“机构-试验项目明细表”使用，后续机构维度统计或页面查询不需要再回连 `cde_trial` 获取日期和维度字段。

## 数据来源

数据来源仍然是 `cde_trial` 表中 `is_parsed = 1` 的已解析记录。

`5_institution` 每处理一条 `cde_trial` 记录：

1. 从 `principal_investigator_info` 解析组长单位，`is_lead_unit = 1`。
2. 从 `participating_institutions_info` 解析参与机构，`is_lead_unit = 0`。
3. 同一试验内同一机构去重，组长单位标记优先保留。
4. 从同一条 `cde_trial` 记录读取试验维度字段。
5. 对每个机构生成一条 `cde_trial_institution` 待写入数据。

字段来源映射：

| `cde_trial_institution` 字段 | 来源 |
| --- | --- |
| `registration_number` | `cde_trial.registration_number` |
| `institution_name` | `principal_investigator_info.organization_name` / `participating_institutions_info.organization_name` |
| `institution_clean_name` | 后续机构清洗流程维护，`5_institution` 不直接生成 |
| `country_or_region` | `participating_institutions_info.region` |
| `province` | `participating_institutions_info.province` |
| `city` | `participating_institutions_info.city` |
| `postal_address` | `principal_investigator_info.postal_address` |
| `is_lead_unit` | 组长单位为 1，参与机构为 0 |
| `first_public_info_date` | `cde_trial.first_public_info_date` |
| `trial_classification` | `cde_trial.trial_classification` |
| `trial_phase` | `cde_trial.trial_phase` |
| `trial_phase_clean` | 初始值同 `cde_trial.trial_phase`，后续可由规则或人工修正 |
| `design_type` | `cde_trial.design_type` |
| `trial_scope` | `cde_trial.trial_scope` |
| `trial_status` | `cde_trial.trial_status` |

## 表结构调整

修改 `trials-spider/database/models/cde_trial_institution.py`，新增字段：

| 字段 | 类型建议 | 说明 |
| --- | --- | --- |
| `first_public_info_date` | FlexibleDate | 首次公示信息日期 |
| `trial_classification` | String | 试验分类 |
| `trial_phase` | String | 试验分期原始值 |
| `trial_phase_clean` | String | 试验分期清洗值，初始值同 `trial_phase`，后续统计优先使用 |
| `design_type` | String | 设计类型 |
| `trial_scope` | String | 试验范围 |
| `trial_status` | String | 试验状态 |

字段位置建议放在 `institution_clean_name` 后、地区字段前：

```text
id
registration_number
institution_name
institution_clean_name
first_public_info_date
trial_classification
trial_phase
trial_phase_clean
design_type
trial_scope
trial_status
country_or_region
province
city
...
```

索引建议：

- 保留现有 `registration_number`、`institution_name` 索引。
- 新增 `institution_clean_name` 索引，便于后续机构维度统计。
- 新增 `first_public_info_date`、`trial_classification`、`trial_phase`、`trial_phase_clean`、`design_type`、`trial_scope`、`trial_status` 普通索引，便于页面筛选和统计。

建议 `__table_args__` 包含：

```python
Index("idx_cde_trial_institution_registration_number", "registration_number")
Index("idx_cde_trial_institution_institution_name", "institution_name")
Index("idx_cde_trial_institution_institution_clean_name", "institution_clean_name")
Index("idx_cde_trial_institution_first_public_info_date", "first_public_info_date")
Index("idx_cde_trial_institution_trial_classification", "trial_classification")
Index("idx_cde_trial_institution_trial_phase", "trial_phase")
Index("idx_cde_trial_institution_trial_phase_clean", "trial_phase_clean")
Index("idx_cde_trial_institution_design_type", "design_type")
Index("idx_cde_trial_institution_trial_scope", "trial_scope")
Index("idx_cde_trial_institution_trial_status", "trial_status")
```

## Repository 调整

修改 `trials-spider/database/repositories/cde_trial_institution.py`。

`upsert_record(...)` 增加参数：

```python
first_public_info_date: date | None = None
trial_classification: str | None = None
trial_phase: str | None = None
trial_phase_clean: str | None = None
design_type: str | None = None
trial_scope: str | None = None
trial_status: str | None = None
```

更新逻辑：

- 唯一判断仍保持 `(registration_number, institution_name)`。
- 已存在记录时，如果新值不为空，更新 `first_public_info_date`、`trial_classification`、`trial_phase`、`design_type`、`trial_scope`、`trial_status`。
- `trial_phase_clean` 新增记录时写入初始值；已存在记录且 `trial_phase_clean` 为空时补写，不默认覆盖已人工修正的清洗值。
- `is_lead_unit` 继续保持“任一来源为 1 则保持 1”的现有策略。
- 地区和地址字段保持现有非空更新策略。

建议把项目维度字段收敛为局部映射，避免重复 `if`：

```python
update_fields = {
    "first_public_info_date": first_public_info_date,
    "trial_classification": trial_classification,
    "trial_phase": trial_phase,
    "design_type": design_type,
    "trial_scope": trial_scope,
    "trial_status": trial_status,
}
```

## extract_institutions 调整

修改 `trials-spider/apps/cde_trial/utils/extract.py` 中 `extract_institutions(row)`。

建议在函数内先生成项目维度字典：

```python
trial_dimensions = {
    "first_public_info_date": row.get("first_public_info_date"),
    "trial_classification": val(row.get("trial_classification")) or None,
    "trial_phase": val(row.get("trial_phase")) or None,
    "trial_phase_clean": val(row.get("trial_phase")) or None,
    "design_type": val(row.get("design_type")) or None,
    "trial_scope": val(row.get("trial_scope")) or None,
    "trial_status": val(row.get("trial_status")) or None,
}
```

每条输出机构字典追加这些字段：

```python
d.update(trial_dimensions)
```

函数职责仍然保持为“从单条 `cde_trial` 记录提取机构明细”，不在这里做统计、不做低频类别归并。

## InstitutionWorker 调整

修改 `trials-spider/apps/cde_trial/workers/5_institution/run.py`。

当前 Worker 调用：

```python
rows = trials_repo.fetch_parsed_range(start_index, total)
```

`fetch_parsed_range()` 默认列不包含本次新增的试验维度字段，因此需要显式传入 columns：

```python
institution_columns = [
    "registration_number",
    "principal_investigator_info",
    "participating_institutions_info",
    "first_public_info_date",
    "trial_classification",
    "trial_phase",
    "design_type",
    "trial_scope",
    "trial_status",
]
rows = trials_repo.fetch_parsed_range(start_index, total, columns=institution_columns)
```

其余线程分配、批量提交和异常处理逻辑保持不变。

## 数据迁移与建表

本项目 `trials-spider` 以 SQLAlchemy Model + `create_tables()` 为主。新增字段后，需要同步处理已有 SQLite 数据库。

实施时建议：

1. 先修改 ORM Model。
2. 对已有 `data/spider-cde-trial.db` 执行字段补充。
3. 再运行 `5_institution` 全量重建/补写机构维度字段。

SQLite 迁移字段示例：

```sql
ALTER TABLE cde_trial_institution ADD COLUMN first_public_info_date DATE;
ALTER TABLE cde_trial_institution ADD COLUMN trial_classification VARCHAR;
ALTER TABLE cde_trial_institution ADD COLUMN trial_phase VARCHAR;
ALTER TABLE cde_trial_institution ADD COLUMN trial_phase_clean VARCHAR;
ALTER TABLE cde_trial_institution ADD COLUMN design_type VARCHAR;
ALTER TABLE cde_trial_institution ADD COLUMN trial_scope VARCHAR;
ALTER TABLE cde_trial_institution ADD COLUMN trial_status VARCHAR;
```

索引示例：

```sql
CREATE INDEX IF NOT EXISTS idx_cde_trial_institution_institution_clean_name ON cde_trial_institution(institution_clean_name);
CREATE INDEX IF NOT EXISTS idx_cde_trial_institution_first_public_info_date ON cde_trial_institution(first_public_info_date);
CREATE INDEX IF NOT EXISTS idx_cde_trial_institution_trial_classification ON cde_trial_institution(trial_classification);
CREATE INDEX IF NOT EXISTS idx_cde_trial_institution_trial_phase ON cde_trial_institution(trial_phase);
CREATE INDEX IF NOT EXISTS idx_cde_trial_institution_trial_phase_clean ON cde_trial_institution(trial_phase_clean);
CREATE INDEX IF NOT EXISTS idx_cde_trial_institution_design_type ON cde_trial_institution(design_type);
CREATE INDEX IF NOT EXISTS idx_cde_trial_institution_trial_scope ON cde_trial_institution(trial_scope);
CREATE INDEX IF NOT EXISTS idx_cde_trial_institution_trial_status ON cde_trial_institution(trial_status);
```

## Web API 模型同步

`trials-web-api` 中也维护了 CDE 试验机构相关 ORM Model。完成 `trials-spider` 的表结构调整和数据库迁移后，需要同步对齐以下文件：

```text
trials-web-api/app/database/models/cde_trial/cde_trial_institution.py
```

同步要求：

- 字段结构与 `trials-spider/database/models/cde_trial_institution.py` 保持一致，新增 `first_public_info_date`、`trial_classification`、`trial_phase`、`trial_phase_clean`、`design_type`、`trial_scope`、`trial_status`。
- 字段类型、字段注释、索引命名尽量与实际数据库结构一致，避免 Web API 查询模型与 SQLite 表结构不匹配。
- 如果 `trials-web-api` 中已有对应 Schema、Repository 或分页查询接口引用 `cde_trial_institution`，需要同步补充可查询、可返回字段。
- Web API 只对齐模型和查询能力，不在接口层重新计算机构统计。

## 与后续机构统计/查询的关系

该重构完成后，机构维度统计或页面查询可以直接从 `cde_trial_institution` 读取：

- 机构主体：`institution_clean_name` / `institution_name`
- 试验项目：`registration_number`
- 是否组长单位：`is_lead_unit`
- 首次公示信息日期：`first_public_info_date`
- 试验分类：`trial_classification`
- 试验分期原始值：`trial_phase`
- 试验分期清洗值：`trial_phase_clean`
- 设计类型：`design_type`
- 试验范围：`trial_scope`
- 试验状态：`trial_status`

后续机构统计 Worker 如需要建设，建议只读取 `cde_trial_institution`，不再关联 `cde_trial`。因此 `first_public_info_date` 和项目维度字段必须在本次重构中同步到 `cde_trial_institution`。

## 实施步骤

1. 修改 `CDETrialInstitution` Model，新增 `first_public_info_date`、五个维度字段、`trial_phase_clean` 和必要索引。
2. 修改 `CDETrialInstitutionRepository.upsert_record()`，支持写入 `first_public_info_date`、五个试验维度字段和 `trial_phase_clean`。
3. 修改 `extract_institutions(row)`，输出 `first_public_info_date`、五个试验维度字段和 `trial_phase_clean`。
4. 修改 `InstitutionWorker._process_range()`，显式读取包含日期和五个维度字段的 columns。
5. 对已有 SQLite 表执行 `ALTER TABLE` 和索引创建。
6. 同步修改 `trials-web-api/app/database/models/cde_trial/cde_trial_institution.py`，确保 Web API 模型代码与数据库结构一致。
7. 如 Web API 已有 `cde_trial_institution` 查询 Schema、Repository 或接口返回字段，同步补充新增字段。
8. 运行 `5_institution`，补写历史机构记录的日期、维度字段和 `trial_phase_clean` 初始值。
9. 抽样核对 `cde_trial_institution` 与 `cde_trial` 中同一 `registration_number` 的日期和五个维度字段是否一致。

## 验证建议

代码验证：

```bash
cd trials-spider
python -m py_compile apps/cde_trial/workers/5_institution/run.py apps/cde_trial/utils/extract.py database/models/cde_trial_institution.py database/repositories/cde_trial_institution.py
```

类型验证：

```bash
python scripts/pyrefly_check.py --module trials-spider
```

Web API 模型验证：

```bash
cd trials-web-api
python -m py_compile app/database/models/cde_trial/cde_trial_institution.py
```

数据验证 SQL：

```sql
SELECT
  i.registration_number,
  i.institution_name,
  i.first_public_info_date,
  t.first_public_info_date,
  i.trial_classification,
  t.trial_classification,
  i.trial_phase,
  t.trial_phase,
  i.trial_phase_clean,
  i.design_type,
  t.design_type,
  i.trial_scope,
  t.trial_scope,
  i.trial_status,
  t.trial_status
FROM cde_trial_institution i
JOIN cde_trial t ON t.registration_number = i.registration_number
WHERE t.is_parsed = 1
LIMIT 20;
```

完整性验证 SQL：

```sql
SELECT COUNT(*) AS missing_dimension_count
FROM cde_trial_institution i
JOIN cde_trial t ON t.registration_number = i.registration_number
WHERE t.is_parsed = 1
  AND (
    COALESCE(i.first_public_info_date, '') != COALESCE(t.first_public_info_date, '')
    OR COALESCE(i.trial_classification, '') != COALESCE(t.trial_classification, '')
    OR COALESCE(i.trial_phase, '') != COALESCE(t.trial_phase, '')
    OR COALESCE(i.trial_phase_clean, '') = ''
    OR COALESCE(i.design_type, '') != COALESCE(t.design_type, '')
    OR COALESCE(i.trial_scope, '') != COALESCE(t.trial_scope, '')
    OR COALESCE(i.trial_status, '') != COALESCE(t.trial_status, '')
  );
```

预期 `missing_dimension_count = 0`。

## 注意事项

- 该方案是在 `cde_trial_institution` 明细表中冗余项目维度字段，目的是减少后续统计与页面查询时的关联成本。
- `cde_trial_institution` 的唯一口径仍然是 `(registration_number, institution_name)`，不要改成按 `institution_clean_name` 去重。
- 日期和维度字段来自 `cde_trial`，`trial_phase_clean` 初始值来自 `trial_phase`，不在 `5_institution` 中做枚举合并或统计归类。
- 低频类别归并仍属于后续统计 Worker 的职责，不放进 `5_institution`。
- 如果未来 `cde_trial` 重新解析导致日期或维度变化，需要重新运行 `5_institution` 同步到 `cde_trial_institution`；如 `trial_phase_clean` 已人工修正，重新同步时需要避免覆盖人工清洗结果，或提供明确的重置参数。
