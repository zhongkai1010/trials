"""trials-spider 脚本命令行菜单。"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import ctypes
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar


SCRIPT_ROOT = Path(__file__).resolve().parent
SCRIPT_SUFFIXES = {".bat", ".cmd", ".py"}
EXCLUDED_NAMES = {"run_menu.py"}
MENU_COLUMNS = 3
MENU_COLUMN_GAP = 2
INDEX_LABEL_WIDTH = 6  # "[NNN] " 的可见宽度
T = TypeVar("T")
_ANSI_ESCAPE = re.compile(r"\033\[[0-9;]*m")


class Color:
    """控制台 ANSI 颜色。"""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    BLUE = "\033[34m"
    WHITE = "\033[37m"
    GRAY = "\033[90m"


@dataclass(frozen=True)
class ScriptItem:
    """可执行脚本菜单项。"""

    group: str
    path: Path

    @property
    def display_name(self) -> str:
        """返回用于菜单展示的相对路径。"""
        return str(self.path.relative_to(SCRIPT_ROOT))


def main() -> int:
    """启动脚本选择菜单。"""
    _enable_windows_ansi()
    while True:
        scripts = _discover_scripts()
        if not scripts:
            print(_paint("未发现可执行脚本。", Color.RED))
            return 1

        selected = _select_script(scripts)
        if selected is None:
            print(_paint("已退出。", Color.GRAY))
            return 0

        _run_script(selected)


def _discover_scripts() -> list[ScriptItem]:
    """扫描当前目录下的 bat/cmd/py 脚本。"""
    items: list[ScriptItem] = []
    for path in sorted(SCRIPT_ROOT.rglob("*"), key=_sort_key):
        if not path.is_file():
            continue
        if path.name in EXCLUDED_NAMES:
            continue
        if path.suffix.lower() not in SCRIPT_SUFFIXES:
            continue
        # 菜单入口 bat 不作为业务脚本展示，避免用户在菜单里再次打开菜单。
        if path.name.lower() == "run_menu.bat":
            continue

        rel = path.relative_to(SCRIPT_ROOT)
        group = rel.parts[0] if len(rel.parts) > 1 else "根目录"
        items.append(ScriptItem(group=group, path=path))
    return items


def _select_script(scripts: list[ScriptItem]) -> ScriptItem | None:
    """从完整脚本列表中选择脚本。"""
    while True:
        _print_script_menu(scripts)
        choice = input(_paint("请选择脚本编号，或输入 q 退出: ", Color.BOLD + Color.YELLOW)).strip().lower()
        if choice in {"q", "quit", "exit", "0"}:
            return None

        selected = _pick_by_number(scripts, choice)
        if selected is not None:
            return selected
        print(_paint("输入无效，请重新选择。", Color.RED))


def _run_script(item: ScriptItem) -> None:
    """执行用户选择的脚本并等待结束。"""
    print()
    print(_paint(f"开始执行: {item.display_name}", Color.BOLD + Color.GREEN))
    print(_paint("-" * 72, Color.GRAY))

    try:
        if item.path.suffix.lower() == ".py":
            # Python 脚本使用当前解释器执行，避免依赖 PATH 中的 python 命令。
            completed = subprocess.run([sys.executable, str(item.path)], cwd=item.path.parent)
        else:
            # bat/cmd 脚本交给 cmd 执行，保留脚本内部 cd、setlocal 等 Windows 行为。
            completed = subprocess.run(["cmd", "/c", str(item.path)], cwd=item.path.parent)
    except KeyboardInterrupt:
        print()
        print(_paint("脚本执行被中断。", Color.YELLOW))
        return
    except OSError as exc:
        print(_paint(f"脚本启动失败: {exc}", Color.RED))
        return

    print(_paint("-" * 72, Color.GRAY))
    if completed.returncode == 0:
        print(_paint("脚本执行完成。", Color.GREEN))
    else:
        print(_paint(f"脚本执行结束，退出码: {completed.returncode}", Color.RED))


def _print_script_menu(scripts: list[ScriptItem]) -> None:
    """按大类和小类输出树形脚本菜单。"""
    print()
    title = f" trials-spider 脚本菜单 | 共 {len(scripts)} 个脚本 "
    print(_paint("=" * len(title), Color.BLUE))
    print(_paint(title, Color.BOLD + Color.CYAN))
    print(_paint("=" * len(title), Color.BLUE))
    groups = _group_indexed_scripts(scripts)
    name_widths = _compute_name_column_widths(groups, MENU_COLUMNS)
    col_widths = [INDEX_LABEL_WIDTH + width for width in name_widths]
    for group_index, (group, indexed_items) in enumerate(groups.items(), 1):
        connector = "`--" if group_index == len(groups) else "+--"
        child_prefix = "   " if group_index == len(groups) else "|  "
        print(
            _paint(connector, Color.GRAY)
            + " "
            + _paint(group, Color.BOLD + Color.CYAN)
            + " "
            + _paint(f"({len(indexed_items)} 个脚本)", Color.GRAY)
        )
        cells = [
            _format_script_cell(
                script_index,
                item,
                name_width=name_widths[item_index % MENU_COLUMNS],
            )
            for item_index, (script_index, item) in enumerate(indexed_items)
        ]
        _print_cells_in_columns(
            cells,
            columns=MENU_COLUMNS,
            col_widths=col_widths,
            prefix=_paint(child_prefix, Color.GRAY),
            gap=MENU_COLUMN_GAP,
        )
    print()


def _format_script_cell(script_index: int, item: ScriptItem, *, name_width: int) -> str:
    """格式化单个脚本菜单单元格。"""
    label = _paint(f"[{script_index:>3}]", Color.YELLOW) + " "
    name = _paint(item.path.name, Color.WHITE)
    return label + _pad_visible(name, name_width)


def _compute_name_column_widths(
    groups: dict[str, list[tuple[int, ScriptItem]]],
    columns: int,
) -> list[int]:
    """按每组内的显示列位置计算脚本名称区的统一宽度。"""
    name_widths = [0] * columns
    for indexed_items in groups.values():
        for item_index, (_, item) in enumerate(indexed_items):
            col = item_index % columns
            name_widths[col] = max(name_widths[col], len(item.path.name))
    return name_widths


def _pad_visible(text: str, width: int) -> str:
    """在保留 ANSI 样式的前提下补齐可见宽度。"""
    pad = width - _visible_length(text)
    if pad <= 0:
        return text
    return text + " " * pad


def _visible_length(text: str) -> int:
    """计算去除 ANSI 转义后的可见字符长度。"""
    return len(_ANSI_ESCAPE.sub("", text))


def _print_cells_in_columns(
    cells: list[str],
    *,
    columns: int,
    col_widths: list[int],
    prefix: str = "",
    gap: int = MENU_COLUMN_GAP,
) -> None:
    """将菜单单元格按多列对齐输出。"""
    if not cells:
        return

    col_count = columns
    row_count = (len(cells) + col_count - 1) // col_count
    for row in range(row_count):
        line_parts = [prefix] if prefix else []
        for col in range(col_count):
            idx = row * col_count + col
            if idx < len(cells):
                cell = cells[idx]
                pad = col_widths[col] - _visible_length(cell)
                line_parts.append(cell + " " * max(pad, 0))
            else:
                line_parts.append(" " * col_widths[col])
            if col < col_count - 1:
                line_parts.append(" " * gap)
        print("".join(line_parts))


def _group_indexed_scripts(scripts: list[ScriptItem]) -> dict[str, list[tuple[int, ScriptItem]]]:
    """按大类分组并保留脚本全局编号。"""
    groups: dict[str, list[tuple[int, ScriptItem]]] = {}
    for index, item in enumerate(scripts, 1):
        groups.setdefault(item.group, []).append((index, item))
    return dict(sorted(groups.items(), key=lambda pair: _natural_key(pair[0])))


def _pick_by_number(items: list[T], value: str) -> T | None:
    """按用户输入编号从列表中取值。"""
    if not value.isdigit():
        return None
    index = int(value)
    if index < 1 or index > len(items):
        return None
    return items[index - 1]


def _sort_key(path: Path) -> tuple[tuple[object, ...], ...]:
    """按路径分段进行自然排序。"""
    rel = path.relative_to(SCRIPT_ROOT)
    return tuple(_natural_key(part) for part in rel.parts)


def _natural_key(value: str) -> tuple[object, ...]:
    """让 worker_2 排在 worker_10 前面。"""
    parts: list[object] = []
    current = ""
    is_digit = False
    for char in value:
        char_is_digit = char.isdigit()
        if current and char_is_digit != is_digit:
            parts.append(int(current) if is_digit else current.lower())
            current = ""
        current += char
        is_digit = char_is_digit
    if current:
        parts.append(int(current) if is_digit else current.lower())
    return tuple(parts)


def _paint(text: str, color: str) -> str:
    """在支持颜色的终端中给文本添加 ANSI 样式。"""
    if not _color_enabled():
        return text
    return f"{color}{text}{Color.RESET}"


def _color_enabled() -> bool:
    """判断当前输出是否适合显示 ANSI 颜色。"""
    if os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty() or os.environ.get("WT_SESSION") or os.environ.get("TERM_PROGRAM")


def _enable_windows_ansi() -> None:
    """启用 Windows 控制台 ANSI 颜色支持。"""
    if os.name != "nt":
        return
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        return


if __name__ == "__main__":
    # Windows 控制台在部分环境下依赖当前代码页，这里尽量启用 UTF-8 输出。
    if os.name == "nt":
        os.system("chcp 65001 > nul")
    raise SystemExit(main())
