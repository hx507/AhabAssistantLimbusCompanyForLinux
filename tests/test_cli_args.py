from app.cli_args import requested_tool


def test_requested_tool_parses_flag_forms() -> None:
    assert requested_tool(["main.py", "--tool", "schemacraft"]) == "schemacraft"
    assert requested_tool(["main.py", "--tool=schemacraft"]) == "schemacraft"
    assert requested_tool(["aalc", "start", "--tool", "schemacraft"]) == "schemacraft"


def test_requested_tool_ignores_missing_or_unrelated_args() -> None:
    assert requested_tool(["main.py"]) is None
    assert requested_tool(["main.py", "start", "--exit", "6"]) is None
    assert requested_tool(["main.py", "--tool"]) is None
    assert requested_tool(["main.py", "--tool="]) is None
