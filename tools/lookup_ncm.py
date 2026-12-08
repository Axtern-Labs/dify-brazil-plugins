from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.client import dicts, get_json
from brazil.documents import only_digits
from brazil.emit import emit

MAX_RESULTS = 20


def _item(n: dict) -> dict:
    act = " ".join(str(p) for p in [n.get("tipo_ato"), n.get("numero_ato"), n.get("ano_ato")] if p)
    end = n.get("data_fim")
    return {
        "code": n.get("codigo"),
        "description": n.get("descricao"),
        "start_date": n.get("data_inicio"),
        "end_date": None if end == "9999-12-31" else end,
        "legal_act": act or None,
    }


class LookupNcmTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        code = only_digits(tool_parameters.get("code") or "")
        query = str(tool_parameters.get("query") or "").strip()
        if not code and not query:
            raise ValueError("Provide an NCM code (e.g. 8504.10.00) or a description to search (e.g. coffee).")

        if code:
            if len(code) != 8:
                raise ValueError("NCM code must have 8 digits (e.g. 8504.10.00). Use query to search by description.")
            data = get_json(f"ncm/v1/{code}", expect=dict)
            items = [_item(data)] if data else []
        else:
            data = get_json("ncm/v1", params={"search": query}, expect=list)
            items = [_item(n) for n in dicts(data)][:MAX_RESULTS]
        yield from emit(self, {"found": bool(items), "count": len(items), "items": items})
