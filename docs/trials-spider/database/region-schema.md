# 区域数据库表结构说明

## 📋 数据库概述

**数据库文件**: `data/spider-region.db`

**用途**: 存储行政区划数据、国家代码信息及标准化行政区划扁平视图，用于地址解析与区域匹配

**ORM 模型位置**: `database/models/region.py`

**BaseModel 继承字段**（所有表均包含）:

| 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识（UUID） |
| `is_deleted` | Integer | NOT NULL | 0 | 是否删除（0=未删除，1=已删除） |
| `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间（自动更新） |

---

## 📁 表结构总览

| 表名 | 用途 | 主要字段 |
| --- | --- | --- |
| `region_xzqh_mca` | 行政区划表（民政部数据） | province, prefecture, county, admin_division_code |
| `region_dmfw_mca` | 行政区划表（代码范围民政部数据） | code, province, city, district, street |
| `region_country_code` | 国家代码表 | name_zh, name_en, iso2, iso3 |
| `region_standard_flat` | 标准化行政区划扁平表 | target_name, full_path, country_name, province_name |

---

## 📊 region_xzqh_mca 表结构

### 表概述

**表名**: `region_xzqh_mca`

**用途**: 存储民政部发布的行政区划数据，包含省/地/县三级区划信息

**ORM 模型**: `RegionXzqhMca`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `province` | String | - | NULL | 省 |
| 3 | `prefecture` | String | - | NULL | 地 |
| 4 | `county` | String | - | NULL | 县 |
| 5 | `seat` | String | - | NULL | 驻地 |
| 6 | `admin_level` | String | - | NULL | 级别 |
| 7 | `type` | String | - | NULL | 类型 |
| 8 | `population` | String | - | NULL | 人口 |
| 9 | `area` | String | - | NULL | 面积 |
| 10 | `area_code` | String | - | NULL | 区号 |
| 11 | `postal_code` | String | - | NULL | 邮编 |
| 12 | `admin_division_code` | String | - | NULL | 行政区划代码 |
| 13 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 14 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 15 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 16 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_region_xzqh_mca_province` | province | 普通索引 | 按省份查询 |
| `idx_region_xzqh_mca_admin_division_code` | admin_division_code | 普通索引 | 按行政区划代码查询 |

---

## 📊 region_dmfw_mca 表结构

### 表概述

**表名**: `region_dmfw_mca`

**用途**: 存储民政部发布的行政区划代码范围数据，包含省/市/区/街道四级区划信息

