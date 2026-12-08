import math
from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.client import get_json, obj
from brazil.documents import only_digits
from brazil.emit import emit


def _coord(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


class LookupCepTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        cep = only_digits(tool_parameters.get("cep", ""))
        if len(cep) != 8:
            raise ValueError("CEP must have exactly 8 digits (e.g. 89010-025).")

        data = get_json(f"cep/v2/{cep}", expect=dict)
        if data is None:
            yield from emit(self, {"found": False, "cep": cep})
            return

        coords = obj(obj(data.get("location")).get("coordinates"))
        yield from emit(
            self,
            {
                "found": True,
                "cep": data.get("cep") or cep,
                "state": data.get("state"),
                "city": data.get("city"),
                "neighborhood": data.get("neighborhood") or None,
                "street": data.get("street") or None,
                "ibge_city_code": obj(data.get("ibge")).get("city"),
                "latitude": _coord(coords.get("latitude")),
                "longitude": _coord(coords.get("longitude")),
            },
        )
