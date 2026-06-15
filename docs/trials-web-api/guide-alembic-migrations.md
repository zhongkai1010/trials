# Alembic 迁移使用指南

本文档用于说明本项目中如何使用 Alembic 进行数据库结构迁移，适用于日常新增表、改字段、同步本地 SQLite 数据库等场景。

## 适用范围

- 项目：`trials-web-api`
- 迁移目录：`alembic/versions/`
- 配置入口：`alembic.ini`、`alembic/env.py`
- 默认数据库：`sqlite:///./app.db`（以 `.env` 中 `DATABASE_URL` 为准）

## 标准流程（推荐）

1. 修改模型（`app/database/models/`）。
2. 确保模型被注册（至少满足下面两处）：
   - `app/database/models/__init__.py` 导入新模型（`alembic/env.py` 依赖此包注册元数据）；
   - `app/database/base.py` 导入新模型并加入 `__all__`（与项目聚合导出约定一致）。
3. 生成迁移脚本：
   - `alembic revision --autogenerate -m "xxx"`
4. 人工检查迁移脚本（非常关键）：
   - 只保留本次需要的 DDL；
   - 删除无关的全库 `alter_column` 噪音。
5. 执行迁移：
   - `alembic upgrade head`
6. 校验版本：
   - `alembic current`

## 常用命令

```powershell
# 生成迁移脚本（自动对比模型与数据库）
alembic revision --autogenerate -m "add sys_task table"

# 升级到最新版本
alembic upgrade head

# 查看当前数据库对应的迁移版本
alembic current

# 查看迁移历史
alembic history
```

## 结合本次 `sys_task` 的实操示例

### 1) 模型改动

在 `app/database/models/system/sys_task.py` 新增/调整字段后，确认 `SysTask` 已被以下文件导入：

- `app/database/models/__init__.py`
- `app/database/base.py`

如果未导入，`autogenerate` 可能识别不到新表或差异。

### 2) 生成迁移

```powershell
alembic revision --autogenerate -m "add sys_task table"
```

生成后你会得到类似：

- `alembic/versions/5ecb8680b06c_add_sys_task_table.py`

### 3) 清理迁移噪音（SQLite 特别重要）

如果脚本里出现大量类似：

- `op.alter_column(...)`

在 SQLite 下容易报错（如 `near "ALTER": syntax error`）。  
正确做法是：该迁移只保留 `sys_task` 相关操作，例如：

- `upgrade()`：`op.create_table("sys_task", ...)`
- `downgrade()`：`op.drop_table("sys_task")`

### 4) 执行迁移

```powershell
alembic upgrade head
alembic current
```

## 常见问题与处理

### 问题 1：`near "ALTER": syntax error`

#### 原因（重复建表）

autogenerate 误生成了 SQLite 不支持的 `ALTER COLUMN` 语句。

#### 处理

- 打开对应迁移文件；
- 删除无关 `op.alter_column(...)`；
- 仅保留本次目标表的建表/删表逻辑；
- 重新执行 `alembic upgrade head`。

### 问题 2：`table xxx already exists`

#### 原因

上一次迁移执行到一半失败，表已创建，但 Alembic 版本未推进，再次执行会重复建表。

#### 处理方案 A（推荐开发期）

- 在迁移脚本中加入存在性保护（幂等）：
  - `if inspector.has_table("sys_task"): return`

#### 处理方案 B

- 手工删除冲突表后重跑迁移（需确认无重要数据）。

## 编写迁移脚本建议

- 一个迁移只做一件事（如新增一张表）。
- `upgrade()` 与 `downgrade()` 对称。
- 迁移名清晰表达目的，如：
  - `add_sys_task_table`
  - `add_sys_task_status_index`
- 提交前至少执行一次：
  - `alembic upgrade head`
  - `alembic current`

## 最小自检清单

- [ ] 新模型已在 `app/database/models/__init__.py` 导入
- [ ] 新模型已在 `app/database/base.py` 导入并加入 `__all__`
- [ ] 迁移文件仅包含本次必要变更
- [ ] 本地 `alembic upgrade head` 可成功执行
- [ ] `alembic current` 指向最新 `head`
