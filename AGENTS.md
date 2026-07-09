# AGENTS.md

本文件是 AI 编码助手进入本 monorepo 时的项目入口说明。处理任务前，请先阅读与当前目录和任务相关的本地规则，保持修改范围克制，并优先沿用项目已有模式。

## 项目目录

- `trials-spider/`：Python 爬虫、数据清洗 Worker、SQLite 数据处理。
- `trials-web-api/`：FastAPI 后端服务。
- `trials-web-admin/`：Vue 管理端。
- `trials-web-template/`：ele-admin 前端模板与组件参考，供 `trials-web-admin` 页面开发时对照组件用法。
- `trials-cfdi-captcha/`：CFDI 验证码识别相关工具。
- `.agents/`：面向 AI 助手的规则、技能和 MCP 配置。
- `data/`：本地 SQLite 数据库与生成数据文件。

## 规则与技能读取策略

修改代码前，只读取与当前任务最相关的 `.agents/` 规则或技能：

- 涉及 **任意 Python 子项目**（`trials-spider/`、`trials-web-api/`、`trials-cfdi-captcha/`）：
  - 编写或修改 `.py` 时读取 `.agents/rules/trials-python-style.md`（注释与类型注解规范）。
- 涉及 `trials-spider/**`：
  - 修改 Worker 时读取 `.agents/skills/trials-spider-workers-structure/SKILL.md`。
  - 修改数据库访问时读取 `.agents/skills/trials-spider-sqlite/SKILL.md`。
- 涉及 `trials-web-api/**`：
  - 修改 `app/services/**/*_service.py` 时读取 `.agents/rules/trials-web-api-services-style.md`。
  - 修改 `app/database/repositories/**/*.py` 时读取 `.agents/rules/trials-web-api-repositories-style.md`。
  - 按需读取 API 设计、数据库设计、FastAPI 结构、Service 层、日志规范等技能。
- 涉及 `trials-web-admin/**`：
  - 新增或修改表格列、操作列、toolbar 按钮、行操作按钮时，读取 `.agents/skills/trials-web-admin-table-page-standard/references/table-columns-actions.md`。
  - 新建或改造列表页骨架（ele-page/ele-card/ele-alert/搜索区）时，读取 `.agents/skills/trials-web-admin-table-page-standard/references/layout-and-search.md`。
  - 新建或修改带保存/删除/提交行为的弹框组件时，读取 `.agents/skills/trials-web-admin-dialog-component-standard/SKILL.md`。
  - 新增或修改 `src/api/**` 接口函数与模型时，读取 `.agents/skills/trials-web-admin-api-model-standard/SKILL.md`。
  - 使用 ele-admin / ele-admin-plus 组件时，可参考 `trials-web-template/**` 中的模板写法与组件示例。
  - **注意**：现有代码可能不完全符合规范，改动时应以规范为准，而非盲目跟随周边代码。
- 涉及 `trials-web-template/**`：
  - 默认作为前端模板参考目录；除非用户明确要求，不把模板项目中的示例代码直接改成业务代码。
- 涉及 `trials-cfdi-captcha/**`：
  - 读取 `.agents/skills/trials-cfdi-captcha-worker-development/SKILL.md`。

不要默认展开所有技能文件。只读取当前任务需要的内容。

## 通用要求

- 不修改与当前任务无关的文件。
- 不回滚用户已有改动，除非用户明确要求。
- 不执行破坏性 git 或文件系统命令。
- 搜索优先使用 `rg`。
- 优先使用仓库已有模式、工具函数和 Repository。
- Python 改动须满足注释与类型注解规范（见 `.agents/rules/trials-python-style.md`）；完成后运行 `python scripts/utils/pyrefly_check.py` 或对应子模块检查。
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
- 使用 ele-admin / ele-admin-plus 组件时，优先参考 `trials-web-admin` 已有页面；现有项目没有合适示例时，再参考 `trials-web-template`。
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

- Python 类型：`python scripts/utils/pyrefly_check.py`（或 `--module <子项目>`）
- Python 语法：`python -m py_compile ...`
- 后端行为：相关 `pytest`
- 前端行为：`npm run lint` 或 `npm run build`
- 数据库相关：分析用 MCP 或只读查询；业务代码走 Repository。

如果因为缺少依赖、工具不可用或环境限制无法运行检查，需要在最终回复中明确说明原因。

## 任务执行流程

处理任何任务前，按以下流程推进，避免无效往返与重复返工：

### 1. 理解需求与澄清

