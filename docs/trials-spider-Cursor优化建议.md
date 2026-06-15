# trials 项目整体分析与优化建议报告

基于对 monorepo 四个子项目（`trials-spider`、`trials-web-api`、`trials-web-admin`、`trials-cfdi-captcha`）的代码结构、配置与文档的梳理，以下是整体评估与优先级建议。

---

## 一、项目概况

| 维度 | 现状 |
|------|------|
| **定位** | 中国临床试验数据采集 → SQLite 清洗 → MySQL 同步 → Web 查询展示 |
| **规模** | Spider 约 **123 个 Worker**；Web API **75+ 路由文件**、**30 条 Alembic 迁移**；Admin **284 个 Vue 页面** |
| **数据流** | Playwright 爬虫 → SQLite（`trials-spider/database`）→ `synchronize/` 按 `sync_guid` 增量插入 MySQL → FastAPI 提供查询 |
| **成熟度** | 数据采集与后端 API 较完整；前端业务页与 API 覆盖存在明显缺口；工程化（CI/测试/部署）偏弱 |

整体架构清晰，分层合理（Spider：Worker + Repository；API：Router → Service → Repository；Admin：api + views）。主要问题集中在**双端模型重复维护**、**前后端不一致**、**同步策略局限**和**工程基础设施缺失**。

---

## 二、各模块评估

### 1. trials-spider（数据采集）— 强项与短板

**已做得好的地方：**

- `BaseWorker` 已在绝大多数 Worker 中落地（配置加载、步骤日志、线程池、结果汇总），比 `docs/spider/optimization-plan.md` 中描述的「待提取」状态更进了一步。
- Repository 层迁移基本完成，`database/repositories/` 统一了 SQLite 访问。
- 按业务域拆分（cde / cde_trial / chictr / cfdi / company / drug 等）结构清晰。
- 有约 **33 个测试文件**，以页面可访问性、解析逻辑为主。

**需要关注的问题：**

| 问题 | 说明 |
|------|------|
| **`database` 拼写错误** | 全项目 180+ 处引用，已成事实标准；新成员易困惑，长期可考虑别名迁移 |
| **清洗 Worker 高度重复** | company / institution / investigator / ethic 等仍有相近的 `cn_pure`、`eng_pure`、`none_lang`、`cn_eng_mixed`、`name_noise`、`group_merge` 等 Worker 链；drug 已移除 `name_noise`，维护时需按应用区分 |
| **部分清洗逻辑未实现** | 如 `drug/utils/name_cn_pure.py`、`ethic/utils/name_eng_pure.py` 等仍为 TODO 占位 |
| **同步仅 INSERT、不 UPDATE** | `sync_one_table` 按 `sync_guid` 去重后只插入新行，源数据变更不会回写 MySQL |
| **Python 版本与风格不统一** | Spider 要求 `>=3.9`，Ruff line-length=120；Web API 目标 py312、line-length=200 |
| **文档中的优化项部分过时** | optimization-plan 仍写「Repository 待迁移」「BaseWorker 待提取」，与实际代码不符 |

### 2. trials-web-api（后端）— 架构成熟，生产就绪度不足

**已做得好的地方：**

- FastAPI 分层规范：中间件（鉴权、操作日志、请求追踪）、全局异常、OpenAPI Bearer、RBAC、Alembic 迁移。
- 业务 API 覆盖面广：CDE 审评 17 个子表、CDE 试验、ChiCTR、CFDI、标准实体（机构/研究者/企业/药品/伦理）等。
- Service 层拆分细致，种子数据（菜单/角色/用户）可自动初始化。

**需要关注的问题：**

