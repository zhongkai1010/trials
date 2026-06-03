# trials 脚本目录

各子项目的启动、运维、工具脚本集中在 `scripts/` 目录下。

脚本会自动 `cd` 到对应子模块根目录，可在 monorepo 根目录直接调用。

---

## 目录概览

| 目录                           | 对应子模块          | 说明                     |
| ------------------------------ | ------------------- | ------------------------ |
| [spider/](spider/)             | trials-spider       | 各站点 Worker 启动脚本   |
| [web-api/](web-api/)           | trials-web-api      | API 服务启动、表结构导出 |
| [web-admin/](web-admin/)       | trials-web-admin    | 前端开发服务器启动       |
| [cfdi-captcha/](cfdi-captcha/) | trials-cfdi-captcha | Conda 环境、PyTorch 安装 |
| [glob-pythonw/](glob-pythonw/) | trials-spider       | pythonw 无窗口后台运行   |

根目录 [ruff_format.bat](ruff_format.bat) 对全部 Python 子模块依次执行 `ruff format` 与 `ruff check --fix`。

---

## spider — 爬虫启动脚本

### CDE 药品审评

| 脚本                                       | 说明            |
| ------------------------------------------ | --------------- |
| `spider/cde/run_cde.bat`                   | 启动 CDE 主爬虫 |
| `spider/cde/run_cde_worker_1_accept.bat`   | 受理品种        |
| `spider/cde/run_cde_worker_7_priority.bat` | 优先审评        |
| `spider/cde/run_cde_worker_9_problem.bat`  | 问题解答        |
| `spider/cde/run_cde_worker_10_default.bat` | 默认页          |
| `spider/cde/run_cde_worker_11_market.bat`  | 上市药品        |
| `spider/cde/run_cde_worker_15_drug.bat`    | 药品名称        |

### 其他站点

| 脚本                                       | 说明                |
| ------------------------------------------ | ------------------- |
| `spider/cde_trial/run_cde_trial.bat`       | CDE 临床试验登记号  |
| `spider/cfdi/run_cfdi.bat`                 | CFDI 机构备案主爬虫 |
| `spider/cfdi/run_cfdi_worker_4_update.bat` | 机构更新            |
| `spider/cfdi/run_cfdi_worker_6_parser.bat` | 机构解析            |
| `spider/cfdi/run_cfdi_worker_14_merge.bat` | 机构合并            |
| `spider/chictr/run_chictr.bat`             | ChiCTR 试验注册     |
| `spider/company/run_company.bat`           | 申办方              |
| `spider/drug/run_drug.bat`                 | 药品主爬虫          |
| `spider/drug/run_drug_worker_1_cde.bat`    | 药品 CDE 来源       |
| `spider/ethic/run_ethic.bat`               | 伦理委员会主爬虫    |
| `spider/ethic/run_ethic_worker_1_cde.bat`  | 伦理委员会 CDE 来源 |
| `spider/institution/run_institution.bat`   | 机构名称清洗        |
| `spider/investigator/run_investigator.bat` | 研究者名称清洗      |
| `spider/region/run_regions.bat`            | 行政区划数据        |
| `spider/synchronize/run_synchronize.bat`   | 数据同步到 MySQL    |

---

## web-api / web-admin

| 脚本                                | 说明                       |
| ----------------------------------- | -------------------------- |
| `web-api/start.bat`                 | 启动 FastAPI 开发服务器    |
| `web-api/generate_table_design.bat` | 导出数据库表结构设计 Excel |
| `web-admin/dev.bat`                 | 启动管理后台开发服务器     |

---

## cfdi-captcha

| 脚本                                   | 说明                      |
| -------------------------------------- | ------------------------- |
| `cfdi-captcha/create-conda-env.bat`    | 创建 Conda 虚拟环境       |
| `cfdi-captcha/install-torch-cu124.bat` | 安装 CUDA 12.4 版 PyTorch |

---

## glob-pythonw — 无窗口后台运行

使用 `pythonw.exe` 启动爬虫 Worker，不弹出控制台窗口，适合定时任务调度。

| 脚本                                       | 说明       |
| ------------------------------------------ | ---------- |
| `glob-pythonw/run_cde_pythonw.bat`         | CDE 主爬虫 |
| `glob-pythonw/run_cde_trial_pythonw.bat`   | CDE 登记号 |
| `glob-pythonw/run_chictr_pythonw.bat`      | ChiCTR     |
| `glob-pythonw/run_company_pythonw.bat`     | 申办方     |
| `glob-pythonw/run_drug_pythonw.bat`        | 药品       |
| `glob-pythonw/run_ethic_pythonw.bat`       | 伦理委员会 |
| `glob-pythonw/run_institution_pythonw.bat` | 机构       |
| `glob-pythonw/run_regions_pythonw.bat`     | 行政区划   |
| `glob-pythonw/run_synchronize_pythonw.bat` | 数据同步   |

---

## 使用示例

```bat
REM 格式化全部代码
scripts\ruff_format.bat

REM 启动 API
scripts\web-api\start.bat

REM 运行 CDE 爬虫
scripts\spider\cde\run_cde.bat

REM 创建 Conda 环境
scripts\cfdi-captcha\create-conda-env.bat
```