- 先通读用户请求，识别任务类型（修 Bug / 加功能 / 重构 / 调研 / 写文档）。
- 对模糊指令（如"优化一下"、"看看有什么问题"），先用 `AskUserQuestion` 确认范围与目标，避免一次性改太多。
- 涉及多个可选项时（如方案 A/B/C），先用 `AskUserQuestion` 让用户决策，再动手。
- **不确定时必须先提问，不要在不确定的情况下乱写**：包括但不限于——
  - 不确定要改哪些文件、改哪些函数；
  - 不确定某段代码的业务意图或设计原因；
  - 不确定某个改动是否会破坏其他模块；
  - 不确定该用哪种方案（多种实现路径）；
  - 不确定用户的真实诉求（字面 vs. 意图）。

  以上情况一律先用 `AskUserQuestion` 提问澄清，**严禁基于猜测直接动手改代码**。猜测式改动往往偏离用户意图、引入回归风险，返工成本远高于一次提问。

### 2. 探索与读取规则

- 按本文件"规则与技能读取策略"读取最相关的 `.agents/` 规则或技能，不要默认展开全部。
- 修改代码前，必须先 `Read` 目标文件，理解上下文与周边模式。
- 搜索代码用 `Grep` / `Glob` / `SearchCodebase`；优先用具体的关键词，避免过宽检索。
- 复杂或跨模块的调研用 `Task` 子代理（`subagent_type=search`），避免主上下文被大量搜索结果淹没。

### 3. 制定改动计划

- 改动范围克制：只改与任务直接相关的文件，不夹带"顺手优化"。
- 不新增无必要的文件、抽象、配置项。
- 涉及多文件改动时，先列计划（口头或 TodoWrite），再按顺序执行。
- 对可能影响行为的大改动，先用 `AskUserQuestion` 与用户对齐方案。
- **方案不明确时不要自行拍板**：若存在多种合理实现路径、或改动会触及未在用户请求中明确提到的模块，必须先提问确认，不要替用户做决定。

### 4. 实施改动

- 严格按"工具使用规范"操作 Edit/Write，减少失败与误改。
- 每个文件改完后，立即用 `Read` 复核改动是否符合预期。
- 多文件改动可并行 Read（提升效率），但 Edit 同一文件应串行。

### 5. 验证与确认

- 按本文件"验证要求"运行最小验证（py_compile / pyrefly / pytest / lint / build）。
- 验证失败时，先定位原因再修复，不要盲目重试。
- 任务完成后，向用户汇报：改了什么、验证结果、剩余风险或待办。
- 不主动 `git commit` 或 `git push`，除非用户明确要求。

## 工具使用规范

### Read（读取文件）

- **Edit 前必须 Read**：编辑任意文件前，必须先用 `Read` 工具读取该文件。`Grep` / `SearchCodebase` 的结果**不被 Edit 工具认可**，仍需单独 Read。
- **连续编辑同一文件时**：每次 `Edit` 成功后，下一次 `Edit` 同一文件前，应重新 `Read` 相关行段，避免因文件内容已变化导致 old_string 匹配失败。
- **跨文件 Edit 后**：编辑过其他文件后，原文件的"已读"状态可能失效，再次 Edit 前需重新 Read。

### Edit（编辑文件）

- **old_string 必须唯一**：若 `old_string` 在文件中多次出现，Edit 会报 `Found N matches`。此时应扩展 old_string 的上下文（前后多带几行），让匹配唯一。
- **遇到 `Found N matches`**：要么扩大上下文重新 Edit，要么确认是否真的是"全部替换"场景，使用 `replace_all: true`。
- **避免误删/误改**：old_string 要带足够上下文，不要只写一两行通用代码（如 `return`、`pass`、空行），极易误匹配。
- **编辑失败不要盲目重试**：如果同一个 Edit 失败 2 次以上，应停下来重新 Read 文件、重新构造 old_string，而不是反复尝试同样的输入。
- **不要用 Edit 做大批量重命名**：跨多文件的统一重命名，优先用 `Task` 子代理配合脚本处理，或确认后用 `replace_all`。

### Write（创建/覆盖文件）

- **不主动创建文档**：不主动新建 `*.md`、`README.md`，除非用户明确要求。
- **优先 Edit 而非 Write**：对已存在的文件，优先用 `Edit` 做局部修改，不要用 `Write` 整体覆盖（会丢失原有格式与历史改动痕迹）。
- **Write 前必须 Read**：对已存在的文件用 `Write` 覆盖前，必须先 `Read` 一次。

### Grep / Glob / SearchCodebase（搜索）

