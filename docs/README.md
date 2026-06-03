# trials 项目文档

各子项目文档集中在 `docs/` 目录下，按模块分目录维护。

---

## cfdi-captcha — 验证码识别

| 文档                                                                | 说明                |
| ------------------------------------------------------------------- | ------------------- |
| [setup-conda.md](cfdi-captcha/setup-conda.md)                       | Conda 环境配置      |
| [tool-labelimg.md](cfdi-captcha/tool-labelimg.md)                   | LabelImg 标注工具   |
| [ml-yolo.md](cfdi-captcha/ml-yolo.md)                               | YOLO 训练与数据处理 |
| [ocr-paddleocr-usage.md](cfdi-captcha/ocr-paddleocr-usage.md)       | PaddleOCR 使用指南  |
| [ocr-paddleocr-training.md](cfdi-captcha/ocr-paddleocr-training.md) | PaddleOCR 训练流程  |

---

## spider — 数据采集爬虫

| 文档                                                      | 说明                    |
| --------------------------------------------------------- | ----------------------- |
| [project-structure.md](spider/project-structure.md)       | 项目目录结构            |
| [install-and-run.md](spider/install-and-run.md)           | 安装与运行指南          |
| [setup-mcp-sqlite.md](spider/setup-mcp-sqlite.md)         | MCP SQLite 开发环境配置 |
| [guide-sqlalchemy-orm.md](spider/guide-sqlalchemy-orm.md) | SQLAlchemy ORM 使用规范 |
| [optimization-plan.md](spider/optimization-plan.md)       | 代码与架构优化方案      |

### 子目录

| 目录                            | 说明                                 |
| ------------------------------- | ------------------------------------ |
| [database/](spider/database/)   | CDE / CFDI / ChiCTR 数据库表结构说明 |
| [workers/](spider/workers/)     | 各站点 Worker 业务流程说明           |
| [analytics/](spider/analytics/) | 数据统计分析方案                     |

---

## web-api — 后端 API

| 文档                                                               | 说明                   |
| ------------------------------------------------------------------ | ---------------------- |
| [project-structure.md](web-api/project-structure.md)               | 项目目录与文件说明     |
| [guide-alembic-migrations.md](web-api/guide-alembic-migrations.md) | Alembic 数据库迁移指南 |
