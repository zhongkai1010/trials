# trials-spider 数据库 Repository 编写规范

适用于 `database/repositories/` 目录下所有仓库类文件。

---

## 一、文件与类命名规范

| 约定 | 规则 | 示例 |
|------|------|------|
| 文件名 | 表名（蛇形小写） + `.py` | `cde_breakthrough.py`、`trials_standard_institution.py` |
| 类名 | Model 类名 + `Repository` 后缀 | `CDEBreakthroughRepository`、`TrialsStandardInstitutionRepository` |
| 文件头注释 | `表名 -- Repository` + 一行功能简述 | `"""cde_breakthrough -- Repository\n\n突破性治疗公示按 bcnid_code 唯一 upsert"""` |

---

## 二、必须继承 BaseRepository

```python
from database.models import CDEBreakthrough
from database.repositories.base import BaseRepository


class CDEBreakthroughRepository(BaseRepository[CDEBreakthrough]):
    model = CDEBreakthrough
```

子类必须设置 `model` 属性为对应的 Model 类。

---

## 三、方法必须加完整注解

每个 **public 方法** 必须包含：

1. **函数文档字符串**：一句话说明方法功能
2. **Args:**：每个入参需说明类型和含义
3. **Returns:**：说明返回值类型和含义

```python
def get_by_name(self, name: str) -> Optional[TrialStandardInstitution]:
    """按机构名称查询标准机构。

    Args:
        name: 机构名称。

    Returns:
        匹配的标准机构实例，不存在时返回 ``None``。
    """
    return self.get_or_none(name=name)


def upsert(
    self,
    *,
    name: str,
    clean_name: Optional[str] = None,
    is_manual: int = 0,
) -> str:
    """按 (name, clean_name) 执行 upsert。

    is_manual=1 时 province/city/district/address 不被覆盖。

    Args:
        name: 机构名称。
        clean_name: 清洗后名称，为 None 时使用空字符串。
        is_manual: 是否手动录入，默认 0。

    Returns:
        "inserted" | "updated" | "skipped"
    """
    ...
```

**要求：**
- 私有方法（`_` 开头）也建议添加说明，但非强制
- 只覆写基类方法时可以不重复注释
- 返回值如果是 `tuple`、`dict` 或 `Optional`，必须在 Returns 中逐字段说明

---

## 四、完整示例

```python
"""ctr_trials -- Repository

按 registration_number upsert 与筛选查询
"""

from typing import Any, Optional

from database.models import CTRTrial
from database.repositories.base import BaseRepository


class CTRTrialsRepository(BaseRepository[CTRTrial]):
    model = CTRTrial

    def get_by_registration_number(self, reg_no: str) -> Optional[CTRTrial]:
        """按注册号查询单条试验记录。

        Args:
            reg_no: 注册号。

        Returns:
            匹配的试验记录，不存在时返回 ``None``。
        """
        return self.get_or_none(registration_number=reg_no)

    def upsert_many(self, rows: list[dict[str, Any]]) -> tuple[int, int]:
        """按业务唯一键批量 upsert。

        Args:
            rows: 待写入的字典列表。

        Returns:
            (新增条数, 更新条数)
        """
        ...
```

---

## 五、注册导出

新建 Repository 后必须在 `database/repositories/__init__.py` 中**导入并加入 `__all__`**，确保可被业务侧直接引用：

```python
from database.repositories.ctr_trials import CTRTrialsRepository

__all__ = ["CTRTrialsRepository", ...]
```
