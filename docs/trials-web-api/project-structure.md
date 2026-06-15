# 项目目录与文件用途说明

本文档说明 `trials-web-api` 的目录结构、分层职责，以及如何新增 Model / 接口。数据库变更使用 **Alembic**（`alembic/` + `alembic.ini`），本地需手动执行 `alembic upgrade head` 以应用迁移与种子数据。

## 目录结构（分层职责）

```text
trials-web-api/
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI 入口：挂载 api_router、中间件、异常处理
│   ├── routers/
│   │   ├── __init__.py              # 路由聚合：include_router(prefix/tags 仅此一处声明)
│   │   ├── deps.py                  # 分页等公共依赖
│   │   ├── auth.py                  # POST /auth/login
│   │   ├── captcha.py               # GET /captcha
│   │   ├── dictionary.py            # 公共字典只读
│   │   └── admin/
│   │       ├── system/              # 用户、角色、菜单、数据字典等
│   │       └── trials_institution/  # trials 机构相关管理端接口
│   ├── core/
│   │   ├── settings.py              # Settings（.env / 环境变量）
│   │   ├── security.py              # 密码哈希、JWT
│   │   ├── openapi.py               # Swagger Bearer 等
│   │   ├── lifespan.py              # 应用生命周期
│   │   ├── scheduler.py             # APScheduler
│   │   ├── middlewares/             # 鉴权、操作日志、全局异常
│   │   └── seeds/                   # 种子数据
│   ├── services/                    # 应用服务层（路由优先调这里，*_service.py）
│   ├── database/
│   │   ├── models/                  # SQLAlchemy ORM（按表名蛇形文件）
│   │   ├── repositories/            # 单表数据访问（XxxRepository，继承 BaseRepository）
│   │   ├── base.py                  # 聚合 import 模型（与 models/__init__.py 同步维护）
│   │   └── session.py               # AsyncSession、get_db
│   ├── schemas/                     # Pydantic DTO / ApiResult
│   └── utils/                       # 工具（如验证码图、字符串转换）
├── alembic/                         # 迁移版本脚本
├── scripts/                         # 见 monorepo scripts/web-api/
├── docs/                            # 见 monorepo 根目录 docs/trials-web-api/
├── .env                             # 本地环境变量（勿提交）
├── .gitignore                       # 含 *.db、.env 等
├── requirements.txt
└── alembic.ini
```

说明：`app.db` 为本地 SQLite 文件，**已列入 .gitignore**；表结构与种子以 **Alembic 迁移**为准。

## 根目录关键文件

- `.env`：`APP_NAME`、`API_PREFIX`、`DATABASE_URL`、`JWT_*` 等。
- `requirements.txt`：Python 依赖。
- `alembic.ini` + `alembic/env.py`：迁移入口与运行环境（`env.py` 通过 `import app.database.models` 注册元数据）。

## app/ 分层说明（新增功能建议顺序）

1. **`app/database/models/`**：ORM 表定义；新表须在 `app/database/models/__init__.py` 与 `app/database/base.py` 中 import，便于 autogenerate。
2. **`app/schemas/`**：请求/响应 DTO、`Field` 描述（影响 OpenAPI 文档）。
3. **`app/database/repositories/`**：文件名与表名一致；`XxxRepository` 继承 `BaseRepository`，封装单表读写。
4. **`app/services/`**：组合业务规则，**路由层优先调用 service**，再由 service 调 repository。
5. **`app/routers/`**：各模块 `APIRouter()` 仅定义路径与 handler；**prefix / tags 在 `app/routers/__init__.py` 统一注册**。
6. **`app/main.py`**：注册中间件与异常处理；lifespan 负责启动期初始化。

Agent 规范详见 `.agents/skills/trials-web-api-*` 与 `.agents/rules/trials-web-api-*-style.md`。

## 如何新增 Model

1. 在 `app/database/models/` 新增模型文件并继承 `BaseModel`。
2. 在 `app/database/models/__init__.py` 与 `app/database/base.py` 增加对应 `import`（并视情况更新 `__all__`），保证 Alembic 能发现元数据。
3. 执行 `alembic revision --autogenerate -m "..."`，检查脚本后 `alembic upgrade head`。
4. 按需补充 `schemas/`、`repositories/`、`services/`、`routers/`。

## 如何新增接口

1. 在 `app/routers/`（或 `admin/` 子包）新增模块，`router = APIRouter()`，不写全局 prefix/tags。
2. Handler 使用 `Depends(get_db)`，调用 **service** 层。
3. 在 **`app/routers/__init__.py`** 中 `include_router(router, prefix="...", tags=[...])`。
4. 若路径需匿名访问，在 **`app/core/middlewares/auth.py`** 的白名单中补充精确路径。

## 数据库迁移（Alembic）

- 变更表结构：**先改 Model → autogenerate → 人工检查 → upgrade**。
- 删除本地 `app.db` 后重新迁移：执行 `alembic upgrade head` 应用结构与种子。
- 生产环境建议以迁移为唯一结构来源。

详细步骤见 [guide-alembic-migrations.md](./guide-alembic-migrations.md)。
