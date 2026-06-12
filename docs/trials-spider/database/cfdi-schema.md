# CFDI 数据库表结构说明

## 📋 数据库概述

**数据库文件**: `data/spider-cfdi.db`

**用途**: 存储 CFDI（药物临床试验机构备案管理信息平台）的机构备案信息及相关数据

**ORM 模型位置**: `database/models/cfdi.py`

**基类**: 所有表均继承 `BaseModel`（`database/model.py`），自动获得审计字段

---

## 📁 BaseModel 审计字段

所有 CFDI 表均继承自 `BaseModel`，自动包含以下字段：

| 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `sync_guid` | VARCHAR(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识（UUID） |
| `is_deleted` | INTEGER | NOT NULL | 0 | 是否删除（0=未删除，1=已删除） |
| `created_at` | DATETIME | | CURRENT_TIMESTAMP | 创建时间 |
| `updated_at` | DATETIME | | CURRENT_TIMESTAMP | 更新时间（自动更新） |

---

## 📁 表结构总览

| 表名 | 用途 | 主要字段 |
| --- | --- | --- |
| `cfdi_institution` | 存储机构备案主数据 | registration_number (唯一), institution_name, registration_status, etc. |
| `cfdi_investigator` | 存储注册专业和主要研究者明细 | registration_number, specialty_name, principal_investigator, etc. |
| `cfdi_inspection` | 存储监督检查信息明细 | registration_number, inspection_date, inspection_result, etc. |
| `cfdi_institution_change` | 存储机构变更记录 | registration_number, source_time, compare_time, etc. |

---

## 📊 cfdi_institution 表结构

### 表概述

**表名**: `cfdi_institution`

**用途**: 存储 CFDI（药物临床试验机构备案管理信息平台）的机构备案信息

**ORM 模型**: `CFDIInstitution`（`database/models/cfdi.py`）

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `registration_number` | VARCHAR | UNIQUE | NULL | 登记号（唯一） |
| 3 | `institution_name` | VARCHAR | | NULL | 机构名称 |
| 4 | `institution_level` | VARCHAR | | NULL | 机构级别 |
| 5 | `address` | VARCHAR | | NULL | 地址 |
| 6 | `province` | VARCHAR | | NULL | 省 |
| 7 | `city` | VARCHAR | | NULL | 市 |
| 8 | `district` | VARCHAR | | NULL | 区 |
| 9 | `other_address` | VARCHAR | | NULL | 其他地址 |
| 10 | `contact_person` | VARCHAR | | NULL | 联系人 |
| 11 | `contact_info` | VARCHAR | | NULL | 联系方式 |
| 12 | `first_registration_time` | VARCHAR | | NULL | 首次注册时间 |
| 13 | `registration_time` | VARCHAR | | NULL | 注册时间 |
| 14 | `registration_status` | VARCHAR | | NULL | 注册状态 |
| 15 | `registered_specialty_and_principal_investigator` | TEXT | | NULL | 注册专业和主要研究者 |
| 16 | `supervision_inspection_info` | TEXT | | NULL | 监督检查信息 |
| 17 | `companyId` | VARCHAR | | NULL | 企业 ID |
| 18 | `is_download` | INTEGER | | 0 | 是否下载 |
| 19 | `is_manual` | INTEGER | | 0 | 是否手动录入 |
| 20 | `is_update` | INTEGER | | 0 | 是否已更新 |
| 21 | `is_parsed` | INTEGER | | 0 | 是否已解析 |
| 22 | `sync_guid` | VARCHAR(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 23 | `is_deleted` | INTEGER | NOT NULL | 0 | 是否删除 |
| 24 | `created_at` | DATETIME | | CURRENT_TIMESTAMP | 创建时间 |
| 25 | `updated_at` | DATETIME | | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔑 主键

- **主键字段**: `id`
- **类型**: INTEGER
- **说明**: 自增主键，唯一标识一条记录

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_cfdi_institution_institution_name` | `institution_name` | 普通索引 | 按机构名称查询 |
| `idx_cfdi_institution_is_parsed` | `is_parsed` | 普通索引 | 按解析状态筛选 |
| `idx_cfdi_institution_province` | `province` | 普通索引 | 按省份筛选 |

---

### 📝 字段详细说明

#### 1. id (自增主键)

- **类型**: INTEGER
- **约束**: PRIMARY KEY AUTOINCREMENT
- **说明**: 表的自增主键，用于唯一标识每条记录
- **特点**: 自动递增，无需手动指定

#### 2. registration_number (登记号)

- **类型**: VARCHAR
- **约束**: UNIQUE
- **说明**: 机构在 CFDI 平台上的唯一登记号
- **用途**: 作为业务主键，用于关联和查询机构信息
- **示例**: `CFDI2024000123`

#### 3. institution_name (机构名称)

- **类型**: VARCHAR
- **说明**: 临床试验机构的完整名称
- **示例**: `XX大学附属第一医院`

#### 4. institution_level (机构级别)

- **类型**: VARCHAR
- **说明**: 机构的级别分类，如：三级甲等、三级乙等、二级甲等、二级乙等等
- **示例**: `三级甲等`

#### 5. address (地址)

- **类型**: VARCHAR
- **说明**: 机构的主要地址信息，包括省、市、区/县、街道等详细地址
- **示例**: `北京市海淀区XX路XX号`

#### 6. province (省)

- **类型**: VARCHAR
- **说明**: 机构所在的省份
- **示例**: `北京市`

#### 7. city (市)

- **类型**: VARCHAR
- **说明**: 机构所在的城市
- **示例**: `北京市`

#### 8. district (区)

- **类型**: VARCHAR
- **说明**: 机构所在的区县
- **示例**: `海淀区`

#### 9. other_address (其他地址)

- **类型**: VARCHAR
- **说明**: 机构的其他地址信息，如分院地址、分支机构地址等
- **用途**: 存储机构除主地址外的其他地址信息

#### 10. contact_person (联系人)

- **类型**: VARCHAR
- **说明**: 机构的联系人姓名
- **用途**: 用于机构联系和沟通

#### 11. contact_info (联系方式)

- **类型**: VARCHAR
- **说明**: 机构的联系方式，可能包括电话、邮箱、传真等多种联系方式
- **格式**: 可以是单个联系方式或多个联系方式的组合
- **示例**: `电话：010-12345678，邮箱：contact@example.com`

#### 12. first_registration_time (首次注册时间)

- **类型**: VARCHAR
- **说明**: 机构首次在 CFDI 平台注册的时间
- **格式**: 建议使用 `YYYY-MM-DD` 或 `YYYY-MM-DD HH:MM:SS` 格式
- **用途**: 记录机构首次注册的历史时间

#### 13. registration_time (注册时间)

- **类型**: VARCHAR
- **说明**: 机构当前注册的时间，可能是首次注册时间或更新注册时间
- **格式**: 建议使用 `YYYY-MM-DD` 或 `YYYY-MM-DD HH:MM:SS` 格式
- **用途**: 记录机构注册的最新时间

#### 14. registration_status (注册状态)

- **类型**: VARCHAR
- **说明**: 机构当前的注册状态
- **可能值**:
  - `已备案`
  - `备案中`
  - `已撤销`
  - `已注销`
  - 等其他状态
- **用途**: 标识机构注册的当前状态

#### 15. registered_specialty_and_principal_investigator (注册专业和主要研究者)

- **类型**: TEXT
- **说明**: 机构注册的专业领域以及各专业的主要研究者信息
- **格式**: JSON 格式存储结构化数据
- **JSON 结构示例**:
  ```json
  [
    {
      "specialty_name": "心血管内科",
      "principal_investigator": "张三",
      "title": "主任医师"
    },
    {
      "specialty_name": "神经内科",
      "principal_investigator": "李四",
      "title": "副主任医师"
    }
  ]
  ```
- **JSON 字段说明**:
  - `specialty_name`: 专业名称
  - `principal_investigator`: 主要研究者姓名
  - `title`: 职称
- **用途**: 记录机构注册的专业范围和主要研究者信息

#### 16. supervision_inspection_info (监督检查信息)

- **类型**: TEXT
- **说明**: 机构接受的监督检查相关信息
- **格式**: JSON 格式存储结构化数据
- **JSON 结构示例**:
  ```json
  [
    {
      "inspection_date": "2024-01-15",
      "inspection_category": "例行检查",
      "inspection_result": "合格",
      "handling_status": "已完成"
    },
    {
      "inspection_date": "2023-06-20",
      "inspection_category": "专项检查",
      "inspection_result": "基本合格",
      "handling_status": "已完成"
    }
  ]
  ```
- **JSON 字段说明**:
  - `inspection_date`: 检查日期
  - `inspection_category`: 检查类别
  - `inspection_result`: 检查结果（合格、基本合格、不合格等）
  - `handling_status`: 处理状态
- **用途**: 记录机构监督检查的历史和结果

#### 17. companyId (企业 ID)

- **类型**: VARCHAR
- **说明**: 机构在系统中的唯一标识 ID
- **用途**: 用于系统内部关联和查询

#### 18. is_download (是否下载)

- **类型**: INTEGER
- **默认值**: 0
- **说明**: 标识该机构信息是否已从网站下载
- **取值**:
  - `0`: 未下载（默认值）
  - `1`: 已下载
- **用途**: 用于追踪数据采集进度，标识哪些记录需要下载详细信息

#### 19. is_manual (是否手动录入)

- **类型**: INTEGER
- **默认值**: 0
- **说明**: 标识该机构信息是否为手动录入
- **取值**:
  - `0`: 自动采集（默认值）
  - `1`: 手动录入

#### 20. is_update (是否已更新)

- **类型**: INTEGER
- **默认值**: 0
- **说明**: 标识该机构信息是否已更新
- **取值**:
  - `0`: 未更新（默认值）
  - `1`: 已更新

#### 21. is_parsed (是否已解析)

- **类型**: INTEGER
- **默认值**: 0
- **说明**: 标识该机构信息是否已解析分析
- **取值**:
  - `0`: 未解析（默认值）
  - `1`: 已解析
- **用途**: 用于追踪数据解析进度，标识哪些记录需要解析处理

#### 22–25. BaseModel 审计字段

见上方 [BaseModel 审计字段](#-basemodel-审计字段) 章节。

---

### 💻 SQL 创建语句

```sql
CREATE TABLE IF NOT EXISTS cfdi_institution (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR UNIQUE,
    institution_name VARCHAR,
    institution_level VARCHAR,
    address VARCHAR,
    province VARCHAR,
    city VARCHAR,
    district VARCHAR,
    other_address VARCHAR,
    contact_person VARCHAR,
    contact_info VARCHAR,
    first_registration_time VARCHAR,
    registration_time VARCHAR,
    registration_status VARCHAR,
    registered_specialty_and_principal_investigator TEXT,
    supervision_inspection_info TEXT,
    companyId VARCHAR,
    is_download INTEGER DEFAULT 0,
    is_manual INTEGER DEFAULT 0,
    is_update INTEGER DEFAULT 0,
    is_parsed INTEGER DEFAULT 0,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cfdi_institution_institution_name ON cfdi_institution (institution_name);
CREATE INDEX IF NOT EXISTS idx_cfdi_institution_is_parsed ON cfdi_institution (is_parsed);
CREATE INDEX IF NOT EXISTS idx_cfdi_institution_province ON cfdi_institution (province);
```

---

### 🔧 相关操作建议

#### 插入数据

```sql
INSERT INTO cfdi_institution (
    registration_number,
    institution_name,
    institution_level,
    address,
    contact_person,
    contact_info,
    registration_status
) VALUES (
    'CFDI2024000123',
    'XX大学附属第一医院',
    '三级甲等',
    '北京市海淀区XX路XX号',
    '张三',
    '电话：010-12345678',
    '已备案'
);
```

#### 查询未下载数据

```sql
SELECT * FROM cfdi_institution
WHERE is_download = 0
ORDER BY created_at DESC;
```

#### 查询未分析数据

```sql
SELECT * FROM cfdi_institution
WHERE is_parsed = 0
ORDER BY created_at DESC;
```

#### 更新分析状态

```sql
UPDATE cfdi_institution
SET is_parsed = 1, updated_at = CURRENT_TIMESTAMP
WHERE registration_number = 'CFDI2024000123';
```

---

### 📊 使用场景

1. **数据采集阶段**
   - 从 CFDI 平台抓取机构备案列表信息
   - 插入到 `cfdi_institution` 表
   - `is_download` 默认为 0

2. **数据下载阶段**
   - 查询 `is_download = 0` 的记录
   - 下载对应的详细 HTML 页面
   - 下载完成后，更新 `is_download = 1`

3. **数据解析阶段**
   - 解析 HTML 文件提取详细信息
   - 更新表中的详细字段
   - 解析完成后，更新 `is_parsed = 1`

---

### ⚠️ 注意事项

1. **主键唯一性**: `id` 为自增主键，自动递增，无需手动指定
2. **登记号唯一性**: `registration_number` 设置了 UNIQUE 约束，确保登记号唯一
3. **数据完整性**: 插入前应检查 `registration_number` 是否已存在，避免重复
4. **时间戳维护**: `created_at` 和 `updated_at` 由数据库自动维护
5. **状态字段**: `is_download`、`is_parsed`、`is_manual` 和 `is_update` 用于追踪数据处理进度和状态
6. **软删除**: `is_deleted` 由 BaseModel 提供，标记删除而非物理删除
7. **同步标识**: `sync_guid` 由 BaseModel 提供，用于跨系统数据同步的唯一标识
8. **JSON 字段处理**: `registered_specialty_and_principal_investigator` 和 `supervision_inspection_info` 字段存储 JSON 格式数据，使用前应确保 JSON 格式正确，解析时需处理可能的 JSON 解析错误

---

### 📈 数据特点

- **字段数量**: 25 个字段（含 BaseModel 审计字段 4 个）
- **数据类型**: 主要为 VARCHAR 类型，长文本用 TEXT，状态字段为 INTEGER，时间戳为 DATETIME
- **数据来源**: CFDI（药物临床试验机构备案管理信息平台）
- **更新策略**: 根据 `registration_number` 判断，存在则更新，不存在则插入

---

### 🔄 数据流程

```
数据采集 → 插入记录（is_download=0, is_parsed=0）
    ↓
数据下载 → 更新 is_download=1
    ↓
数据解析 → 更新详细字段，设置 is_parsed=1
```

---

## 📊 cfdi_investigator 表结构

### 表概述

**表名**: `cfdi_investigator`

**用途**: 存储 CFDI 机构的注册专业和主要研究者明细

**ORM 模型**: `CFDIInvestigator`（`database/models/cfdi.py`）

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `registration_number` | VARCHAR | NOT NULL | - | 登记号 |
| 3 | `institution_name` | VARCHAR | | NULL | 机构名称 |
| 4 | `specialty_name` | VARCHAR | NOT NULL | - | 专业名称 |
| 5 | `principal_investigator` | VARCHAR | NOT NULL | - | 主要研究者 |
| 6 | `title` | VARCHAR | | NULL | 职称 |
| 7 | `registration_time` | VARCHAR | | NULL | 注册时间 |
| 8 | `sync_guid` | VARCHAR(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 9 | `is_deleted` | INTEGER | NOT NULL | 0 | 是否删除 |
| 10 | `created_at` | DATETIME | | CURRENT_TIMESTAMP | 创建时间 |
| 11 | `updated_at` | DATETIME | | CURRENT_TIMESTAMP | 更新时间 |

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_cfdi_investigator_principal_investigator` | `principal_investigator` | 普通索引 | 按主要研究者查询 |
| `idx_cfdi_investigator_registration_number` | `registration_number` | 普通索引 | 按登记号查询 |

### 💻 SQL 创建语句

```sql
CREATE TABLE IF NOT EXISTS cfdi_investigator (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    institution_name VARCHAR,
    specialty_name VARCHAR NOT NULL,
    principal_investigator VARCHAR NOT NULL,
    title VARCHAR,
    registration_time VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cfdi_investigator_principal_investigator ON cfdi_investigator (principal_investigator);
CREATE INDEX IF NOT EXISTS idx_cfdi_investigator_registration_number ON cfdi_investigator (registration_number);
```

---

## 📊 cfdi_inspection 表结构

### 表概述

**表名**: `cfdi_inspection`

**用途**: 存储 CFDI 机构的监督检查信息明细

**ORM 模型**: `CFDIInspection`（`database/models/cfdi.py`）

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `registration_number` | VARCHAR | NOT NULL | - | 登记号 |
| 3 | `institution_name` | VARCHAR | | NULL | 机构名称 |
| 4 | `inspection_date` | VARCHAR | NOT NULL | - | 检查日期 |
| 5 | `inspection_category` | VARCHAR | | NULL | 检查类别 |
| 6 | `inspection_result` | VARCHAR | | NULL | 检查结果 |
| 7 | `handling_status` | VARCHAR | | NULL | 处理状态 |
| 8 | `sync_guid` | VARCHAR(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 9 | `is_deleted` | INTEGER | NOT NULL | 0 | 是否删除 |
| 10 | `created_at` | DATETIME | | CURRENT_TIMESTAMP | 创建时间 |
| 11 | `updated_at` | DATETIME | | CURRENT_TIMESTAMP | 更新时间 |

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_cfdi_inspection_inspection_date` | `inspection_date` | 普通索引 | 按检查日期查询 |
| `idx_cfdi_inspection_registration_number` | `registration_number` | 普通索引 | 按登记号查询 |

### 💻 SQL 创建语句

```sql
CREATE TABLE IF NOT EXISTS cfdi_inspection (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    institution_name VARCHAR,
    inspection_date VARCHAR NOT NULL,
    inspection_category VARCHAR,
    inspection_result VARCHAR,
    handling_status VARCHAR,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cfdi_inspection_inspection_date ON cfdi_inspection (inspection_date);
CREATE INDEX IF NOT EXISTS idx_cfdi_inspection_registration_number ON cfdi_inspection (registration_number);
```

---

## 📊 cfdi_institution_change 表结构

### 表概述

**表名**: `cfdi_institution_change`

**用途**: 存储 CFDI 机构信息的变更记录

**ORM 模型**: `CFDIInstitutionChange`（`database/models/cfdi.py`）

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `registration_number` | VARCHAR | NOT NULL | - | 登记号 |
| 3 | `original_path_file` | VARCHAR | | NULL | 原路径文件 |
| 4 | `compare_path_file` | VARCHAR | | NULL | 比较路径文件 |
| 5 | `source_time` | VARCHAR | | NULL | 来源时间 |
| 6 | `compare_time` | VARCHAR | | NULL | 比较时间 |
| 7 | `institution_name_old` | VARCHAR | | NULL | 机构名称（旧值） |
| 8 | `institution_name_new` | VARCHAR | | NULL | 机构名称（新值） |
| 9 | `institution_level_old` | VARCHAR | | NULL | 机构级别（旧值） |
| 10 | `institution_level_new` | VARCHAR | | NULL | 机构级别（新值） |
| 11 | `address_old` | VARCHAR | | NULL | 地址（旧值） |
| 12 | `address_new` | VARCHAR | | NULL | 地址（新值） |
| 13 | `other_address_old` | VARCHAR | | NULL | 其他地址（旧值） |
| 14 | `other_address_new` | VARCHAR | | NULL | 其他地址（新值） |
| 15 | `contact_person_old` | VARCHAR | | NULL | 联系人（旧值） |
| 16 | `contact_person_new` | VARCHAR | | NULL | 联系人（新值） |
| 17 | `contact_info_old` | VARCHAR | | NULL | 联系方式（旧值） |
| 18 | `contact_info_new` | VARCHAR | | NULL | 联系方式（新值） |
| 19 | `first_registration_time_old` | VARCHAR | | NULL | 首次注册时间（旧值） |
| 20 | `first_registration_time_new` | VARCHAR | | NULL | 首次注册时间（新值） |
| 21 | `registration_time_old` | VARCHAR | | NULL | 注册时间（旧值） |
| 22 | `registration_time_new` | VARCHAR | | NULL | 注册时间（新值） |
| 23 | `registration_status_old` | VARCHAR | | NULL | 注册状态（旧值） |
| 24 | `registration_status_new` | VARCHAR | | NULL | 注册状态（新值） |
| 25 | `registered_specialty_and_principal_investigator_old` | TEXT | | NULL | 注册专业和主要研究者（旧值） |
| 26 | `registered_specialty_and_principal_investigator_new` | TEXT | | NULL | 注册专业和主要研究者（新值） |
| 27 | `supervision_inspection_info_old` | TEXT | | NULL | 监督检查信息（旧值） |
| 28 | `supervision_inspection_info_new` | TEXT | | NULL | 监督检查信息（新值） |
| 29 | `sync_guid` | VARCHAR(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 30 | `is_deleted` | INTEGER | NOT NULL | 0 | 是否删除 |
| 31 | `created_at` | DATETIME | | CURRENT_TIMESTAMP | 创建时间 |
| 32 | `updated_at` | DATETIME | | CURRENT_TIMESTAMP | 更新时间 |

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_cfdi_institution_change_registration_number` | `registration_number` | 普通索引 | 按登记号查询 |
| `idx_cfdi_institution_change_source_time` | `source_time` | 普通索引 | 按来源时间查询 |
| `idx_cfdi_institution_change_unique` | `registration_number`, `source_time`, `compare_time` | 唯一索引 | 防止同一登记号同一时间段重复变更记录 |

### 💻 SQL 创建语句

```sql
CREATE TABLE IF NOT EXISTS cfdi_institution_change (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_number VARCHAR NOT NULL,
    original_path_file VARCHAR,
    compare_path_file VARCHAR,
    source_time VARCHAR,
    compare_time VARCHAR,
    institution_name_old VARCHAR,
    institution_name_new VARCHAR,
    institution_level_old VARCHAR,
    institution_level_new VARCHAR,
    address_old VARCHAR,
    address_new VARCHAR,
    other_address_old VARCHAR,
    other_address_new VARCHAR,
    contact_person_old VARCHAR,
    contact_person_new VARCHAR,
    contact_info_old VARCHAR,
    contact_info_new VARCHAR,
    first_registration_time_old VARCHAR,
    first_registration_time_new VARCHAR,
    registration_time_old VARCHAR,
    registration_time_new VARCHAR,
    registration_status_old VARCHAR,
    registration_status_new VARCHAR,
    registered_specialty_and_principal_investigator_old TEXT,
    registered_specialty_and_principal_investigator_new TEXT,
    supervision_inspection_info_old TEXT,
    supervision_inspection_info_new TEXT,
    sync_guid VARCHAR(36) NOT NULL UNIQUE DEFAULT (lower(hex(randomblob(4))) || '-' || lower(hex(randomblob(2))) || '-4' || substr(lower(hex(randomblob(2))),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(lower(hex(randomblob(2))),2) || '-' || lower(hex(randomblob(6)))),
    is_deleted INTEGER NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cfdi_institution_change_registration_number ON cfdi_institution_change (registration_number);
CREATE INDEX IF NOT EXISTS idx_cfdi_institution_change_source_time ON cfdi_institution_change (source_time);
CREATE UNIQUE INDEX IF NOT EXISTS idx_cfdi_institution_change_unique ON cfdi_institution_change (registration_number, source_time, compare_time);
```

---

## 📚 相关资源

- **CFDI 平台**: 药物临床试验机构备案管理信息平台
- **数据库**: `data/spider-cfdi.db`
- **ORM 模型**: `database/models/cfdi.py`
- **基类定义**: `database/model.py`（`BaseModel`）
