from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
ADAPTER_TARGETS = {
    "cursor": ROOT_DIR / ".cursor" / "rules" / "agents.md",
    "trae": ROOT_DIR / ".trae" / "rules" / "agents.md",
}


def build_adapter_content(tool_name: str) -> str:
    """生成指定工具的 Agent 规则入口内容。

    Args:
        tool_name: 工具名称，用于标题展示。

    Returns:
        适配入口 Markdown 内容。
    """
    title = "Cursor" if tool_name == "cursor" else "Trae"
    lines = [
        "<!-- AUTO-GENERATED FROM .agents. DO NOT EDIT DIRECTLY. -->",
        "",
        f"# {title} Agent 规则入口",
        "",
        "本项目统一以 `.agents/` 作为 AI/Agent 规则与 Skill 的唯一源头。",
        "本文件仅用于让当前工具发现项目入口；请不要在这里维护独立规则正文。",
        "",
        "## 必读入口",
        "",
        "处理任务前先读取：",
        "",
        "- `.agents/README.md`",
        "- `.agents/rules/trials-monorepo-skills-read-policy.md`",
        "",
        "然后按任务路径与类型读取对应规则或 Skill：",
        "",
        "- Python 代码：`.agents/rules/trials-python-style.md`",
        "- trials-spider Worker：`.agents/skills/trials-spider-workers-structure/SKILL.md`",
        "- trials-spider 数据库：`.agents/skills/trials-spider-sqlite/SKILL.md`",
        "- trials-web-api：按任务读取 `.agents/rules/trials-web-api-*.md` 与 `.agents/skills/trials-web-api-*/SKILL.md`",
        "- trials-web-admin：按页面/弹窗/API 模型读取 `.agents/skills/trials-web-admin-*/SKILL.md`",
        "- trials-cfdi-captcha Worker：`.agents/skills/trials-cfdi-captcha-worker-development/SKILL.md`",
        "",
        "## 维护约定",
        "",
        "- 修改规范时只改 `.agents/`。",
        "- 不手改 `.cursor/` 或 `.trae/` 下由本脚本生成的适配文件。",
        "- 生成适配层：`python scripts/utils/sync_agent_adapters.py`。",
        "- 检查适配层是否过期：`python scripts/utils/sync_agent_adapters.py --check`。",
        "",
    ]
    return "\n".join(lines)


def sync_target(path: Path, content: str, *, check: bool) -> bool:
    """同步或检查单个适配文件。

    Args:
        path: 适配文件目标路径。
        content: 期望写入的 Markdown 内容。
        check: 为 True 时只检查文件是否已同步，不写入。

    Returns:
        文件已同步或写入成功时返回 True；检查发现漂移时返回 False。
    """
    expected = content

    # 检查模式只比较现有内容，避免在 CI 中产生文件改动。
    if check:
        # 缺失文件视为未同步，方便 CI 给出明确失败。
        if not path.exists():
            return False
        # 读取现有内容，与脚本生成结果做精确比较。
        current = path.read_text(encoding="utf-8")
        return current == expected

    # 写入前确保工具规则目录存在。
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(expected, encoding="utf-8", newline="\n")
    return True


def parse_args(argv: list[str]) -> argparse.Namespace:
    """解析命令行参数。

    Args:
        argv: 命令行参数列表。

    Returns:
        argparse 解析后的命名空间。
    """
    # 创建命令行解析器，提供同步与检查两种模式。
    parser = argparse.ArgumentParser(description="同步 .agents 到各工具适配入口。")
    # 检查模式用于 CI 或提交前验证，不产生文件改动。
    parser.add_argument(
        "--check",
        action="store_true",
        help="只检查生成文件是否最新，不写入文件。",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """同步 Cursor 与 Trae 的 Agent 适配入口。

    Args:
        argv: 可选命令行参数；为 None 时使用 sys.argv。

    Returns:
        进程退出码；0 表示成功，1 表示检查失败。
    """
    args = parse_args(sys.argv[1:] if argv is None else argv)
    stale_paths: list[Path] = []

    # 逐个工具生成相同策略、不同标题的薄入口文件。
    for tool_name, target_path in ADAPTER_TARGETS.items():
        # 根据工具名称生成对应标题的入口文件内容。
        content = build_adapter_content(tool_name)
        # 根据运行模式写入文件或检查文件是否过期。
        ok = sync_target(target_path, content, check=args.check)
        if not ok:
            stale_paths.append(target_path)

    # 检查模式发现漂移时，输出需重新生成的文件列表。
    if stale_paths:
        print("Agent adapter files are out of date:")
        for path in stale_paths:
            print(f"- {path.relative_to(ROOT_DIR)}")
        print("Run: python scripts/utils/sync_agent_adapters.py")
        return 1

    message = "Agent adapter files are up to date." if args.check else "Agent adapter files synced."
    print(message)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