| 问题 | 严重度 | 说明 |
|------|--------|------|
| **依赖清单不完整** | 高 | `requirements.txt` 缺少 `aiomysql` / `pymysql`，但默认 `DATABASE_URL` 使用 MySQL，异步引擎会转为 `mysql+aiomysql://` |
| **JWT 默认密钥硬编码** | 高 | `settings.py` 中有超长默认 `jwt_secret_key`，注释虽提醒生产环境覆盖，但存在误部署风险 |
| **启动时 `create_all`** | 中 | `lifespan.py` 每次启动执行 `BaseModel.metadata.create_all`，与 Alembic 并存，生产环境可能掩盖迁移问题 |
| **无自动化测试** | 中 | `tests/` 几乎为空，无 pytest 配置 |
| **无 CI/CD** | 中 | 无 `.github/workflows`、无 Dockerfile |
| **`pyproject.toml` 仅含 Ruff** | 低 |  unlike spider，缺少 `[project]` 元数据与 `requires-python` |

### 3. trials-web-admin（前端）— 模板代码占比高，业务覆盖不足

**已做得好的地方：**

- 基于 EleAdmin Plus，系统管理（用户/角色/菜单/字典/日志）完整。
- 核心业务页已有：CDE 试验、ChiCTR、CFDI、区域、标准机构/研究者等。
- API 层 TypeScript 类型定义较规范。

**需要关注的问题：**

| 问题 | 严重度 | 说明 |
|------|--------|------|
| **CDE 试验 API 路径不一致** | 高 | 前端调用 `/admin/cde/trial/list`，后端注册为 `/admin/cde-trials/trial/list`（见下方对比） |
| **大量 Demo 页面未清理** | 中 | `views/extension/` 约 **134 个 Vue 文件**，占 views 总量近半，增加构建体积与认知负担 |
| **后端 API 无对应前端** | 中 | CDE 药品审评 17 个接口（`/admin/cde-reviews/*`）、企业/药品/伦理标准数据 API 均无业务页面与菜单 |
| **菜单种子与 API 不对齐** | 中 | 菜单仅有 trials 机构/研究者，无 company、drug、ethic、CDE 审评等入口 |

路径不一致示例：

```67:68:trials-web-api/app/routers/__init__.py
api_router.include_router(cde.router, prefix="/admin/cde-reviews", tags=["CDE药品审评"])
api_router.include_router(cde_trial.router, prefix="/admin/cde-trials", tags=["CDE试验登记"])
```

```22:24:trials-web-admin/src/api/cde/index.ts
export async function pageCDETrials(params?: CDETrialListQuery) {
  const res = await request.get<ApiResult<PageResult<CDETrialRead>>>(
    '/admin/cde/trial/list',
```

ChiCTR、CFDI 的前后端路径是一致的（`/admin/chictr/*`、`/admin/cfdi/*`），CDE 试验是例外，需优先核对是否已在某处做了网关重写，否则 CDE 相关页面可能无法正常工作。

### 4. trials-cfdi-captcha — 独立子系统

- YOLO + PaddleOCR 流水线，与 CFDI 爬虫配合，文档较完整。
- 与主 monorepo 耦合度低，可保持独立演进；建议明确版本与环境（Conda）在根 README 中的入口。

### 5. 跨模块：双份 ORM 模型

Spider（SQLite）与 Web API（MySQL）各自维护一套语义相同的模型，例如：

- Spider：`database/models/cde.py` — 经典 `Column` 风格，`String` 无长度
- API：`app/database/models/cde/cde_accept.py` — SQLAlchemy 2.0 `Mapped` + `SyncGuidMixin` + 字段长度约束

Alembic 迁移中多次出现 `fix_*_sync_column_types_from_spider` 类迁移，说明** schema 漂移是 recurring 问题**。根因是缺少单一 schema 来源（共享包或 codegen）。

---

## 三、数据流与同步策略

```mermaid
flowchart LR
    subgraph sources [数据源]
        CDE[CDE]
        CFDI[CFDI]
        ChiCTR[ChiCTR]
    end
    subgraph spider [trials-spider]
        Workers[Workers 采集/清洗]
        SQLite[(SQLite)]
    end
    subgraph sync [synchronize]
        SyncWorker[按 sync_guid 增量 INSERT]
    end
    subgraph web [trials-web-api]
        MySQL[(MySQL)]
        API[FastAPI]
    end
    subgraph admin [trials-web-admin]
        UI[管理后台]
    end
    sources --> Workers --> SQLite --> SyncWorker --> MySQL --> API --> UI
```

