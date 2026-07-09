# trials 脚本目录

各子项目的启动、运维、工具脚本集中在 `scripts/` 目录下。

- **`scripts/` 根目录**：仅保留可直接双击或命令行执行的 `.bat` 入口。
- **`scripts/utils/`**：根目录 bat 对应的 Python 实现，以及 Agent 适配层同步脚本。
- **`scripts/<子项目>/`**：各子模块专属启动脚本；多数会自动 `cd` 到对应子模块根目录。

可在 monorepo 根目录直接调用，例如 `scripts\dev_all.bat`。

---

## 目录概览

| 目录 | 对应子模块 | 说明 |
| --- | --- | --- |
| [utils/](utils/) | — | 根目录 bat 的 Python 实现 |
| [trials-spider/](trials-spider/) | trials-spider | 各站点 Worker 启动脚本 |
| [trials-spider-runner/](trials-spider-runner/) | trials-spider-runner | 任务执行器启动 |
| [trials-web-api/](trials-web-api/) | trials-web-api | API 服务启动、表结构导出 |
| [trials-web-admin/](trials-web-admin/) | trials-web-admin | 前端开发服务器启动 |
| [trials-cfdi-captcha/](trials-cfdi-captcha/) | trials-cfdi-captcha | Conda 环境、PyTorch 安装 |
| [global-pythonw/](global-pythonw/) | trials-spider | pythonw 无窗口后台运行 |

---

## 根目录 bat（monorepo 级工具）

| 脚本 | 说明 | Python 实现 |
| --- | --- | --- |
| [dev_all.bat](dev_all.bat) | 一次启动 API、前端、任务执行器（Windows Terminal 单窗口 3 标签） | [utils/dev_all.py](utils/dev_all.py) |
| [init_databases.bat](init_databases.bat) | 交互式初始化与校验 `data/` 下全部 SQLite 库 | [utils/init_databases.py](utils/init_databases.py) |
| [pyrefly_check.bat](pyrefly_check.bat) | 依次对 trials-spider、trials-web-api、trials-cfdi-captcha、trials-spider-runner 执行 Pyrefly 类型检查 | [utils/pyrefly_check.py](utils/pyrefly_check.py) |
| [ruff_format.bat](ruff_format.bat) | 对全部 Python 子模块依次执行 `ruff format` 与 `ruff check --fix` | — |

### utils/ 脚本说明

| 脚本 | 说明 |
| --- | --- |
| [utils/dev_all.py](utils/dev_all.py) | 本地开发栈一键启动；优先 Windows Terminal，回退为 3 个 cmd 窗口 |
| [utils/init_databases.py](utils/init_databases.py) | 按 trials-spider ORM 模型对齐 SQLite 表结构 |
| [utils/pyrefly_check.py](utils/pyrefly_check.py) | 各子项目使用自己的 `pyproject.toml` 中 `[tool.pyrefly]` 配置；支持 `--module`、`--report scripts/reports/pyrefly.txt`、`--quiet` 等 |
| [utils/sync_agent_adapters.py](utils/sync_agent_adapters.py) | 将 `.agents/` 规则同步到 `.cursor/`、`.trae/` 适配入口；`--check` 仅检查是否过期 |

直接调用 Python（等效于 bat）：

```bat
python scripts\utils\dev_all.py
python scripts\utils\init_databases.py
python scripts\utils\pyrefly_check.py --module trials-web-api
python scripts\utils\sync_agent_adapters.py --check
```

---

## trials-spider — 爬虫启动脚本

### CDE 药品审评

| 脚本                                                        | 说明               |
| ----------------------------------------------------------- | ------------------ |
| `trials-spider/cde/run_cde.bat`                             | 启动 CDE 主爬虫    |
| `trials-spider/cde/run_cde_worker_1_accept.bat`             | 受理品种           |
| `trials-spider/cde/run_cde_worker_2_accept_review.bat`      | 审评进度           |
| `trials-spider/cde/run_cde_worker_3_review_new.bat`         | 新报品种公示       |
| `trials-spider/cde/run_cde_worker_4_review_supplement.bat`  | 补充申请公示       |
| `trials-spider/cde/run_cde_worker_5_review_direct.bat`      | 直接审批公示       |
| `trials-spider/cde/run_cde_worker_6_consultation.bat`       | 附条件批准公示     |
| `trials-spider/cde/run_cde_worker_7_priority.bat`           | 优先审评           |
| `trials-spider/cde/run_cde_worker_8_breakthrough.bat`       | 突破性治疗         |
| `trials-spider/cde/run_cde_worker_9_problem.bat`            | 共性问题公示       |
| `trials-spider/cde/run_cde_worker_10_default.bat`           | 临床试验默示许可   |
| `trials-spider/cde/run_cde_worker_11_market_drug.bat`       | 上市药品目录       |
| `trials-spider/cde/run_cde_worker_12_material_api.bat`      | 原料药登记         |
| `trials-spider/cde/run_cde_worker_13_material_certificate.bat` | 药用辅料登记       |
| `trials-spider/cde/run_cde_worker_14_material_package.bat` | 药包材登记         |
| `trials-spider/cde/run_cde_worker_15_drug.bat`              | 化学药品目录       |
| `trials-spider/cde/run_cde_worker_16_conditional.bat`       | 附条件批准         |
| `trials-spider/cde/run_cde_worker_17_timeline_accept.bat`   | 受理号时间线       |
| `trials-spider/cde/run_cde_worker_18_timeline_company.bat`  | 企业时间线         |