**ORM 模型**: `RegionDmfwMca`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `code` | String | UNIQUE | NULL | 行政区划代码 |
| 3 | `level` | String | - | NULL | 级别 |
| 4 | `type` | String | - | NULL | 类型 |
| 5 | `province` | String | - | NULL | 省 |
| 6 | `city` | String | - | NULL | 市 |
| 7 | `district` | String | - | NULL | 区 |
| 8 | `street` | String | - | NULL | 街道 |
| 9 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 10 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 11 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 12 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_region_dmfw_mca_province_city_district` | province, city, district | 联合索引 | 按省市区组合查询 |

---

## 📊 region_country_code 表结构

### 表概述

**表名**: `region_country_code`

**用途**: 存储国家代码信息，包含中英文名称、ISO 代码、电话区号等

**ORM 模型**: `RegionCountryCode`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `name_zh` | String | - | NULL | 中文简称 |
| 3 | `name_en` | String | - | NULL | 英文简称 |
| 4 | `iso2` | String | UNIQUE | NULL | ISO 双字母代码 |
| 5 | `iso3` | String | - | NULL | ISO 三字母代码 |
| 6 | `numeric_code` | String | - | NULL | 数字代码 |
| 7 | `phone_code` | String | - | NULL | 电话区号 |
| 8 | `domain_suffix` | String | - | NULL | 域名后缀 |
| 9 | `remark` | Text | - | NULL | 备注 |
| 10 | `icon` | String | - | NULL | 图标 |
| 11 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 12 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 13 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 14 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `idx_region_country_code_iso3` | iso3 | 普通索引 | 按 ISO 三字母代码查询 |
| `idx_region_country_code_numeric_code` | numeric_code | 普通索引 | 按数字代码查询 |

---

## 📊 region_standard_flat 表结构

### 表概述

**表名**: `region_standard_flat`

**用途**: 存储标准化行政区划扁平视图，将多源区划数据统一为标准化的五级地址结构

**ORM 模型**: `RegionStandardFlat`

---

### 表结构

| 序号 | 字段名 | 数据类型 | 约束 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 1 | `id` | Integer | PRIMARY KEY AUTOINCREMENT | - | 自增主键 |
| 2 | `target_name` | String | - | NULL | 目标名称 |
| 3 | `target_level` | String | - | NULL | 目标级别 |
| 4 | `ad_code` | String | - | NULL | 行政区划代码 |
| 5 | `country_name` | String | - | NULL | 国家名称 |
| 6 | `province_name` | String | - | NULL | 省名称 |
| 7 | `city_name` | String | - | NULL | 市名称 |
| 8 | `district_name` | String | - | NULL | 区名称 |
| 9 | `street_name` | String | - | NULL | 街道名称 |
| 10 | `full_path` | String | - | NULL | 完整路径 |
| 11 | `search_keywords` | String | - | NULL | 搜索关键词 |
| 12 | `iso2_code` | String | - | NULL | ISO 双字母代码 |
| 13 | `iso3_code` | String | - | NULL | ISO 三字母代码 |
| 14 | `postal_code` | String | - | NULL | 邮编 |
| 15 | `source_type` | String | - | NULL | 来源类型 |
| 16 | `admin_type` | String | - | NULL | 管理类型 |
| 17 | `sync_guid` | String(36) | NOT NULL, UNIQUE | uuid4 | 同步唯一标识 |
| 18 | `is_deleted` | Integer | NOT NULL | 0 | 是否删除 |
| 19 | `created_at` | DateTime | - | CURRENT_TIMESTAMP | 创建时间 |
| 20 | `updated_at` | DateTime | - | CURRENT_TIMESTAMP | 更新时间 |

---

### 🔍 索引

| 索引名 | 字段 | 类型 | 说明 |
| --- | --- | --- | --- |
| `uq_region_standard_flat_location` | country_name, province_name, city_name, district_name, street_name | 唯一索引 | 防止同一五级地址重复 |

---

## 📝 字段详细说明

### region_xzqh_mca 关键字段

- **province/prefecture/county**: 省/地/县三级行政区划名称，对应中国行政区划的层级结构
- **seat**: 行政区划的政府驻地
- **admin_level**: 行政级别，如 `省级`、`地级`、`县级` 等
- **admin_division_code**: 行政区划代码，6位数字编码，遵循 GB/T 2260 标准
- **population/area**: 人口与面积统计信息，字符串类型存储

### region_dmfw_mca 关键字段

- **code**: 行政区划代码，UNIQUE 约束确保代码唯一，遵循民政部编码规则
- **level**: 区划级别，如 `省级`、`地级`、`县级`、`乡级` 等
- **province/city/district/street**: 四级区划名称，比 xzqh_mca 多了街道级别

### region_country_code 关键字段

- **name_zh/name_en**: 国家中英文简称
- **iso2**: ISO 3166-1 双字母代码，UNIQUE 约束，如 `CN`（中国）、`US`（美国）
- **iso3**: ISO 3166-1 三字母代码，如 `CHN`（中国）、`USA`（美国）
- **numeric_code**: ISO 3166-1 数字代码，如 `156`（中国）、`840`（美国）
- **phone_code**: 国际电话区号，如 `+86`（中国）、`+1`（美国）
- **domain_suffix**: 国家顶级域名后缀，如 `.cn`、`.us`

### region_standard_flat 关键字段

- **target_name**: 标准化后的目标名称，为该条区划记录的核心标识
- **target_level**: 目标级别，标识该记录在区划层级中的位置
- **country_name/province_name/city_name/district_name/street_name**: 五级地址结构，从国家到街道的完整层级
- **full_path**: 完整路径，将五级地址拼接为完整路径字符串，如 `中国/北京市/北京市/海淀区/XX街道`
- **search_keywords**: 搜索关键词，用于模糊匹配时的关键词索引
- **iso2_code/iso3_code**: 关联国家代码表，用于国际地址的标准化
- **source_type**: 来源类型，标识该记录的数据来源
- **唯一约束**: 通过 `country_name + province_name + city_name + district_name + street_name` 五字段组合去重

---

## 🔄 数据流程

```
民政部数据导入 → 写入 region_xzqh_mca（省地县三级区划）
    ↓
民政部代码范围导入 → 写入 region_dmfw_mca（省市街道四级区划）
    ↓
国家代码导入 → 写入 region_country_code（国家代码信息）
    ↓
标准化合并 → 写入 region_standard_flat（统一五级扁平视图）
```

---

## ⚠️ 注意事项

1. **唯一约束**: `region_dmfw_mca.code` 为 UNIQUE，确保行政区划代码唯一
2. **唯一约束**: `region_country_code.iso2` 为 UNIQUE，确保 ISO 双字母代码唯一
3. **唯一约束**: `region_standard_flat` 通过五级地址组合去重
4. **软删除**: 使用 `is_deleted` 字段实现软删除，不物理删除记录
5. **同步标识**: `sync_guid` 为 UUID 格式，用于跨系统数据同步时的唯一标识
6. **数据来源**: xzqh_mca 和 dmfw_mca 均来自民政部公开数据，但数据粒度与编码规则不同
7. **扁平表用途**: `region_standard_flat` 为多源区划数据的标准化合并结果，是地址解析与区域匹配的首选查询表
8. **人口面积字段**: `region_xzqh_mca` 中 population 和 area 为 String 类型，查询统计时需类型转换
