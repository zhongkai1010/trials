# trials-monorepo Skills 读取策略

读取 skills 时，只读取与当前任务最相关的 skill，不要默认展开所有 skill 文件。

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
  - 按需读取表格页面、弹框组件、API 模型定义等技能。
  - 使用 ele-admin / ele-admin-plus 组件时，可参考 `trials-web-template/**` 中的模板写法与组件示例。
- 涉及 `trials-web-template/**`：
  - 默认作为前端模板参考目录；除非用户明确要求，不把模板项目中的示例代码直接改成业务代码。
- 涉及 `trials-cfdi-captcha/**`：
  - 读取 `.agents/skills/trials-cfdi-captcha-worker-development/SKILL.md`。

不要默认展开所有技能文件。只读取当前任务需要的内容。