### CDE 临床试验登记

| 脚本                                                          | 说明               |
| ------------------------------------------------------------- | ------------------ |
| `trials-spider/cde_trial/run_cde_trial.bat`                   | 主爬虫             |
| `trials-spider/cde_trial/run_cde_trial_worker_1_scraper.bat`  | 抓取               |
| `trials-spider/cde_trial/run_cde_trial_worker_2_update.bat`   | 更新               |
| `trials-spider/cde_trial/run_cde_trial_worker_3_erratum.bat`  | 勘误               |
| `trials-spider/cde_trial/run_cde_trial_worker_4_parser.bat`   | 解析               |
| `trials-spider/cde_trial/run_cde_trial_worker_5_institution.bat` | 试验机构         |
| `trials-spider/cde_trial/run_cde_trial_worker_6_investigator.bat` | 试验研究者       |
| `trials-spider/cde_trial/run_cde_trial_worker_7_sponsor.bat`  | 申办方             |
| `trials-spider/cde_trial/run_cde_trial_worker_8_drug.bat`     | 试验药物           |
| `trials-spider/cde_trial/run_cde_trial_worker_9_ethics.bat`   | 伦理审查           |
| `trials-spider/cde_trial/run_cde_trial_worker_11_archive.bat` | 归档               |
| `trials-spider/cde_trial/run_cde_trial_worker_12_unregister.bat` | 注销             |
| `trials-spider/cde_trial/run_cde_trial_worker_13_compare.bat` | 对比               |

### CFDI

| 脚本                                                      | 说明           |
| --------------------------------------------------------- | -------------- |
| `trials-spider/cfdi/run_cfdi.bat`                         | 主爬虫         |
| `trials-spider/cfdi/run_cfdi_worker_1_scraper.bat`        | 抓取           |
| `trials-spider/cfdi/run_cfdi_worker_2_unregister.bat`     | 注销           |
| `trials-spider/cfdi/run_cfdi_worker_3_specialty.bat`      | 备案专业目录   |
| `trials-spider/cfdi/run_cfdi_worker_4_investigator.bat`   | 研究者         |
| `trials-spider/cfdi/run_cfdi_worker_5_inspection.bat`     | 监督检查       |
| `trials-spider/cfdi/run_cfdi_worker_6_institution_statistics.bat` | 机构统计 |
| `trials-spider/cfdi/run_cfdi_worker_7_specialty_statistics.bat`   | 专业统计 |

### ChiCTR

| 脚本                                                           | 说明           |
| -------------------------------------------------------------- | -------------- |
| `trials-spider/chictr/run_chictr.bat`                          | 主爬虫         |
| `trials-spider/chictr/run_chictr_worker_1_scraper.bat`         | 抓取           |
| `trials-spider/chictr/run_chictr_worker_2_download.bat`        | 下载           |
| `trials-spider/chictr/run_chictr_worker_3_parser.bat`          | 解析           |
| `trials-spider/chictr/run_chictr_worker_4_institution.bat`     | 试验机构       |
| `trials-spider/chictr/run_chictr_worker_5_investigator.bat`    | 试验研究者     |
| `trials-spider/chictr/run_chictr_worker_6_ethics.bat`          | 伦理委员会     |
| `trials-spider/chictr/run_chictr_worker_7_disease.bat`         | 目标疾病       |
| `trials-spider/chictr/run_chictr_worker_8_archive.bat`         | 归档           |
| `trials-spider/chictr/run_chictr_worker_9_change_scraper.bat`  | 变更抓取       |
| `trials-spider/chictr/run_chictr_worker_10_change_download.bat` | 变更下载       |
| `trials-spider/chictr/run_chictr_worker_11_change_parser.bat`  | 变更解析       |
| `trials-spider/chictr/run_chictr_worker_12_status_check.bat`   | 状态检查       |

