"""运行 monorepo 全项目 Pyrefly 类型检查。

各子项目使用各自的 ``pyproject.toml`` 中 ``[tool.pyrefly]`` 配置（search-path、
project-excludes 等）；根目录 ``pyrefly.toml`` 仅作 monorepo 声明，不用于直接 check。

依赖安装::

    pip install pyrefly

示例::

    python scripts/utils/pyrefly_check.py
    python scripts/utils/pyrefly_check.py --report scripts/reports/pyrefly.txt
    python scripts/utils/pyrefly_check.py --quiet
    python scripts/utils/pyrefly_check.py --module trials-web-api
    python scripts/utils/pyrefly_check.py --errors-only
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPORT_DIR = ROOT / "scripts" / "reports"

MODULES: tuple[tuple[str, str], ...] = (
    ("trials-spider", "trials-spider"),
    ("trials-web-api", "trials-web-api"),
    ("trials-cfdi-captcha", "trials-cfdi-captcha"),
    ("trials-spider-runner", "trials-spider-runner"),
)


def _resolve_pyrefly(module_dir: Path) -> list[str]:
    """优先使用当前子项目 venv 中的 pyrefly。"""
    exe = module_dir / ".venv" / "Scripts" / "pyrefly.exe"
    if exe.is_file():
        return [str(exe)]
    if shutil.which("pyrefly"):
        return ["pyrefly"]
    return [sys.executable, "-m", "pyrefly"]


def _build_command(module_dir: Path, args: argparse.Namespace) -> list[str]:
    config = module_dir / "pyproject.toml"
    cmd = _resolve_pyrefly(module_dir) + ["check", "-c", str(config)]

    if args.report:
        report_path = Path(args.report)
        if not report_path.is_absolute():
            report_path = ROOT / report_path
        report_path.parent.mkdir(parents=True, exist_ok=True)
        cmd += ["--output", str(report_path), "--output-format", args.output_format]

    if args.summarize:
        cmd.append("--summarize-errors")

    if args.count_errors is not None:
        cmd.append(f"--count-errors={args.count_errors}")

    if args.quiet:
        cmd += ["--progress-bar", "no", "--summary=none"]
    else:
        cmd += ["--progress-bar", "simple"]

    if args.errors_only:
        cmd += ["--min-severity", "error"]
    else:
        cmd += ["--min-severity", "warn"]

    cmd += ["--relative-to", str(module_dir)]
    cmd += args.extra
    return cmd


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="运行 monorepo 各子项目 Pyrefly 类型检查",
    )
    parser.add_argument(
        "--module",
        choices=[name for name, _ in MODULES],
        help="仅检查指定子项目",
    )
    parser.add_argument(
        "--report",
        metavar="FILE",
        help="将诊断写入文件（多模块时追加写入）",
    )
    parser.add_argument(
        "--output-format",
        default="min-text",
        choices=["min-text", "full-text", "json", "github", "junit-xml", "omit-errors"],
        help="配合 --report 使用的输出格式，默认 min-text",
    )
    parser.add_argument(
        "--summarize",
        action="store_true",
        help="按目录汇总错误（传给 pyrefly --summarize-errors）",
    )
    parser.add_argument(
        "--count-errors",
        type=int,
        metavar="N",
        nargs="?",
        const=0,
        help="统计各错误类型数量；不传 N 时列出全部种类",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="关闭进度条与摘要行，适合 CI/重定向",
    )
    parser.add_argument(
        "--errors-only",
        action="store_true",
        help="仅展示 error 级别诊断（默认含 warn，如 unnecessary-type-conversion）",
    )
    parser.add_argument(
        "extra",
        nargs=argparse.REMAINDER,
        help="透传给 pyrefly check 的额外参数（建议用 -- 分隔）",
    )
    return parser.parse_args(argv)


def _run_module(
    name: str,
    rel_dir: str,
    args: argparse.Namespace,
    *,
    module_count: int,
) -> int:
    module_dir = ROOT / rel_dir
    config = module_dir / "pyproject.toml"
    if not config.is_file():
        print(f"[pyrefly] 跳过 {name}：未找到 {config}", file=sys.stderr)
        return 0

    module_args = argparse.Namespace(**vars(args))
    if args.report and module_count > 1:
        report_path = Path(args.report)
        if not report_path.is_absolute():
            report_path = ROOT / report_path
        module_args.report = str(
            report_path.parent / f"{report_path.stem}-{name}{report_path.suffix}"
        )

    cmd = _build_command(module_dir, module_args)
    print()
    print("=" * 60)
    print(f" [pyrefly] {name}")
    print("=" * 60)
    print(f"[pyrefly] cwd={module_dir}")
    print(f"[pyrefly] {' '.join(cmd)}")

    try:
        completed = subprocess.run(cmd, cwd=module_dir, check=False)
    except FileNotFoundError:
        print("未找到 pyrefly。请先安装: pip install pyrefly", file=sys.stderr)
        return 127

    if completed.returncode == 0:
        print(f"[pyrefly] {name} 检查通过")
    elif completed.returncode == 1:
        if args.errors_only:
            print(f"[pyrefly] {name} 存在类型错误（exit 1）", file=sys.stderr)
        else:
            print(f"[pyrefly] {name} 存在类型错误或警告（exit 1）", file=sys.stderr)
    else:
        print(f"[pyrefly] {name} 检查失败（exit {completed.returncode}）", file=sys.stderr)
    return completed.returncode


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.extra and args.extra[0] == "--":
        args.extra = args.extra[1:]

    modules = MODULES
    if args.module:
        modules = tuple((n, d) for n, d in MODULES if n == args.module)

    if args.report and len(modules) == 1:
        report_path = Path(args.report)
        if not report_path.is_absolute():
            report_path = ROOT / report_path
        report_path.parent.mkdir(parents=True, exist_ok=True)

    exit_code = 0
    for name, rel_dir in modules:
        code = _run_module(name, rel_dir, args, module_count=len(modules))
        if code != 0:
            exit_code = code

    print()
    print("=" * 60)
    if exit_code == 0:
        print(" [pyrefly] 全部子项目检查通过")
    elif args.errors_only:
        print(f" [pyrefly] 完成，存在类型错误（exit {exit_code}）")
    else:
        print(f" [pyrefly] 完成，存在类型错误或警告（exit {exit_code}）")
    print("=" * 60)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