- **精确搜索优先**：知道符号名/字符串时用 `Grep`；知道文件名模式用 `Glob`；语义模糊的调研用 `SearchCodebase`。
- **不要用 RunCommand 跑 grep/find**：这些已被 `Grep` / `Glob` 工具替代，且 PowerShell 的 grep/find 行为与 Linux 不同。
- **多关键词并行检索**：无依赖的多个搜索可并行调用，提升效率。

### RunCommand（执行命令）

- **仅用于系统命令**：构建、测试、git、依赖安装等必须用 RunCommand。读/写/搜文件用专用工具，不要用 `cat` / `sed` / `awk` / `find`。
- **PowerShell 语法**：本环境为 PowerShell，不支持 `tail` / `grep` 等 Unix 命令；管道和引号规则也不同，注意适配。
- **避免破坏性命令**：未经用户许可，不执行 `git push --force`、`reset --hard`、`checkout .`、`rm -rf`、`DROP TABLE` 等。
- **不主动 commit/push**：除非用户明确要求。
- **长命令拆分**：复杂命令可分步执行，避免一行超长命令难以调试。

### Task（子代理）

- **适用场景**：跨模块调研、批量改动、产出大量中间结果不需要留在主上下文的任务。
- **不重复子代理工作**：委托给子代理的调研，不要在主代理再搜一遍。
- **提供完整上下文**：子代理看不到主对话历史，调用时需提供充分的任务描述、文件路径、规范引用。
- **并行调用**：无依赖的多个子任务可在同一条消息中并行启动。

## 禁止行为

以下行为在任何情况下都不应发生：

### 代码层面

- **不夹带改动**：不修改与当前任务无关的文件、函数、变量。
- **不主动重构**：Bug 修复不附带"顺手清理周边代码"，新功能不附带"顺手抽象基类"。
- **不创建无必要文件**：不新建临时脚本、临时文档、占位模块。
- **不裸写 SQL**：Worker 中不直接 `session.execute("SELECT ...")`，复用逻辑放 Repository。
- **不绕过 Repository**：业务代码不走 ORM/Repository 而直接拼 SQL，违反分层约定。
- **不回滚用户改动**：除非用户明确要求，不撤销用户已有的 commit 或工作区改动。
- **不删除报错代码**：类型检查/测试报错时，优先修复根因，不要靠删除代码"消除"报错。
- **不在不确定时乱写**：对需求范围、代码意图、方案选择、影响面任一存在不确定时，必须先用 `AskUserQuestion` 提问，严禁基于猜测直接改代码。

### 工具层面

- **不用 RunCommand 读写文件**：文件操作必须用 Read/Write/Edit/Grep/Glob。
- **不盲目重试失败的工具调用**：同一调用失败 2 次以上，应分析原因再调整方法，不要重复尝试相同输入。
- **不在未 Read 的情况下 Edit**：会触发 `File has not been read yet` 错误。
- **不用空 old_string**：old_string 不能为空，也不能与 new_string 完全相同。

### Git 层面

- **不主动 commit**：不主动 `git add` / `git commit`，除非用户明确要求。
- **不主动 push**：不主动 `git push`，不主动设置 upstream。
- **不执行破坏性 git 命令**：`push --force`、`reset --hard`、`checkout .`、`clean -f`、`branch -D` 等未经许可不执行。
- **不修改 git config**：不主动 `git config user.name` 等。
- **不 force push 到主分支**：即使用户要求，也应先警告。

### 数据库层面

- **不在业务代码中裸连数据库**：业务代码必须走 Repository；临时分析可用 MCP SQLite 或只读连接。
- **不执行破坏性 SQL**：`DROP TABLE` / `TRUNCATE` / `DELETE FROM` 无 WHERE 等未经许可不执行。
- **不绕过 Code First 流程改表**：表结构变更须遵循"模型 → 注册导入 → 迁移 → 升级 → MCP 校验"。

## 失败处理与自我修正

- **工具失败时**：先看错误信息（如 `File has not been read yet` / `Found N matches` / `old_string not found`），按错误类型调整策略，不要反复重试同样输入。
- **验证失败时**：先定位失败根因（编译错误 / 类型错误 / 测试失败），优先修复根因；不要靠删除测试或注释代码来"通过"。
- **不确定时**：用 `AskUserQuestion` 向用户确认，不要基于猜测大刀阔斧改动。
- **任务卡住时**：连续 3 次尝试无进展，应停下来向用户汇报当前状态与卡点，请求方向指引，而不是继续盲目尝试。