### 其他业务

| 脚本                                                      | 说明             |
| --------------------------------------------------------- | ---------------- |
| `trials-spider/company/run_company.bat`                   | 申办方主爬虫     |
| `trials-spider/company/run_company_worker_13_cde_trial_sponsor_statistics.bat` | CDE 试验申办方统计 |
| `trials-spider/drug/run_drug.bat`                         | 药品主爬虫       |
| `trials-spider/ethic/run_ethic.bat`                       | 伦理委员会主爬虫 |
| `trials-spider/institution/run_institution.bat`           | 机构名称清洗     |
| `trials-spider/institution/run_institution_worker_15_cde_trial_institution_statistics.bat` | CDE 试验机构统计 |
| `trials-spider/investigator/run_investigator.bat`         | 研究者名称清洗   |
| `trials-spider/investigator/run_investigator_worker_13_cde_trial_investigator_statistics.bat` | CDE 试验研究者统计 |
| `trials-spider/region/run_regions.bat`                    | 行政区划数据     |
| `trials-spider/synchronize/run_synchronize.bat`           | 数据同步到 MySQL |

---

## trials-web-api / trials-web-admin / trials-spider-runner

| 脚本 | 说明 |
| --- | --- |
| `trials-web-api/start.bat` | 启动 FastAPI 开发服务器 |
| `trials-web-api/generate_table_design.bat` | 导出数据库表结构设计 Excel |
| `trials-web-admin/dev.bat` | 启动管理后台开发服务器 |
| `trials-web-admin/prettier-format.bat` | Prettier 代码格式化 |
| `trials-spider-runner/start.bat` | 启动任务执行器 |

本地联调可优先使用根目录 [dev_all.bat](dev_all.bat) 一次启动 API、前端与执行器。

---

## trials-cfdi-captcha

| 脚本                                                  | 说明                      |
| ----------------------------------------------------- | ------------------------- |
| `trials-cfdi-captcha/create-conda-env.bat`            | 创建 Conda 虚拟环境       |
| `trials-cfdi-captcha/install-torch-cu124.bat`         | 安装 CUDA 12.4 版 PyTorch |

---

## global-pythonw — 无窗口后台运行

使用 `pythonw.exe` 启动爬虫，不弹出控制台窗口，适合定时任务调度。

| 脚本                                              | 说明                 |
| ------------------------------------------------- | -------------------- |
| `global-pythonw/run_cde_pythonw.bat`              | CDE 主爬虫           |
| `global-pythonw/run_cde_trial_pythonw.bat`        | CDE 登记号           |
| `global-pythonw/run_cde_trial_worker_1_scraper_pythonw.bat` | CDE 登记号抓取 |
| `global-pythonw/run_cfdi_worker_1_scraper_pythonw.bat`     | CFDI 抓取       |
| `global-pythonw/run_chictr_pythonw.bat`           | ChiCTR               |
| `global-pythonw/run_company_pythonw.bat`          | 申办方               |
| `global-pythonw/run_drug_pythonw.bat`             | 药品                 |
| `global-pythonw/run_ethic_pythonw.bat`            | 伦理委员会           |
| `global-pythonw/run_institution_pythonw.bat`      | 机构                 |
| `global-pythonw/run_investigator_pythonw.bat`     | 研究者               |
| `global-pythonw/run_regions_pythonw.bat`          | 行政区划             |
| `global-pythonw/run_synchronize_pythonw.bat`      | 数据同步             |
| `global-pythonw/manage_pythonw.ps1`               | 进程管理（查看/终止）|

---

## 使用示例

```bat
REM 本地开发栈（API + 前端 + 执行器）
scripts\dev_all.bat

REM 类型检查
scripts\pyrefly_check.bat
scripts\pyrefly_check.bat --module trials-web-api

REM 初始化 SQLite 数据库
scripts\init_databases.bat

REM 格式化全部 Python 代码
scripts\ruff_format.bat

REM 单独启动各服务
scripts\trials-web-api\start.bat
scripts\trials-web-admin\dev.bat
scripts\trials-spider-runner\start.bat

REM 运行 CDE 爬虫
scripts\trials-spider\cde\run_cde.bat

REM 同步 Agent 适配层（修改 .agents/ 后）
python scripts\utils\sync_agent_adapters.py

REM 创建 Conda 环境
scripts\trials-cfdi-captcha\create-conda-env.bat
```
