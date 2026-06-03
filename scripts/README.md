# trials 脚本目录

各子项目的启动脚本、工具脚本集中在 monorepo 根目录 `scripts/`，按子库分目录。

在 **trials 根目录** 或对应子模块根目录开发时，请从本目录调用脚本；脚本内部会自动 `cd` 到正确的子模块根目录。

## 目录

| 目录 | 子模块 | 说明 |
|------|--------|------|
| [cfdi-captcha/](cfdi-captcha/) | trials-cfdi-captcha | Conda 环境、PyTorch 安装 |
| [spider/](spider/) | trials-spider | Worker 启动 bat、迁移脚本等 |
| [web-admin/](web-admin/) | trials-web-admin | 前端 dev、OpenAPI 模型同步 |
| [web-api/](web-api/) | trials-web-api | 服务启动、表结构导出 |

根目录 [ruff_format.bat](ruff_format.bat) 对 `trials-cfdi-captcha`、`trials-spider`、`trials-web-api` 依次执行 `ruff format` 与 `ruff check --fix`。

## 示例

```bat
scripts\ruff_format.bat
scripts\spider\cde\run_cde.bat
scripts\web-api\start.bat
scripts\cfdi-captcha\create-conda-env.bat
```

```bash
python scripts/spider/company/migrate_trials_company_name_unique_key.py
node scripts/web-admin/sync-region-model-from-openapi.cjs
```
