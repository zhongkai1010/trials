"""
一键启动 trials 本地开发栈。

优先使用 Windows Terminal 单窗口 3 标签；未安装时回退为 3 个独立 cmd 窗口。
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

API_DOCS_URL = "http://127.0.0.1:8000/docs"
ADMIN_DEV_URL = "http://127.0.0.1:5173/"
_BROWSER_OPEN_DELAY_SECONDS = 3.0


def _python_cmd() -> str:
    if shutil.which("py"):
        return "py"
    return "python"


def _find_wt() -> str | None:
    wt = shutil.which("wt")
    if wt:
        return wt
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidate = Path(local_app) / "Microsoft" / "WindowsApps" / "wt.exe"
        if candidate.exists():
            return str(candidate)
    return None


def _build_commands(py: str) -> tuple[str, str, str]:
    api_cmd = f"{py} -m uvicorn app.main:app --reload"
    admin_cmd = "pnpm run dev"
    # 不用分号，避免 wt 把 ; 当成标签分隔符
    runner_cmd = f"set PYTHONPATH=%CD%&& {py} main.py"
    return api_cmd, admin_cmd, runner_cmd


def _schedule_open_dev_urls(py: str) -> None:
    """延迟打开开发页面；独立 Python 子进程执行，避免主脚本退出后任务被终止。"""
    delay = max(1, int(_BROWSER_OPEN_DELAY_SECONDS))
    opener_script = (
        "import os, time, webbrowser\n"
        f"delay = {delay}\n"
        f"urls = [{API_DOCS_URL!r}, {ADMIN_DEV_URL!r}]\n"
        "time.sleep(delay)\n"
        "for url in urls:\n"
        "    if os.name == 'nt':\n"
        "        os.startfile(url)\n"
        "    else:\n"
        "        webbrowser.open(url)\n"
    )
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    subprocess.Popen(
        [py, "-c", opener_script],
        creationflags=creationflags,
        close_fds=True,
    )


def _launch_in_wt(
    wt: str,
    *,
    api_dir: Path,
    admin_dir: Path,
    runner_dir: Path,
    api_cmd: str,
    admin_cmd: str,
    runner_cmd: str,
) -> None:
    subprocess.Popen(
        [
            wt,
            "-w",
            "0",
            "new-tab",
            "--title",
            "trials-web-api",
            "-d",
            str(api_dir),
            "cmd",
            "/k",
            api_cmd,
            ";",
            "new-tab",
            "--title",
            "trials-web-admin",
            "-d",
            str(admin_dir),
            "cmd",
            "/k",
            admin_cmd,
            ";",
            "new-tab",
            "--title",
            "trials-spider-runner",
            "-d",
            str(runner_dir),
            "cmd",
            "/k",
            runner_cmd,
        ],
        shell=False,
    )


def _launch_in_cmd_windows(
    *,
    api_dir: Path,
    admin_dir: Path,
    runner_dir: Path,
    api_cmd: str,
    admin_cmd: str,
    runner_cmd: str,
) -> None:
    creationflags = subprocess.CREATE_NEW_CONSOLE
    subprocess.Popen(
        ["cmd", "/k", f"cd /d {api_dir} && {api_cmd}"],
        creationflags=creationflags,
        shell=False,
    )
    subprocess.Popen(
        ["cmd", "/k", f"cd /d {admin_dir} && {admin_cmd}"],
        creationflags=creationflags,
        shell=False,
    )
    subprocess.Popen(
        ["cmd", "/k", f"cd /d {runner_dir} && {runner_cmd}"],
        creationflags=creationflags,
        shell=False,
    )


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    api_dir = root / "trials-web-api"
    admin_dir = root / "trials-web-admin"
    runner_dir = root / "trials-spider-runner"

    py = _python_cmd()
    api_cmd, admin_cmd, runner_cmd = _build_commands(py)

    print()
    print("=" * 60)
    print(" [dev] 启动 trials 本地开发栈")
    print("=" * 60)
    print(f" Python 命令: {py}")
    print(" 1. trials-web-api      API 接口")
    print(" 2. trials-web-admin     前端开发服务器")
    print(" 3. trials-spider-runner 任务执行器")
    print()

    wt = _find_wt()
    if wt is not None:
        print(" 使用 Windows Terminal（单窗口 3 标签，一次启动）...")
        print()
        _launch_in_wt(
            wt,
            api_dir=api_dir,
            admin_dir=admin_dir,
            runner_dir=runner_dir,
            api_cmd=api_cmd,
            admin_cmd=admin_cmd,
            runner_cmd=runner_cmd,
        )
        print(" 已在 Windows Terminal 中打开 3 个标签页。")
    else:
        print(" 未检测到 Windows Terminal，回退为 3 个独立 cmd 窗口...")
        print()
        _launch_in_cmd_windows(
            api_dir=api_dir,
            admin_dir=admin_dir,
            runner_dir=runner_dir,
            api_cmd=api_cmd,
            admin_cmd=admin_cmd,
            runner_cmd=runner_cmd,
        )
        print(" 三个服务已在独立终端窗口中启动。")

    _schedule_open_dev_urls(py)
    print(f" 约 {_BROWSER_OPEN_DELAY_SECONDS:.0f} 秒后将打开：")
    print(f"   - {API_DOCS_URL}")
    print(f"   - {ADMIN_DEV_URL}")
    print(" 关闭对应标签页或窗口即可停止各服务。")
    print("=" * 60)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
