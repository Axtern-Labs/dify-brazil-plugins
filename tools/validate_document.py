from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.documents import check_document
from brazil.emit import emit


class ValidateDocumentTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        yield from emit(self, check_document(tool_parameters.get("document", "")).as_dict())