当前同步逻辑（`apps/synchronize/utils/sync.py`）：

- 全量扫描 SQLite → 查 MySQL 已有 `sync_guid` → **只插入新记录**
- **不支持 UPDATE**：源数据字段变更、纠错后不会更新线上库
- **不支持 DELETE**：下线/作废数据可能残留

对临床试验这类**会持续变更**的数据，长期需要 upsert（按业务主键或 `sync_guid` + `updated_at` 比较）策略。

---

## 四、优化建议（按优先级）

### P0 — 应立即处理

1. **修复前后端 API 路径对齐**
   - 统一 CDE 试验前缀：要么改前端为 `/admin/cde-trials/...`，要么改后端路由与 OpenAPI 文档。
   - 建议以**后端当前注册路径为准**，批量改 `src/api/cde/` 及注释。

2. **补全 Web API 依赖**
   - 在 `requirements.txt` 增加 `aiomysql`（异步运行时必需）、`pymysql`（Alembic/同步场景）。
   - 补充 `requires-python >=3.12`（或与 spider 统一策略）。

3. **消除生产安全隐患**
   - JWT 密钥、数据库密码：**默认值改为空或占位**，启动时校验缺失则 fail fast。
   - 生产环境禁用 `create_all`，仅依赖 `alembic upgrade head`。
   - 提供 `.env.example`，明确必填项。

4. **验证 CDE 试验等核心页面端到端可用**
   - 在修复路径后，对 menu 中已挂载的业务页做 smoke test。

### P1 — 短期（1–2 个迭代）

5. **补齐前后端功能缺口**

   | 后端已有 API | 前端/菜单状态 |
   |-------------|--------------|
   | `/admin/cde-reviews/*`（17 表） | 无页面、无菜单 |
   | `/admin/trials/companies/*` | 无页面、无菜单 |
   | `/admin/trials/drugs/*` | 无页面、无菜单 |
   | `/admin/trials/ethic-committees/*` | 无页面、无菜单 |
   | CFDI institution change / inspection | API 可能有，前端未覆盖 |

   建议按业务价值排序：CDE 审评查询 → 企业/药品标准数据 → 伦理委员会。

6. **同步模块支持 Upsert**
   - 在 `sync_one_table` 增加「`sync_guid` 存在且 `updated_at` 更新则 UPDATE」分支。
   - 或引入「全量替换分区」策略（按表/按批次）。

7. **建立 monorepo 级 CI**
   - Spider：`ruff check` + 关键解析/Repository 单测
   - Web API：`ruff check` + 少量 API 集成测试（auth + 1–2 业务 list）
   - Web Admin：`eslint` + `vue-tsc` + `build`
   - 可选：pre-commit 统一 Ruff/ESLint

8. **清理 Admin 模板代码**
   - 从路由/菜单中移除 `extension/`、`example/`、`list/` 等 EleAdmin 演示页，或移至独立 `demo` 分支。
   - 可显著减小包体与维护面。

### P2 — 中期架构优化

9. **共享 Schema 包（降低双模型维护成本）**
   - 抽取 `trials-schema` 或 `trials-models` 包：表名、字段、索引、`sync_guid` 约定。
   - Spider 与 API 各自适配层（SQLite sync / MySQL async），但字段定义单一来源。
   - 可配合 codegen 从 Spider models 生成 API migration 草案。

10. **抽象清洗 Worker 框架**
    - 将 company/drug/institution/investigator/ethic 的「名称清洗流水线」抽象为：
      - 通用 `CleansingPipeline`（步骤：normalize → cn_pure → eng_pure → match → merge）
      - 各实体仅提供字段映射与特殊规则
    - 补全 TODO 占位清洗逻辑，或明确标记为「跳过」而非空实现。

