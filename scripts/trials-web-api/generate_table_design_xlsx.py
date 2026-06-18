"""
从 app.models 导出表结构到 monorepo docs/web-api/table-design.xlsx。
表格清单：第 1 个 Sheet（序号、物理表名、工作表中文名、跳转）。
每张物理表一个 Sheet，工作表名与 __tablename__ 一致；字段「数据类型」为 MySQL 习惯写法。
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

MONOREPO_ROOT = Path(__file__).resolve().parents[2]
ROOT = MONOREPO_ROOT / "trials-web-api"
sys.path.insert(0, str(ROOT))

from openpyxl import Workbook  # noqa: E402
from sqlalchemy import (  # noqa: E402
    JSON,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    Integer,
    String,
    Text,
)
from sqlalchemy.schema import UniqueConstraint  # noqa: E402

from app.database.models.base import BaseModel  # noqa: E402
from app.models import __all__ as MODEL_NAMES  # noqa: E402

OUT_PATH = MONOREPO_ROOT / "docs" / "web-api" / "table-design.xlsx"

# 工作簿内目录 Sheet 名称（与 main 中 catalog.title 一致）
CATALOG_SHEET_TITLE = "表格清单"

HEADER = [
    "序号",
    "字段名称",
    "数据类型",
    "长度",
    "允许空",
    "默认值",
    "主键",
    "唯一索引",
    "普通索引",
    "外键",
    "字段说明/注释",
    "示例值",
    "备注/枚举值",
]

# 表格清单「工作表名」列展示用（不含括号与物理表名）；实际 Excel 工作表名 = __tablename__
TABLE_DISPLAY_CN: dict[str, str] = {
    "cde_trial": "CDE试验登记",
    "cde_trial_change_log": "CDE变更记录",
    "cde_trial_institution": "CDE试验机构",
    "cde_trial_investigator": "CDE研究者",
    "cde_trial_sponsor": "CDE申办方",
    "cfdi_inspection": "CFDI检查",
    "cfdi_institution": "CFDI机构",
    "cfdi_institution_change": "CFDI",
    "cfdi_investigator": "CFDI研究者",
    "ctr_trial": "ChiCTR试验",
    "ctr_trial_change": "ChiCTR试验变更",
    "ctr_trial_change_detail": "变更明细",
    "ctr_trial_detail": "ChiCTR试验详情",
    "ctr_trial_institution": "CTR机构",
    "ctr_trial_investigator": "CTR研究者",
    "region_country_code": "国家地区代码",
    "region_dmfw_mca": "民政部地名服务",
    "region_standard_flat": "标准扁平区划",
    "region_xzqh_mca": "民政部行政区划",
    "trials_institution_project": "试验机构名称",
    "trials_institution_similarity": "试验机构相似度",
    "trials_investigator_project": "研究者名称",
    "trials_standard_institution": "标准机构",
    "trials_standard_investigator": "标准研究者",
    "file_record": "文件记录",
    "sys_captcha": "验证码",
    "sys_config": "系统配置",
    "sys_dictionary_group": "字典分组",
    "sys_dictionary_item": "字典项",
    "sys_login_log": "登录日志",
    "sys_menu": "菜单",
    "sys_operation_log": "操作日志",
    "sys_role": "角色",
    "sys_role_menu": "角色菜单",
    "sys_task": "异步任务",
    "sys_user": "用户",
    "sys_user_role": "用户角色",
    "user_query_preset": "查询预设",
}


def excel_internal_link_location(sheet_title: str) -> str:
    """Excel 工作簿内跳转地址片段，供 HYPERLINK 使用。"""
    esc = sheet_title.replace("'", "''")
    return f"#'{esc}'!A1"


def header_row_with_catalog_link() -> list:
    """表头 13 列 + N 列「返回表格清单」链接（第 1 行）。"""
    loc = excel_internal_link_location(CATALOG_SHEET_TITLE)
    return [*HEADER, f'=HYPERLINK("{loc}","返回表格清单")']


def sheet_title_for_table(table: str, used: set[str]) -> str:
    """Excel 工作表名：与物理表名一致（≤31），冲突时加后缀。"""
    base = table[:31]
    title = base
    n = 2
    while title in used:
        suf = f"_{n}"
        title = base[: 31 - len(suf)] + suf
        n += 1
    return title


def catalog_display_name(table: str) -> str:
    """清单「工作表名」列：仅中文/展示名，不含括号与物理表后缀。"""
    return TABLE_DISPLAY_CN.get(table, table)


def mysql_type_and_length(col) -> tuple[str, str]:
    """MySQL 习惯：数据类型 + 长度（VARCHAR 等长度放「长度」列）。"""
    t = col.type
    # Text 继承自 String，必须先判断 Text，否则会误判为 VARCHAR
    if isinstance(t, Text):
        return "TEXT", ""
    if isinstance(t, String):
        ln = t.length
        return "VARCHAR", str(ln) if ln is not None else ""
    if isinstance(t, Integer):
        return "INT", ""
    if isinstance(t, Float):
        return "DOUBLE", ""
    if isinstance(t, BigInteger):
        return "BIGINT", ""
    if isinstance(t, DateTime):
        return "DATETIME", ""
    if isinstance(t, Date):
        return "DATE", ""
    if isinstance(t, Boolean):
        return "TINYINT(1)", ""
    if isinstance(t, JSON):
        return "JSON", ""
    return "VARCHAR", ""


def default_str(col) -> str:
    if col.primary_key and getattr(col, "autoincrement", False) is True:
        return "自增"
    if col.server_default is not None:
        try:
            arg = col.server_default.arg
            if hasattr(arg, "text"):
                return str(arg.text)
            return str(arg)
        except Exception:
            return "（server_default）"
    return ""


def example_for_col(mysql_dtype: str, name: str) -> str:
    n = name.lower()
    if "email" in n:
        return "user@example.com"
    if "phone" in n or "mobile" in n or "landline" in n:
        return "13800000000"
    if "password" in n:
        return "（哈希）"
    if mysql_dtype == "DOUBLE":
        return "0.95"
    if mysql_dtype == "INT":
        return "1"
    if mysql_dtype == "BIGINT":
        return "100"
    if mysql_dtype == "DATETIME":
        return "2024-01-01 12:00:00"
    if mysql_dtype == "DATE":
        return "2024-01-01"
    if mysql_dtype == "TINYINT(1)":
        return "0"
    if mysql_dtype == "JSON":
        return "{}"
    if mysql_dtype == "TEXT":
        return "示例文本"
    if mysql_dtype == "VARCHAR":
        return "示例"
    return ""


def collect_models() -> list[type]:
    import importlib

    seen: set[type] = set()
    models: list[type] = []
    pkg = importlib.import_module("app.models")
    for name in MODEL_NAMES:
        if name == "SoftDeleteMixin":
            continue
        cls = getattr(pkg, name, None)
        if cls is None or not isinstance(cls, type):
            continue
        if not issubclass(cls, BaseModel) or cls is BaseModel:
            continue
        if not getattr(cls, "__tablename__", None):
            continue
        if cls in seen:
            continue
        seen.add(cls)
        models.append(cls)
    models.sort(key=lambda c: c.__tablename__)
    return models


def analyze_table(table):
    single_unique: set[str] = set()
    multi_unique: list[tuple[str | None, frozenset[str]]] = []

    for cons in table.constraints:
        if isinstance(cons, UniqueConstraint):
            names = tuple(c.name for c in cons.columns)
            if len(names) == 1:
                single_unique.add(names[0])
            elif len(names) > 1:
                multi_unique.append((cons.name, frozenset(names)))

    for idx in table.indexes:
        if not idx.unique:
            continue
        names = tuple(c.name for c in idx.columns)
        if len(names) == 1:
            single_unique.add(names[0])
        elif len(names) > 1:
            multi_unique.append((idx.name, frozenset(names)))

    normal_by_col: dict[str, list[str]] = defaultdict(list)
    for idx in table.indexes:
        if idx.unique:
            continue
        for c in idx.columns:
            normal_by_col[c.name].append(idx.name)

    col_to_multi_unique_note: dict[str, str] = defaultdict(str)
    for uq_name, cols in multi_unique:
        label = uq_name or "（未命名联合唯一）"
        for c in cols:
            part = f"联合唯一:{label}"
            if col_to_multi_unique_note[c]:
                col_to_multi_unique_note[c] += f"；{part}"
            else:
                col_to_multi_unique_note[c] = part

    return single_unique, multi_unique, normal_by_col, dict(col_to_multi_unique_note)


def fk_str(col) -> str:
    if not col.foreign_keys:
        return "无"
    parts = []
    for fk in col.foreign_keys:
        parts.append(f"{fk.column.table.name}.{fk.column.name}")
    return "；".join(parts)


def build_rows_for_model(cls: type) -> list[list]:
    table = cls.__table__
    single_unique, _multi, normal_by_col, multi_note = analyze_table(table)
    rows: list[list] = []
    for i, col in enumerate(table.columns, start=1):
        dtype, length = mysql_type_and_length(col)
        null_ok = "是" if col.nullable else "否"
        default = default_str(col)
        pk = "是" if col.primary_key else "否"

        is_unique = "否"
        remark_parts: list[str] = []
        if col.primary_key:
            is_unique = "否"
        elif col.name in single_unique:
            is_unique = "是"
        elif col.name in multi_note:
            is_unique = "是"
            remark_parts.append(multi_note[col.name])

        if col.unique and col.name not in single_unique and not col.primary_key:
            # SQLAlchemy may set .unique on column for single-col unique
            is_unique = "是"

        normal = normal_by_col.get(col.name, [])
        normal_cell = "无" if not normal else "；".join(sorted(set(normal)))

        desc = (col.comment or "").strip()
        example = example_for_col(dtype, col.name)
        remark = "；".join(remark_parts) if remark_parts else ""

        rows.append(
            [
                i,
                col.name,
                dtype,
                length,
                null_ok,
                default,
                pk,
                is_unique,
                normal_cell,
                fk_str(col),
                desc,
                example,
                remark,
            ]
        )
    return rows


def write_table_catalog(ws, model_sheet_titles: list[tuple[type, str]]) -> None:
    """表格清单：序号、物理表名、工作表名（仅展示名）、跳转。"""
    hdr = ["序号", "物理表名", "工作表名", "跳转"]
    ws.append(hdr)
    seq = 1
    rows: list[list] = []
    for cls, title in model_sheet_titles:
        loc = excel_internal_link_location(title)
        rows.append(
            [
                seq,
                cls.__tablename__,
                catalog_display_name(cls.__tablename__),
                f'=HYPERLINK("{loc}","打开表结构")',
            ]
        )
        seq += 1
    for r in rows:
        ws.append(r)
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 14


def main() -> None:
    models = collect_models()
    wb = Workbook()
    catalog = wb.active
    catalog.title = CATALOG_SHEET_TITLE

    used_titles: set[str] = {CATALOG_SHEET_TITLE}

    model_sheet_titles: list[tuple[type, str]] = []
    for cls in models:
        tname = cls.__tablename__
        title = sheet_title_for_table(tname, used_titles)
        used_titles.add(title)
        model_sheet_titles.append((cls, title))

        ws = wb.create_sheet(title=title)
        ws.append(header_row_with_catalog_link())
        for row in build_rows_for_model(cls):
            ws.append(row + [""])

    write_table_catalog(catalog, model_sheet_titles)

    wb.save(OUT_PATH)
    print(f"Wrote 表格清单 + {len(models)} tables -> {OUT_PATH}")


if __name__ == "__main__":
    main()
