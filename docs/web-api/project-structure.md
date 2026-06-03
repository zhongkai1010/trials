# 项目目录与文件用途说明

本文档说明 `trials-web-api` 的目录结构、分层职责，以及如何新增 Model / 接口。数据库变更使用 **Alembic**（`alembic/` + `alembic.ini`），本地需手动执行 `alembic upgrade head` 以应用迁移与种子数据。

## 目录结构（分层职责）

```text
trials-web-api/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI 入口：create_all、挂载 api_router、lifespan 引用 scheduler
│   ├── api/
│   │   ├── api.py              # 路由聚合：include_router(prefix/tags 仅此一处声明)
│   │   ├── deps.py             # 分页等公共依赖
│   │   └── endpoints/
│   │       ├── auth.py         # POST /auth/login
│   │       ├── captcha.py      # GET /captcha
│   │       ├── dictionary.py   # 公共字典只读
│   │       └── admin/
│   │           ├── system/     # 用户、角色、菜单、数据字典等
│   │           └── trials/     # trials 机构相关管理端接口
│   ├── core/
│   │   ├── config.py           # Settings（.env / 环境变量）
│   │   ├── security.py         # 密码哈希、JWT
│   │   ├── openapi.py          # Swagger Bearer 等
│   │   ├── scheduler.py        # APScheduler + FastAPI lifespan（启停调度器）
│   │   └── middlewares/       # 鉴权、操作日志、全局异常
│   ├── services/               # 应用服务层（接口优先调这里）
│   ├── crud/                   # crud_* 表级数据访问
│   ├── models/                 # SQLAlchemy ORM
│   ├── schemas/                # Pydantic DTO / ApiResult
│   ├── db/
│   │   ├── base.py             # 聚合 import 模型，供 Alembic autogenerate
│   │   └── session.py          # engine、SessionLocal、get_db
│   └── utils/                  # 工具（如验证码图）
├── alembic/                    # 迁移版本脚本
├── scripts/                    # 见 monorepo scripts/web-api/
├── docs/                       # 见 monorepo 根目录 docs/web-api/
├── .env                        # 本地环境变量（勿提交）
├── .gitignore                  # 含 *.db、.env 等
├── requirements.txt
└── alembic.ini
```

说明：`app.db` 为本地 SQLite 文件，**已列入 .gitignore**；表结构与种子以 **Alembic 迁移**为准。

## 根目录关键文件

- `.env`：`APP_NAME`、`API_PREFIX`、`DATABASE_URL`、`JWT_*` 等。
- `requirements.txt`：Python 依赖。
- `alembic.ini` + `alembic/env.py`：迁移入口与运行环境。

## app/ 分层说明（新增功能建议顺序）

1. **`app/models/`**：ORM 表定义；新表需在 `app/db/base.py` 中 import，便于 autogenerate。
2. **`app/schemas/`**：请求/响应 DTO、`Field` 描述（影响 OpenAPI 文档）。
3. **`app/crud/`**：以 `crud_*` 文件封装单表读写。
4. **`app/services/`**：组合业务规则，**路由层优先调用 service**，再由 service 调 crud。
5. **`app/api/endpoints/`**：`APIRouter()` 仅定义路径与 handler；**prefix / tags 在 `app/api/api.py` 统一注册**。
6. **`app/api/api.py`**：`include_router(..., prefix=..., tags=...)`。
7. **`app/main.py`**：注册中间件与异常处理；`Base.metadata.create_all` 作开发期兜底；**lifespan 使用 `app.core.scheduler.app_lifespan`** 启停定时任务。

## 如何新增 Model

1. 在 `app/models/` 新增模型文件并继承 `Base`。
2. 在 `app/db/base.py` 增加对应 `import`，保证 Alembic 能发现元数据。
3. 执行 `alembic revision --autogenerate -m "..."`，检查脚本后 `alembic upgrade head`。
4. 按需补充 `schemas/`、`crud/`、`services/`、`endpoints/`。

## 如何新增接口

1. 在 `app/api/endpoints/`（或子包）新增模块，`router = APIRouter()`，不写全局 prefix/tags。
2. Handler 使用 `Depends(get_db)`，调用 **service** 层。
3. 在 **`app/api/api.py`** 中 `include_router(router, prefix="...", tags=[...])`。
4. 若路径需匿名访问，在 **`app/core/middlewares/auth.py`** 的白名单中补充精确路径。

## 数据库迁移（Alembic）

- 变更表结构：**先改 Model → autogenerate → 人工检查 → upgrade**。
- 删除本地 `app.db` 后：先启动会由 `create_all` 生成与模型一致的空表；**种子与迁移增量仍需**执行 `alembic upgrade head`。
- 生产环境建议以迁移为唯一结构来源，并视情况关闭或限制 `create_all`。
