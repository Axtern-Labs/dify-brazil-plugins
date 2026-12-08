from collections.abc import Generator
import re
import unicodedata
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.client import dicts, get_json
from brazil.emit import emit

MAX_RESULTS = 10


def _fold(text: Any) -> str:
    text = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def _bank(b: dict) -> dict:
    return {
        "code": b.get("code"),
        "ispb": b.get("ispb"),
        "name": b.get("name"),
        "full_name": b.get("fullName"),
    }


class LookupBankTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        code = str(tool_parameters.get("code") or "").strip()
        query = str(tool_parameters.get("query") or "").strip()
        if not code and not query:
            raise ValueError("Provide a bank code (e.g. 341) or a name to search (e.g. Itau).")

        if code:
            if not re.fullmatch(r"0*[0-9]{1,3}", code):
                raise ValueError("code must be the numeric bank code (COMPE, up to 3 digits), e.g. 1, 237, 341.")
            data = get_json(f"banks/v1/{int(code)}", expect=dict)
            banks = [_bank(data)] if data else []
        else:
            all_banks = dicts(get_json("banks/v1", expect=list))
            q = _fold(query)
            banks = [
                _bank(b)
                for b in all_banks
                if q in _fold(b.get("name")) or q in _fold(b.get("fullName")) or q == str(b.get("ispb"))
            ][:MAX_RESULTS]
        yield from emit(self, {"found": bool(banks), "count": len(banks), "banks": banks})
