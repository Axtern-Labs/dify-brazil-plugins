import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run_tool(tool_cls, params: dict) -> tuple[dict, dict]:
    """Invoke a tool through the real dify_plugin SDK.

    Returns (json_payload, variables) collected from the yielded messages.
    """
    tool = tool_cls.from_credentials({})
    payload, variables = {}, {}
    for msg in tool.invoke(params):
        kind = msg.type.value if hasattr(msg.type, "value") else str(msg.type)
        if kind == "json":
            payload = msg.message.json_object
        elif kind == "variable":
            variables[msg.message.variable_name] = msg.message.variable_value
    return payload, variables


@pytest.fixture
def run():
    return run_tool