11. **Spider 浏览器层进一步统一**
    - optimization-plan 中的 `BrowserManager` 仍值得做：CDE/CFDI/ChiCTR 各自有 browser 工具，异常重启逻辑重复。

12. **可观测性**
    - Worker 级指标：页数、插入/跳过/错误、耗时（可先写结构化 JSON 日志，后续接 Prometheus）。
    - API 层：慢查询、同步任务状态（已有 `task` 模块，可扩展展示爬虫/sync 作业）。

### P3 — 长期

13. **部署标准化**：Docker Compose（MySQL + API + Admin + 可选 Redis）、环境分 dev/staging/prod。
14. **异步爬虫评估**：IO 密集场景可试点 `playwright.async_api`，但改动面大，建议在单 Worker 验证后再推广。
15. **修正 `database` 命名**：若团队接受一次性迁移成本，可通过 `database` 别名 + 渐进 deprecation 完成。

---

## 五、测试与文档现状

| 模块 | 测试 | 文档 |
|------|------|------|
| trials-spider | 33 个测试，偏集成/手工页面对接 | 较丰富（docs/spider、各 app docs） |
| trials-web-api | 几乎无 | Alembic 指南、部分 .cursor rules |
| trials-web-admin | 无 | 依赖 EleAdmin 官方文档 |
| 根目录 | README 清晰 | optimization-plan 部分过时 |

建议：

- Web API 至少覆盖：登录、分页 list、权限拒绝三类场景。
- 根 README 增加「已知限制」：同步仅 INSERT、双模型需手动对齐。
- 更新 `optimization-plan.md` 反映 BaseWorker / Repository 已完成状态，聚焦 upsert、BrowserManager、清洗抽象。

---

## 六、技术债务清单（速查）

| 类别 | 项目 |
|------|------|
| 命名 | `database` 目录拼写 |
| 安全 | JWT/DB 默认值、`.env` 管理 |
| 一致性 | 前后端 CDE 路径、Spider/API 模型字段类型 |
| 功能 | 同步无 UPDATE、清洗 TODO、区县行政区划 TODO |
| 工程 | 无 CI、无 Docker、API 无测试、requirements 缺驱动 |
| 前端 | 134+ extension 演示页、多个 API 无 UI |
| 规范 | Python 3.9 vs 3.12、Ruff line-length 120 vs 200 |

---

## 七、建议实施路线图

```
阶段 1（1 周）  P0：路径修复、依赖补全、安全配置、核心页面验证
阶段 2（2–3 周） P1：CI 搭建、同步 upsert、补 CDE 审评前端、清理 demo 页
阶段 3（1–2 月） P2：共享 schema、清洗 pipeline 抽象、监控日志
阶段 4（持续）   P3：容器化部署、异步爬虫试点、database 重命名
```

---

## 八、总结

这是一个**数据采集能力强、后端 API 设计规范、但展示层与工程化滞后**的项目。核心数据链路（爬 → 洗 → 同步 → 查）已经跑通，最大的风险点是：

1. **前后端 CDE 路径可能不匹配**（需立刻验证修复）  
2. **MySQL 同步只增不改**，线上数据可能逐渐与 SQLite 源不一致  
3. **双份 ORM + 无 CI**，schema 漂移会反复出现（Alembic 历史已印证）  
4. **大量 API 已就绪但无 UI**，产品价值未完全释放  

如果只能选三件事先做：**对齐 API 路径 → 补依赖与安全配置 → 同步 upsert + 最小 CI**。这三项投入小、收益大，能显著提升系统可靠性与可维护性。

如需针对某一模块（例如仅 Spider 清洗重构、或仅 Admin 页面规划）出更细的实施方案，可以说明优先级，我可以进一步细化。当前为 Ask 模式，如需直接改代码请切换到 Agent 模式。