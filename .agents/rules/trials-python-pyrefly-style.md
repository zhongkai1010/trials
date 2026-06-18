# trials Python Pyrefly 类型编写规范

适用范围：monorepo 内所有 Python 子项目（`trials-spider/`、`trials-web-api/`、`trials-cfdi-captcha/`）。

类型检查工具为 **Pyrefly**；各子项目在各自 `pyproject.toml` 的 `[tool.pyrefly]` 中配置 `search-path`、`project-excludes` 等。根目录 `pyrefly.toml` 仅作 monorepo 声明，**不要**在根目录直接 `pyrefly check`。

与 Ruff 的关系：Ruff 负责格式与语法 lint（`scripts/ruff_format.bat`）；Pyrefly 负责静态类型检查（`scripts/pyrefly_check.bat`）。二者互补，**类型问题以 Pyrefly 为准**。

## 必须遵守

### 1. 改动后运行 Pyrefly 检查

完成 Python 修改后，在 monorepo 根目录执行：

```bash
python scripts/pyrefly_check.py
# 或仅检查当前子项目
python scripts/pyrefly_check.py --module trials-web-api
```

- 脚本默认 `--min-severity warn`，**warn 与 error 均需处理**（含 `unnecessary-type-conversion`、`untyped-import` 等）。
- CI / 仅关心 error 时可用 `--errors-only`。
- 子项目优先使用各自 `.venv` 中的 `pyrefly` 与类型桩包。

### 2. 注解优先于压制

- **优先**补全参数、返回值、关键变量类型，或修正代码使类型成立。
- **禁止**为通过检查而批量添加 `# pyrefly: ignore`；确需压制时须带规则名，例如 `# pyrefly: ignore[bad-argument-type]`，并写明业务原因。
- 过渡期可识别 `# type: ignore`、`# pyright: ignore`（以各子项目 `enabled-ignores` 为准），**新代码优先写 `# pyrefly: ignore[...]`**。

### 3. 禁止冗余类型转换（`unnecessary-type-conversion`）

类型已确定时，不要套 `int()` / `str()` / `float()` / `bool()` / `bytes()` 外壳。

```python
# 不推荐
total = int(await self.session.scalar(count_stmt) or 0)
message = str(exc.detail)
return int(n or 0)

# 推荐
total = await self.session.scalar(count_stmt) or 0
message = exc.detail
return n or 0
```

链式调用去掉冗余 `str()` 时，保留方法链括号：

```python
# 不推荐
name = str(g("药品名称") or "").strip()

# 推荐
name = (g("药品名称") or "").strip()
```

Validator 中参数已是 `int` 时，直接 `return v`，不要 `return int(v)`。

### 4. 禁止冗余 cast（`redundant-cast`）

`cast(T, x)` 仅在静态类型与运行时不一致、且无法通过重构消除时使用。若 `x` 已是 `T`，去掉 `cast`。

```python
# 不推荐
row_id: int | None = cast(int, _rid) if _rid is not None else None

# 推荐
row_id: int | None = _rid
```

### 5. 类内返回类型用 `Self`

Pydantic `model_validator` / 返回自身实例的方法，类体尚未完成定义，**不要**写具体 DTO 类名（会触发 Ruff F821 / Pyrefly 问题），使用 `typing.Self`：

```python
from typing import Self

class RoleCreateDto(SysRoleBase):
    @model_validator(mode="after")
    def _require_role_fields(self) -> Self:
        ...
        return self
```

### 6. 第三方库须有类型桩（`untyped-import`）

导入无内联类型的第三方包时，在对应子项目依赖中补充 **types-*** 包（与 Pyrefly 提示一致），不要默认用 ignore 糊弄。

| 库 | 类型桩包 | 配置位置示例 |
|----|----------|--------------|
| openpyxl | `types-openpyxl` | `trials-web-api/requirements-dev.txt` |
| aiofiles | `types-aiofiles` | `trials-spider/pyproject.toml` |
| PyMySQL | `types-PyMySQL` | `trials-spider/pyproject.toml` |
| tqdm | `types-tqdm` | `trials-spider/pyproject.toml` |
| PyYAML (`import yaml`) | `types-PyYAML` | `trials-cfdi-captcha` dev 依赖 |

仅当库无官方/社区桩、且短期无法补类型时，方可在 `[tool.pyrefly]` 的 `ignore-missing-imports` 中登记模块名（参考 `trials-spider` 对 `playwright` 的做法）。

### 7. 注解书写习惯

- 新模块文件顶部使用 `from __future__ import annotations`（与现有代码保持一致时跟随周边文件）。
- 优先现代联合类型：`str | None`，避免无必要的 `Optional[str]`（除非与周边风格统一）。
- 公开函数、Repository / Service 方法、Worker 对外入口：补全参数与返回值注解。
- `Any` 仅用于边界（JSON 动态字段、ORM 反射等）；能收窄则收窄，不要滥用。
- SQLAlchemy 2.x：`scalar()` / `rowcount` 等已有明确类型时，不要再用 `int()` 包一层。

## 常见问题速查

| Pyrefly 规则 | 处理原则 |
|--------------|----------|
| `unnecessary-type-conversion` | 去掉多余的 `int/str/float/...()` |
| `untyped-import` | 安装 `types-*` 或登记 `ignore-missing-imports` |
| `redundant-cast` | 删除多余 `cast()` |
| `bad-argument-type` / `bad-return` | 修正注解或调用处类型，必要时收窄 `Any` |
| `missing-return` / `missing-param-type` | 补注解或改为明确分支 |

## 与现有规范的关系

- `trials-spider/**` 同时遵循 `.agents/rules/trials-spider-python-style.md`（可读性、docstring、控制流）。
- `trials-web-api/**` 的 Service / Repository 层同时遵循对应 `trials-web-api-*-style.md`。
- 本规范专注 **类型与 Pyrefly**；与其它规则冲突时，**类型安全要求优先**。

## 禁止事项

- 不要为通过 Pyrefly 而大面积 `pyrefly suppress` 或堆砌 ignore。
- 不要依赖 Ruff `RUF046` 替代 Pyrefly（Ruff 仅覆盖少量语法级冗余 `int()`，无法替代类型感知检查）。
- 不要在 Worker / 业务代码中用 `cast(Any, ...)` 逃避检查（除非与既有第三方边界模式一致且有注释说明）。
