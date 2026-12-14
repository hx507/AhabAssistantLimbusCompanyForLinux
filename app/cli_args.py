"""命令行参数解析辅助。"""

from __future__ import annotations

SUPPORTED_CLI_TOOLS = ("schemacraft",)


def requested_tool(argv: list[str]) -> str | None:
    """返回 ``--tool <name>`` 指定的工具名；未指定时返回 None。"""
    args = argv[1:]
    for index, arg in enumerate(args):
        if arg == "--tool":
            return args[index + 1] if index + 1 < len(args) else None
        if arg.startswith("--tool="):
            return arg.split("=", 1)[1] or None
    return None
