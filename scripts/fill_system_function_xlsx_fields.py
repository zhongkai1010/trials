"""根据 trials-web-api ORM 模型为 docs/系统功能清单.xlsx 补充「表字段」列."""

from __future__ import annotations

import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment

ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT / "trials-web-api" / "app" / "database" / "models"
XLSX_PATH = ROOT / "docs" / "系统功能清单.xlsx"

SKIP_FILES = {"base.py", "soft_delete.py", "sync_guid.py", "__init__.py"}

MIXIN_FIELDS: dict[str, list[str]] = {
    "SyncGuidMixin": ["同步标识GUID"],
    "SoftDeleteMixin": ["是否删除"],
    "BaseModel": ["创建时间", "更新时间"],
}

# 表字段列中排除的审计/同步字段（与页面清单展示习惯一致时可按需调整）
SKIP_FIELD_LABELS: set[str] = set()

FIELD_COL = 5
FIELD_COL_LETTER = "E"
FIELD_WRAP_ALIGN = Alignment(wrap_text=True, vertical="top", horizontal="left")
FIELD_COL_WIDTH = 32
LINE_HEIGHT_PT = 15
MIN_ROW_HEIGHT_PT = 15
MAX_ROW_HEIGHT_PT = 409


def _extract_class_body(text: str) -> str:
    """截取主模型类体（首个 class 至文件末或下一个 class）。"""
    match = re.search(r"class\s+\w+\([^)]*\)\s*:(.*?)(?=\nclass\s+\w+|\Z)", text, re.DOTALL)
    return match.group(1) if match else text


def _parse_bases(text: str) -> list[str]:
    """解析模型继承的 mixin 名称列表。"""
    match = re.search(r"class\s+\w+\(([^)]+)\)\s*:", text)
    if not match:
        return []
    return [b.strip() for b in match.group(1).split(",")]


def _mapped_column_args(text: str, start: int) -> str | None:
    """从 mapped_column( 后的 '(' 起做括号配对，返回完整参数字符串。"""
    depth = 0
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i]
        i += 1
    return None


def _parse_field_comments(class_body: str) -> list[str]:
    """按源码顺序提取 mapped_column 的 comment 文案。"""
    fields: list[str] = []
    seen: set[str] = set()
    needle = "mapped_column("
    pos = 0
    while True:
        idx = class_body.find(needle, pos)
        if idx < 0:
            break
        args_start = idx + len(needle) - 1
        args = _mapped_column_args(class_body, args_start)
        pos = idx + len(needle)
        if not args:
            continue
        comment_match = re.search(r"""comment\s*=\s*["']([^"']+)["']""", args)
        if not comment_match:
            continue
        label = comment_match.group(1).strip()
        if not label or label in seen or label in SKIP_FIELD_LABELS:
            continue
        seen.add(label)
        fields.append(label)
    return fields


def _append_mixin_fields(bases: list[str], fields: list[str], seen: set[str]) -> None:
    """按 MRO 习惯在末尾追加 mixin 字段说明（若尚未出现）。"""
    for base in bases:
        for label in MIXIN_FIELDS.get(base, []):
            if label in seen or label in SKIP_FIELD_LABELS:
                continue
            seen.add(label)
            fields.append(label)


def collect_table_fields() -> dict[str, str]:
    """扫描 models，返回 tablename -> 换行分隔的字段说明。"""
    result: dict[str, str] = {}
    for py in sorted(MODELS_DIR.rglob("*.py")):
        if py.name in SKIP_FILES:
            continue
        rel = py.relative_to(MODELS_DIR)
        if len(rel.parts) < 2:
            continue
        text = py.read_text(encoding="utf-8")
        table_match = re.search(r'__tablename__\s*=\s*["\']([^"\']+)["\']', text)
        if not table_match:
            continue
        tablename = table_match.group(1)
        body = _extract_class_body(text)
        bases = _parse_bases(text)
        fields = _parse_field_comments(body)
        seen = set(fields)
        _append_mixin_fields(bases, fields, seen)
        result[tablename] = "\n".join(fields)
    return result


def _normalize_cell_newlines(value: str) -> str:
    """统一为 Excel 可识别的 LF 换行。"""
    return value.replace("\r\n", "\n").replace("\r", "\n")


def format_field_column(ws) -> int:
    """为表字段列启用自动换行并按行数调整行高。"""
    ws.column_dimensions[FIELD_COL_LETTER].width = FIELD_COL_WIDTH
    formatted = 0
    for r in range(2, ws.max_row + 1):
        cell = ws.cell(r, FIELD_COL)
        if not cell.value:
            continue
        text = _normalize_cell_newlines(str(cell.value))
        if text != cell.value:
            cell.value = text
        cell.alignment = FIELD_WRAP_ALIGN
        line_count = text.count("\n") + 1
        height = min(MAX_ROW_HEIGHT_PT, max(MIN_ROW_HEIGHT_PT, line_count * LINE_HEIGHT_PT))
        if ws.row_dimensions[r].height is None or ws.row_dimensions[r].height < height:
            ws.row_dimensions[r].height = height
        formatted += 1
    return formatted


def main() -> None:
    field_map = collect_table_fields()
    wb = openpyxl.load_workbook(XLSX_PATH)
    ws = wb["Sheet1"]

    for merged in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(merged))

    filled = 0
    missing: list[str] = []
    for r in range(2, ws.max_row + 1):
        table = ws.cell(r, 4).value
        if not table or not str(table).strip():
            continue
        tablename = str(table).strip()
        text = field_map.get(tablename)
        if text:
            ws.cell(r, FIELD_COL).value = text
            filled += 1
        else:
            missing.append(tablename)

    fmt = format_field_column(ws)
    wb.save(XLSX_PATH)
    print(f"已填充 {filled} 行表字段，已格式化 {fmt} 行（自动换行+行高）-> {XLSX_PATH}")
    if missing:
        print("未找到模型:", ", ".join(missing))


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--format-only":
        wb = openpyxl.load_workbook(XLSX_PATH)
        ws = wb["Sheet1"]
        n = format_field_column(ws)
        wb.save(XLSX_PATH)
        print(f"已格式化 {n} 行表字段列 -> {XLSX_PATH}")
    else:
        main()
