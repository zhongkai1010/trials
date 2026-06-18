# AGENTS.md

本文件是 AI 编码助手进入本 monorepo 时的项目入口说明。处理任务前，请先阅读与当前目录和任务相关的本地规则，保持修改范围克制，并优先沿用项目已有模式。

## 项目目录

- `trials-spider/`：Python 爬虫、数据清洗 Worker、SQLite 数据处理。
- `trials-web-api/`：FastAPI 后端服务。
- `trials-web-admin/`：Vue 管理端。
- `trials-cfdi-captcha/`：CFDI 验证码识别相关工具。
- `.agents/`：面向 AI 助手的规则、技能和 MCP 配置。
- `data/`：本地 SQLite 数据库与生成数据文件。

## 规则与技能读取策略

修改代码前，只读取与当前任务最相关的 `.agents/` 规则或技能：

- 涉及 **任意 Python 子项目**（`trials-spider/`、`trials-web-api/`、`trials-cfdi-captcha/`）：
  - 编写或修改 `.py` 时读取 `.agents/rules/trials-python-pyrefly-style.md`（Pyrefly 类型要求）。
- 涉及 `trials-spider/**`：
  - 修改 Worker 时读取 `.agents/skills/trials-spider-workers-structure/SKILL.md`。
  - 修改数据库访问时读取 `.agents/skills/trials-spider-sqlite/SKILL.md`。
- 涉及 `trials-web-api/**`：
  - 修改 `app/services/**/*_service.py` 时读取 `.agents/rules/trials-web-api-services-style.md`。
  - 修改 `app/database/repositories/**/*.py` 时读取 `.agents/rules/trials-web-api-repositories-style.md`。
  - 按需读取 API 设计、数据库设计、FastAPI 结构、Service 层、日志规范等技能。
- 涉及 `trials-web-admin/**`：
  - 按需读取表格页面、弹框组件、API 模型定义等技能。
- 涉及 `trials-cfdi-captcha/**`：
  - 读取 `.agents/skills/trials-cfdi-captcha-worker-development/SKILL.md`。

不要默认展开所有技能文件。只读取当前任务需要的内容。

## 通用要求

- 不修改与当前任务无关的文件。
- 不回滚用户已有改动，除非用户明确要求。
- 不执行破坏性 git 或文件系统命令。
- 搜索优先使用 `rg`。
- 优先使用仓库已有模式、工具函数和 Repository。
- Python 改动须满足 Pyrefly 类型检查（见 `.agents/rules/trials-python-pyrefly-style.md`）；完成后运行 `python scripts/pyrefly_check.py` 或对应子模块检查。
- 注释要简洁、有业务意义，避免重复解释代码字面含义。
- 业务日志、业务注释、项目说明优先使用简体中文，并与周边代码风格保持一致。

## trials-spider 约定

- Worker 位于 `apps/*/workers/<数字>_<名称>/run.py`。
- Worker 应继承 `BaseWorker`，使用 dataclass Config、`with self.step(...)` 和 Repository 数据访问。
- 不新增 `task.py`，不恢复旧的 `apps/*/database/` 模块。
- Worker 中不要裸写 SQL；可复用数据库逻辑应放到 `database/repositories/*`。
- 大批量 SQLite 更新优先使用分组或批量写入，避免逐条 commit。
- 临时分析可使用 MCP SQLite 或只读 SQLite 连接；正式业务代码走 Repository。

常用检查：

```bash
cd trials-spider
python -m py_compile path/to/file.py
```

## trials-web-api 约定

- API 层保持轻量，只做参数接收和响应包装。
- 业务编排放到 `services/`。
- 单表查询和可复用数据访问放到 `app/database/repositories/`。
- 业务参数不要放到 Path 参数中，除非它确实是资源标识。
- GET 列表接口遵循统一分页和查询约定。
- 响应 Schema 字段应补充 `description`，方便 Swagger 展示。
- 数据库结构变更遵循 Code First：模型、注册导入、迁移、升级、MCP 校验。

常用检查：

```bash
cd trials-web-api
pytest
```

## trials-web-admin 约定

- 遵循现有 `ele-admin-plus` 页面结构。
- 列表页保持表格、筛选、工具栏、弹框职责一致。
- 带保存、删除、提交等行为的弹框组件，应在组件内部管理接口调用、loading、成功提示和关闭事件。
- `src/api/**` 下的模型字段和接口函数应写清楚注释。

常用检查：

```bash
cd trials-web-admin
npm run lint
npm run build
```

## trials-cfdi-captcha 约定

- `src/workers` 下每个 Worker 文件只暴露一个对外函数 `worker(...)`。
- 内部辅助函数放在模块顶层，函数名以下划线 `_` 开头。
- 不要在 `worker(...)` 内部嵌套定义辅助函数。
- 修改 Worker 文件时，优先使用项目提供的 Worker 规则检查脚本。

## 验证要求

完成修改后，运行与变更范围最匹配的最小验证：

- Python 类型：`python scripts/pyrefly_check.py`（或 `--module <子项目>`）
- Python 语法：`python -m py_compile ...`
- 后端行为：相关 `pytest`
- 前端行为：`npm run lint` 或 `npm run build`
- 数据库相关：分析用 MCP 或只读查询；业务代码走 Repository。

如果因为缺少依赖、工具不可用或环境限制无法运行检查，需要在最终回复中明确说明原因。
