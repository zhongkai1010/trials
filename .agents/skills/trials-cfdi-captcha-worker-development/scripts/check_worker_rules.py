from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Iterable

MONOREPO_ROOT = Path(__file__).resolve().parents[4]
PROJECT_ROOT = MONOREPO_ROOT / "trials-cfdi-captcha"
WORKERS_DIR = PROJECT_ROOT / "src" / "workers"
MAIN_FILE = PROJECT_ROOT / "src" / "main.py"


def _iter_worker_files() -> Iterable[Path]:
    return sorted(WORKERS_DIR.glob("*.py"))


def _logical_worker_stem(path: Path) -> str:
    """文件名可为 1_download.py，与 main 注册的 download 对应。"""
    stem = path.stem
    m = re.match(r"^\d+_(.+)$", stem)
    return m.group(1) if m else stem


def _parse_module(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _check_worker_file(path: Path) -> list[str]:
    errors: list[str] = []
    module = _parse_module(path)

    func_defs = [n for n in module.body if isinstance(n, ast.FunctionDef)]
    public_funcs = [f.name for f in func_defs if not f.name.startswith("_")]
    helper_funcs = [f for f in func_defs if f.name.startswith("_")]

    if public_funcs != ["worker"]:
        errors.append(f"{path}: 仅允许一个对外函数 worker，当前 public={public_funcs}")
    else:
        worker_fn = next((f for f in func_defs if f.name == "worker"), None)
        if worker_fn is not None:
            arg_count = len(worker_fn.args.args)
            has_vararg = worker_fn.args.vararg is not None or worker_fn.args.kwarg is not None
            if arg_count != 1 or has_vararg:
                errors.append(f"{path}: worker 必须只接收一个参数 config")
            elif worker_fn.args.args[0].arg != "config":
                errors.append(f"{path}: worker 参数名必须为 config")

    has_all_worker = False
    for node in module.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "__all__":
                if isinstance(node.value, ast.List):
                    values = [e.value for e in node.value.elts if isinstance(e, ast.Constant)]
                    has_all_worker = values == ["worker"]
    if not has_all_worker:
        errors.append(f"{path}: 必须声明 __all__ = ['worker']")

    for helper in helper_funcs:
        doc = ast.get_docstring(helper) or ""
        if "Args:" not in doc:
            errors.append(f"{path}:{helper.name} 缺少 Args 参数说明")
        if "Examples:" not in doc:
            errors.append(f"{path}:{helper.name} 缺少 Examples 调用示例")

    return errors


def _check_no_nested_defs_in_worker(path: Path) -> list[str]:
    """
    worker 内禁止嵌套 def / async def，辅助逻辑须放在模块顶层 _ 前缀函数。
    """
    module = _parse_module(path)
    errors: list[str] = []
    worker_fn = next(
        (n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "worker"),
        None,
    )
    if worker_fn is None:
        return errors
    for node in ast.walk(worker_fn):
        if node is worker_fn:
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            errors.append(
                f"{path}:{node.lineno}: 禁止在 worker 内嵌套定义函数 {node.name!r}，"
                f"请改为模块级以下划线开头的辅助函数，见 .agents/skills/trials-cfdi-captcha-worker-development/SKILL.md"
            )
    return errors


_LOG_METHODS = frozenset({"info", "warning", "error", "debug", "exception", "critical", "log"})

# 步骤日志禁用：旧式「步骤N开始/完成/处理中」或「【步骤…」等
_STEP_LOG_BANNED = (
    re.compile(r"【步骤"),
    re.compile(r"步骤[0-9]+开始"),
    re.compile(r"步骤[0-9]+完成"),
    re.compile(r"步骤[0-9]+处理中"),
)


def _string_from_log_first_arg(arg: ast.expr) -> str | None:
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return arg.value
    if isinstance(arg, ast.JoinedStr):
        parts: list[str] = []
        for v in arg.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
        return "".join(parts) if parts else None
    return None


def _check_step_log_style(path: Path) -> list[str]:
    """禁止 worker 内用 logger.info 写旧式步骤文案；应使用 log_step / log_step_detail。"""
    module = _parse_module(path)
    errors: list[str] = []
    for node in ast.walk(module):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        if func.attr not in _LOG_METHODS:
            continue
        if not node.args:
            continue
        text = _string_from_log_first_arg(node.args[0])
        if text is None:
            continue
        for pat in _STEP_LOG_BANNED:
            if pat.search(text):
                errors.append(
                    f"{path}: 步骤日志不符合规范（匹配 {pat.pattern!r}），应使用 "
                    f"log_step / log_step_detail，见 .agents/skills/trials-cfdi-captcha-worker-development/SKILL.md"
                )
                break
    return errors


def _check_log_step_region_layout(path: Path) -> list[str]:
    """
    log_step 后须空一行再写 # region；文件内 # region / # endregion 须成对。
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    module = _parse_module(path)
    errors: list[str] = []

    for node in ast.walk(module):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        is_log_step = (isinstance(fn, ast.Name) and fn.id == "log_step") or (
            isinstance(fn, ast.Attribute) and fn.attr == "log_step"
        )
        if not is_log_step:
            continue
        end = getattr(node, "end_lineno", None)
        if end is None:
            continue
        # AST end_lineno 为 1-based；紧接的下一行索引为 end（0-based）
        idx = end
        if idx >= len(lines):
            errors.append(f"{path}:{node.lineno}: log_step 后缺少空行与 # region（已到文件末尾）")
            continue
        if lines[idx].strip() != "":
            errors.append(
                f"{path}:{node.lineno}: log_step 后须先空一行再写 # region，"
                f"第 {idx + 1} 行应为空行，实际为 {lines[idx].strip()[:48]!r}"
            )
            continue
        idx += 1
        while idx < len(lines) and lines[idx].strip() == "":
            idx += 1
        if idx >= len(lines) or not lines[idx].lstrip().startswith("# region"):
            errors.append(
                f"{path}:{node.lineno}: log_step 后须接 # region（在跳过连续空行后的第一行）"
            )

    n_reg = sum(1 for ln in lines if ln.lstrip().startswith("# region"))
    n_end = sum(1 for ln in lines if ln.lstrip().startswith("# endregion"))
    if n_reg != n_end:
        errors.append(f"{path}: # region（{n_reg}）与 # endregion（{n_end}）数量须一致")

    return errors


_LOG_STEP_CALL_RE = re.compile(r"\blog_step\s*\(")


def _check_no_executable_between_endregion_and_log_step(path: Path) -> list[str]:
    """
    # endregion 与下一个 log_step 之间仅允许空行或整行注释。
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    errors: list[str] = []
    for ei, line in enumerate(lines):
        if line.lstrip() != "# endregion":
            continue
        next_ls: int | None = None
        for j in range(ei + 1, len(lines)):
            if _LOG_STEP_CALL_RE.search(lines[j]):
                next_ls = j
                break
        if next_ls is None:
            continue
        for k in range(ei + 1, next_ls):
            raw = lines[k]
            st = raw.strip()
            if not st or st.startswith("#"):
                continue
            snippet = st if len(st) <= 64 else st[:61] + "..."
            errors.append(
                f"{path}:第{k + 1}行：「# endregion」与下一个 log_step 之间仅允许空行或整行注释，"
                f"可执行代码应移入上一步或下一步的 # region。当前：{snippet!r}"
            )
    return errors


def _collect_registered_workers(main_path: Path) -> set[str]:
    module = _parse_module(main_path)
    registered: set[str] = set()

    def _extract_from_value(value: ast.AST) -> None:
        if not isinstance(value, (ast.Tuple, ast.List)):
            return
        for elt in value.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                registered.add(elt.value)

    for node in module.body:
        if isinstance(node, ast.Assign):
            if not any(isinstance(t, ast.Name) and t.id == "_WORKER_IDS" for t in node.targets):
                continue
            _extract_from_value(node.value)
        elif isinstance(node, ast.AnnAssign):
            if not isinstance(node.target, ast.Name) or node.target.id != "_WORKER_IDS":
                continue
            if node.value is None:
                continue
            _extract_from_value(node.value)
    return registered


def _check_main_registration() -> list[str]:
    errors: list[str] = []
    worker_names = {_logical_worker_stem(p) for p in _iter_worker_files()}
    registered = _collect_registered_workers(MAIN_FILE)
    missing = sorted(worker_names - registered)
    if missing:
        errors.append(f"{MAIN_FILE}: _WORKER_IDS 缺少注册项: {missing}")
    main_text = MAIN_FILE.read_text(encoding="utf-8")
    if "src/config.yaml" not in main_text:
        errors.append(f"{MAIN_FILE}: 未检测到统一配置文件 src/config.yaml")
    return errors


def main() -> int:
    errors: list[str] = []

    if not WORKERS_DIR.exists():
        print(f"[ERROR] workers 目录不存在: {WORKERS_DIR}")
        return 1
    if not MAIN_FILE.exists():
        print(f"[ERROR] main 文件不存在: {MAIN_FILE}")
        return 1

    for worker_file in _iter_worker_files():
        errors.extend(_check_worker_file(worker_file))
        errors.extend(_check_no_nested_defs_in_worker(worker_file))
        errors.extend(_check_step_log_style(worker_file))
        errors.extend(_check_log_step_region_layout(worker_file))
        errors.extend(_check_no_executable_between_endregion_and_log_step(worker_file))
    errors.extend(_check_main_registration())

    if errors:
        print("[FAIL] worker 规则巡检未通过:")
        for err in errors:
            print(f"- {err}")
        return 1

    print("[PASS] worker 规则巡检通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
