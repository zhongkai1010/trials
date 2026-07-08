# docs/trials-spider 文档目录

本目录存放 trials-spider 项目的相关文档，按类别组织为以下子目录和文件。

## 目录结构

```text
docs/trials-spider/
├── README.md                              # 本文档
├── 项目目录结构.md                          # 项目整体目录结构与模块说明
├── 项目安装与运行指南.md                     # 环境安装、依赖与运行指南
├── MCP SQLite 配置和安装指南.md              # MCP SQLite 调试工具配置
├── SQLAlchemy ORM 使用指南.md               # SQLAlchemy ORM 使用说明
├── cleaning-plans/                        # 数据清洗方案
│   ├── company-name-cleaning.md           # 企业名称清洗方案
│   ├── drug-name-cleaning.md              # 药品名称清洗方案
│   ├── ethic-committee-name-cleaning.md   # 伦理委员会名称清洗方案
│   ├── institution-name-cleaning.md       # 机构名称清洗方案
│   └── investigator-name-cleaning.md      # 研究者名称清洗方案
├── database/                              # 数据库表结构文档
│   ├── cde-schema.md                      # CDE 审评数据库
│   ├── cde-trial-schema.md                # CDE 试验数据库
│   ├── cfdi-schema.md                     # CFDI 数据库
│   ├── company-schema.md                  # 企业数据库
│   ├── ctr-schema.md                      # ChiCTR 数据库
│   ├── drug-schema.md                     # 药品数据库
│   ├── ethic-committee-schema.md          # 伦理委员会数据库
│   ├── institution-schema.md              # 机构数据库
│   ├── investigator-schema.md             # 研究者数据库
│   └── region-schema.md                   # 地区数据库
├── design-plans/                          # 设计方案
│   └── institution-similarity-matching.md # 机构相似度匹配方案
├── optimization-plans/                    # 优化方案
│   ├── cde-optimization.md                # CDE 优化
│   ├── cde-trial-optimization.md          # CDE Trial 优化
│   ├── cfdi-optimization.md               # CFDI 优化
│   ├── chictr-optimization.md             # ChiCTR 优化
│   ├── company-optimization.md            # 企业模块优化
│   ├── drug-optimization.md               # 药品模块优化
│   ├── ethic-optimization.md              # 伦理委员会模块优化
│   ├── institution-optimization.md        # 机构模块优化
│   ├── investigator-optimization.md       # 研究者模块优化
│   ├── region-optimization.md             # 地区模块优化
│   ├── syn-mysql-optimization.md          # MySQL 同步优化
│   └── syn-sqlite-optimization.md         # SQLite 同步优化
├── statistical-plans/                     # 统计方案
│   ├── cde-trial-statistics.md            # CDE Trial 统计方案
│   └── chictr-trial-statistics.md         # ChiCTR 统计方案
└── workersfun-description/                # Worker 功能说明
    ├── cde.md                             # CDE 模块 Worker 说明
    ├── cde-trial.md                       # CDE Trial 模块 Worker 说明
    ├── cfdi.md                            # CFDI 模块 Worker 说明
    ├── chictr.md                          # ChiCTR 模块 Worker 说明
    ├── company.md                         # 企业模块 Worker 说明
    ├── drug.md                            # 药品模块 Worker 说明
    ├── ethic.md                           # 伦理委员会模块 Worker 说明
    ├── institution.md                     # 机构模块 Worker 说明
    ├── investigator.md                    # 研究者模块 Worker 说明
    ├── region.md                          # 地区模块 Worker 说明
    └── syn-mysql.md                       # MySQL 同步 Worker 说明
```

## 各子目录说明

| 目录 | 用途 | 文件数 |
|------|------|--------|
| `cleaning-plans/` | 数据清洗方案，描述各实体名称的清洗流程与规则 | 5 |
| `database/` | 各数据库表结构文档，包含字段说明与索引 | 10 |
| `design-plans/` | 技术设计方案，如相似度匹配算法 | 1 |
| `optimization-plans/` | 各模块优化方案，记录优化思路与实施计划 | 12 |
| `statistical-plans/` | 数据分析统计方案 | 2 |
| `workersfun-description/` | 各模块 Worker 功能描述与使用说明 | 11 |

## 根目录文件说明

| 文件 | 说明 |
|------|------|
| `项目目录结构.md` | 项目源码目录结构、各模块 Worker 清单、数据库层架构 |
| `项目安装与运行指南.md` | 环境检查、依赖安装、各模块运行方法 |
| `MCP SQLite 配置和安装指南.md` | 在 Trae IDE 中配置 MCP SQLite 工具进行数据库调试 |
| `SQLAlchemy ORM 使用指南.md` | SQLAlchemy ORM 在项目中的使用规范与最佳实践 |