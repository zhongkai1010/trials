# trials — 临床试验数据平台

本项目是一个 monorepo，面向中国临床试验登记与审批数据采集、清洗、管理与可视化展示。

## 项目概况

| 子项目                | 技术栈                                | 用途                |
| --------------------- | ------------------------------------- | ------------------- |
| `trials-spider`       | Python + Playwright + SQLite          | 多源数据采集爬虫    |
| `trials-web-api`      | Python + FastAPI + SQLAlchemy + MySQL | 后端 API 服务       |
| `trials-web-admin`    | Vue 3 + Element Plus + TypeScript     | 管理后台界面        |
| `trials-cfdi-captcha` | Python + YOLO + PaddleOCR             | CFDI 验证码识别     |
| `scripts/`            | Batch                                 | 各模块启动/运维脚本 |
| `docs/`               | Markdown                              | 项目文档            |

### 数据来源

- **CDE**（药品审评中心） — 药品审评进度、临床试验默示许可
- **CFDI**（食品药品审核查验中心） — 药物临床试验机构备案
- **ChiCTR**（中国临床试验注册中心） — 临床试验注册信息

---

## 目录结构

```
trials/
├── trials-spider/          # 数据采集爬虫
│   ├── apps/               # 各站点爬虫应用
│   │   ├── cde/            # CDE 药品审评
│   │   ├── cde_trial/      # CDE 临床试验登记号
│   │   ├── cfdi/           # CFDI 机构备案
│   │   ├── chictr/         # ChiCTR 试验注册
│   │   ├── company/        # 申办方
│   │   ├── drug/           # 药品
│   │   ├── ethic/          # 伦理委员会
│   │   ├── institution/    # 机构
│   │   ├── investigator/   # 研究者
│   │   ├── region/         # 行政区划
│   │   ├── synchronize/    # 数据同步到 MySQL
│   │   └── medicool/       # 辅助工具
│   ├── common/             # 公共模块（浏览器、日志、HTTP 等）
│   ├── database/            # ORM 模型与数据仓库层
│   │   ├── models/         # 数据表模型
│   │   ├── repositories/   # 查询/写入仓库
│   │   └── setup/          # 数据库迁移与注册
│   └── tests/              # 测试用例
│
├── trials-web-api/         # 后端 API（FastAPI）
│   ├── app/
│   │   ├── core/           # 核心（配置、安全、中间件、调度）
│   │   ├── schemas/        # Pydantic 数据模型
│   │   ├── services/       # 业务服务层
│   │   └── utils/          # 工具函数
│   └── alembic/            # 数据库迁移
│
├── trials-web-admin/       # 管理后台（Vue 3）
│   └── src/
│       └── api/            # 后端接口对接
│
├── trials-cfdi-captcha/    # 验证码识别
│   └── src/
│       ├── workers/        # 下载 / 检查 / 训练 / 切片
│       └── utils/          # 通用工具
│
├── scripts/                # 运维脚本
│   ├── spider/             # 各爬虫启动批处理
│   ├── web-api/            # API 启动
│   ├── web-admin/          # 前端启动
│   └── cfdi-captcha/       # Conda 环境安装
│
└── docs/                   # 文档
    ├── spider/             # 爬虫文档
    ├── web-api/            # API 文档
    └── cfdi-captcha/       # 验证码文档
```

---

## 各模块说明

### trials-spider

基于 Playwright 的多站点爬虫框架，采集 CDE、CFDI、ChiCTR 等平台的临床试验数据，存入 SQLite（离线库），再通过 `synchronize/` 模块同步到 MySQL（在线服务库）。

- [项目结构](docs/trials-spider/project-structure.md)
- [安装与运行](docs/trials-spider/install-and-run.md)
- [数据库表结构](docs/trials-spider/database/)
- [优化方案](docs/trials-spider/optimization-plan.md)

### trials-web-api

基于 FastAPI 的 RESTful API，提供用户认证（JWT）、角色权限（RBAC）、系统配置、各业务模块的查询接口。使用 Alembic 管理 MySQL 迁移。

- [项目结构](docs/trials-web-api/project-structure.md)
- [Alembic 迁移指南](docs/trials-web-api/guide-alembic-migrations.md)

### trials-web-admin

基于 Vue 3 + Element Plus + TypeScript 的管理后台，对接 `trials-web-api` 实现系统管理（用户/角色/菜单/配置）与业务数据查询展示。

### trials-cfdi-captcha

YOLO 目标检测 + PaddleOCR 文字识别流水线，专门针对 CFDI 图形验证码的自动识别。包含数据下载、标注、训练、验证、切图全流程。

- [Conda 环境配置](docs/trials-cfdi-captcha/setup-conda.md)
- [YOLO 训练](docs/trials-cfdi-captcha/ml-yolo.md)
- [PaddleOCR 使用](docs/trials-cfdi-captcha/ocr-paddleocr-usage.md)

---

## 快速开始

1. **启动 API**：`.\scripts\web-api\start.bat`
2. **启动管理后台**：`.\scripts\web-admin\dev.bat`
3. **运行爬虫**：`.\scripts\spider\<模块>\run_*.bat`

---

## 技术规范

- 提交信息遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/) 规范，使用中文
- Python 代码使用 Ruff 统一 lint / format
- 前端使用 ESLint + Prettier
- 数据库迁移使用 Alembic
