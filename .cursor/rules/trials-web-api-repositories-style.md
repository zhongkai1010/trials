# trials-web-api Repository 层编写规范

适用范围：`trials-web-api/app/database/repositories/**/*.py`（不含 `base.py` 基类本身）。

数据访问职责边界、Service 编排约定见
`.agents/skills/trials-web-api-service-layer-spec/SKILL.md`；
分层目录见 `.agents/skills/trials-web-api-fastapi-structure-guard/SKILL.md`。

参考范本：`app/database/repositories/system/sys_dictionary_item.py`、
`app/database/repositories/chictr/ctr_trial_disease.py`。

## 文件命名

- Repository 模块文件名**与对应 ORM 表名一致**（小写蛇形），例如 `sys_dictionary_item.py`、`ctr_trial_disease.py`、`trials_institution_name.py`。
- 文件名**不带** `_repository` 后缀；按业务域分子目录（如 `system/`、`chictr/`、`trials_institution/`）。
- 禁止在 `repositories/` 下新增与表名无关的杂项数据访问文件（`base.py`、`__init__.py` 除外）。

## 类定义（必须）

- 每个表对应一个 `class XxxRepository(BaseRepository)`，**必须**继承 `BaseRepository`。
- 子类**必须**声明 `model = XxxModel`（与 `app/database/models/` 中 ORM 类一致）。
- 类名采用 **大驼峰 + `Repository` 后缀**，例如 `SysDictionaryItemRepository`、`CTRTrialDiseaseRepository`。
- 排序白名单等表级常量可声明为类属性（如 `_ORDER_COLUMNS`），放在类内方法之上。

## 模块头注释

- 文件顶部使用三引号模块 docstring，至少说明**文件用途**（封装哪张表、主要职责）。

## 类内方法排序（必须）

- **自上而下**：类属性/常量 → **`_` 开头的私有方法** → **对外公开方法**。
- **私有方法**：仅供本 Repository 内部复用（构建 where 条件、LIKE 转义、归一化入参等），方法名**必须**以 `_` 开头，如 `_like_pattern`、`_ctr_trial_disease_conditions`。
- **公开方法**：供 Service 或其它 Repository 调用，**不以 `_` 开头**，放在类的**最下方**。
- 读者从类头读到类尾时，先看到内部辅助逻辑，最后看到对外数据访问入口。

## 方法 docstring（必须）

- 类内**每一个** `async def` / `def`（含 `_` 私有方法）都必须有 docstring。
- docstring 结构对齐范本，至少包含：
  - **功能说明：** 用 `-` 列表写查询/写入语义、默认过滤（如仅未删除）、是否 commit。
  - **Args:** 逐个参数说明含义；类型与签名一致。
  - **Returns:** 有返回值时必须说明类型与含义（查无返回 `None`/空列表时的语义须写清）。
- Repository **不写**业务侧 `ValueError` 文案；查无记录返回 `None` 或空集合，由 Service 决定业务异常。

## 方法体内单行注释（必须）

- **每一个** `if` / `elif` / `for` / `while` 语句块的**紧上方**须有一行 `#` 注释，说明该分支或循环的**数据访问意图**（过滤条件、分页、排序、跳过情形等）。
- **每一次**对本类 `_` 私有方法、其它 Repository 方法、`self.session.execute` / `scalar` / `scalars` 等**调用**，在调用语句**紧上方**须有一行 `#` 注释，说明本次查询或写入目的。
- 注释使用**简体中文**，写数据语义，避免复述代码字面。

## 编写约束

- **只做数据访问**：单表或本表为主的查询、统计、增删改；复杂跨表业务编排放在 Service。
- **优先复用** `BaseRepository` 已有方法（`get_by_id`、`opt_str` 等），避免重复实现。
- **软删除**：查询默认过滤已删除行时使用 Model 的 `not_deleted()` 等与项目一致的写法。
- **事务**：Repository 方法默认**不** `commit`，除非项目内已有约定的方法（如独立工具型写入）；新增方法由 Service 统一提交。
- **禁止新增**：在 Repository 抛出带业务语义的 `ValueError`（存量可保留，新代码校验上移到 Service）。

## 参考写法

```python
"""
文件用途：
- 封装 `example_item` 表的查询与维护。
"""

from sqlalchemy import func, select

from app.database.models.system.example_item import ExampleItem
from app.database.repositories.base import BaseRepository


class ExampleItemRepository(BaseRepository):
    model = ExampleItem

    _ORDER_COLUMNS: dict[str, object] = {
        "id": ExampleItem.id,
        "created_at": ExampleItem.created_at,
    }

    def _like_pattern(self, keyword: str) -> str:
        """
        功能说明：
        - 将关键词转为 SQL LIKE 模式并转义通配符。

        Args:
            keyword (str): 原始关键词（非空）。

        Returns:
            str: 带 `%` 包裹且已转义的 LIKE 模式。
        """
        escaped = keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return f"%{escaped}%"

    def _example_item_conditions(
        self,
        *,
        keyword: str | None = None,
        status: int | None = None,
    ) -> list:
        """
        功能说明：
        - 组装 example_item 列表/统计的 WHERE 条件列表。

        Args:
            keyword (str | None): 关键词；匹配 name 等字段。
            status (int | None): 状态精确筛选。

        Returns:
            list: SQLAlchemy 条件表达式列表。
        """
        keyword = self.opt_str(keyword)
        conds: list = []
        # 关键词模糊匹配名称
        if keyword:
            kw = self._like_pattern(keyword)
            conds.append(ExampleItem.name.ilike(kw, escape="\\"))
        # 按状态精确过滤
        if status is not None:
            conds.append(ExampleItem.status == status)
        return conds

    async def list_example_items_paginated(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        order_by: str = "id",
        order_desc: bool = False,
        keyword: str | None = None,
        status: int | None = None,
    ) -> tuple[list[ExampleItem], int]:
        """
        功能说明：
        - 分页查询 example_item；默认仅未删除记录。

        Args:
            skip (int): 分页偏移。
            limit (int): 每页条数。
            order_by (str): 排序字段（须在 `_ORDER_COLUMNS` 白名单内）。
            order_desc (bool): 是否降序。
            keyword (str | None): 关键词筛选。
            status (int | None): 状态筛选。

        Returns:
            tuple[list[ExampleItem], int]: 当前页列表与总条数。
        """
        # 组装筛选条件
        conds = self._example_item_conditions(keyword=keyword, status=status)
        # 统计符合条件的总条数
        count_stmt = select(func.count()).select_from(ExampleItem)
        if conds:
            count_stmt = count_stmt.where(*conds)
        total = int(await self.session.scalar(count_stmt) or 0)
        # 构建分页查询并返回结果
        col = self._ORDER_COLUMNS.get(order_by, ExampleItem.id)
        stmt = select(ExampleItem)
        if conds:
            stmt = stmt.where(*conds)
        stmt = stmt.order_by(col.desc() if order_desc else col.asc()).offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all()), total
```

## 改 Repository 前自检

- [ ] 文件名与 ORM 表名一致（蛇形）。
- [ ] 类继承 `BaseRepository` 且声明 `model`。
- [ ] `_` 私有方法在上、公开方法在下。
- [ ] 每个方法含「功能说明 / Args / Returns」。
- [ ] 每个 `if` / `for` 上方有单行注释。
- [ ] 每次方法调用（含 `session.execute`）上方有单行注释。
- [ ] 无业务语义 `ValueError`、无跨表业务编排。
