from collections.abc import Generator
import re
import unicodedata
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.client import dicts, get_json
from brazil.emit import emit

MAX_RESULTS = 10

# Brands whose everyday name does not appear in the registered (Banco Central) name,
# mapped to a term that does. Keys and values are accent-folded and lower-case.
BRAND_ALIASES = {
    "nubank": "nu pagamentos",
    "nu bank": "nu pagamentos",
    "pagbank": "pagseguro",
    "pag bank": "pagseguro",
    "banrisul": "estado do rio grande do sul",
    "next": "bco bradesco s.a.",
    "bb": "banco do brasil",
    "cef": "caixa economica federal",
    "mercadopago": "mercado pago",
}


def _fold(text: Any) -> str:
    text = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(c for c in text if not unicodedata.combining(c)).lower()


def _matches(b: dict, term: str) -> bool:
    return term in _fold(b.get("name")) or term in _fold(b.get("fullName")) or term == str(b.get("ispb"))


def search_banks(all_banks: list[dict], query: str) -> list[dict]:
    """Banks matching the query; a known brand alias is searched first, then the query itself."""
    q = _fold(query).strip()
    terms = [BRAND_ALIASES[q], q] if q in BRAND_ALIASES else [q]
    found: list[dict] = []
    for term in terms:
        found += [b for b in all_banks if _matches(b, term) and b not in found]
    return found[:MAX_RESULTS]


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
            banks = [_bank(b) for b in search_banks(all_banks, query)]
        yield from emit(self, {"found": bool(banks), "count": len(banks), "banks": banks})
