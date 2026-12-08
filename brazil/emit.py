from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.sanitize import clean


def emit(tool: Tool, result: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
    """Yield the full JSON (read by agents) plus one variable per top-level key
    (referenced by workflow nodes; must match the tool's output_schema).

    All strings are cleaned first (see brazil.sanitize): upstream text is untrusted."""
    result = clean(result)
    yield tool.create_json_message(result)
    for key, value in result.items():
        yield tool.create_variable_message(key, value)
