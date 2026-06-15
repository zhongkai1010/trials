# trials-web-api Service 层编写规范

适用范围：`trials-web-api/app/services/**/*_service.py`。

业务编排、Repository 调用边界、事务约定见
`.agents/skills/trials-web-api-service-layer-spec/SKILL.md`；
目录分层见 `.agents/skills/trials-web-api-fastapi-structure-guard/SKILL.md`。

参考范本：`app/services/system/dictionary_item_service.py`。

## 文件命名

- Service 模块文件名**必须**以 `_service.py` 结尾，例如 `dictionary_item_service.py`、`trials_institution_name_service.py`。
- 禁止在 `app/services/` 下新增不以 `_service.py` 结尾的业务服务文件（常量/类型专用模块除外，且不得承载业务编排）。

## 模块头注释

- 文件顶部使用三引号模块 docstring，至少说明**文件用途**（负责哪块业务、与哪些 Repository/路由配合）。

## 函数 docstring（必须）

- `app/services/**/*_service.py` 内**每一个** `async def` / `def`（含模块内 `_` 私有辅助函数）都必须有 docstring。
- docstring 结构对齐范本，至少包含：
  - **功能说明：** 用 `-` 列表写业务规则、前置条件、副作用（写库、提交、软删等）。
  - **Args:** 逐个参数说明含义；类型与签名一致；可选参数说明默认值语义。
  - **Returns:** 有返回值时必须说明类型与含义；无返回值（`None`）可写 `None` 或省略该段。
  - **Raises:** 会抛出 `ValueError` 等业务异常时须列出触发条件。
- 对外被路由或其它模块 `import` 的函数不加 `_` 前缀；仅本文件内调用的辅助函数以 `_` 开头。

## 函数体内单行注释（必须）

- 在函数实现中，**每一个** `if` / `elif` / `for` / `while` 语句块的**紧上方**须有一行 `#` 注释，说明该分支或循环的**业务意图**（为何判断、遍历什么、期望结果）。
- **每一次**对本模块内函数、Repository、其它 Service 的**调用**（含 `await xxx(...)`），在调用语句**紧上方**须有一行 `#` 注释，说明本次调用的目的或写库/查询含义。
- 注释使用**简体中文**，写业务语义，避免复述代码字面（不要写「调用 foo 函数」这类无信息注释）。
- 同一连续逻辑若已由 `# region 步骤n: …` 概括（见 Service Skill），region 内仍须满足上述 `if` / `for` / 调用处单行注释要求。

## 多步骤编排（推荐）

- 函数内存在明确先后步骤（校验 → 查询 → 写库 → 汇总等）且步骤较多时，使用 `# region 步骤n: 简述` … `# endregion` 分块；步骤编号与执行顺序一致。

## 参考写法

```python
"""
文件用途：
- 示例业务 Service：说明本文件负责的应用服务范围。
"""

async def _ensure_name_unique(
    db: AsyncSession,
    *,
    name: str,
    exclude_id: int | None = None,
) -> None:
    """
    功能说明：
    - 校验名称在未删除记录中唯一；更新时排除 `exclude_id` 自身。

    Args:
        db (AsyncSession): 数据库会话。
        name (str): 待校验名称（调用方已 strip）。
        exclude_id (int | None): 更新场景排除的主键。

    Raises:
        ValueError: 名称与已有记录重复。
    """
    repo = ExampleRepository(db)
    # 查询未删除的全量名称供唯一性比对
    rows = await repo.list_all(include_deleted=False)
    # 逐条比对，发现冲突即终止
    for row in rows:
        # 更新场景跳过当前记录自身
        if exclude_id is not None and row.id == exclude_id:
            continue
        # 名称重复则拒绝
        if (row.name or "").strip() == name:
            raise ValueError("名称不能重复")


async def create_example(db: AsyncSession, *, name: str) -> Example:
    """
    功能说明：
    - 新增示例记录；名称须非空且在库内唯一。

    Args:
        db (AsyncSession): 数据库会话。
        name (str): 名称。

    Returns:
        Example: 新建 ORM 实体。

    Raises:
        ValueError: 名称为空或重复。
    """
    # 规范化入参，空名称直接拒绝
    normalized = (name or "").strip()
    if not normalized:
        raise ValueError("name 不能为空")
    # 写入前校验名称唯一
    await _ensure_name_unique(db, name=normalized, exclude_id=None)
    # 持久化并返回新建实体
    return await ExampleRepository(db).create(name=normalized)
```

## 改 Service 前自检

- [ ] 文件名以 `_service.py` 结尾。
- [ ] 模块头 docstring 已说明文件用途。
- [ ] 每个函数含「功能说明 / Args / Returns（如有）/ Raises（如有）」。
- [ ] 每个 `if` / `for` 上方有业务含义单行注释。
- [ ] 每次函数调用（含 Repository）上方有单行注释。
- [ ] 未在 Service 内直接写裸 SQL（见 service-layer-spec）。
