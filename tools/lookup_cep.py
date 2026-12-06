from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.client import get_json
from brazil.documents import only_digits
from brazil.emit import emit


class LookupCepTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        cep = only_digits(tool_parameters.get("cep", ""))
        if len(cep) != 8:
            raise ValueError("CEP must have exactly 8 digits (e.g. 89010-025).")

        data = get_json(f"cep/v2/{cep}")
        if data is None:
            yield from emit(self, {"found": False, "cep": cep})
            return

        coords = ((data.get("location") or {}).get("coordinates") or {})
        lat, lon = coords.get("latitude"), coords.get("longitude")
        yield from emit(
            self,
            {
                "found": True,
                "cep": data.get("cep") or cep,
                "state": data.get("state"),
                "city": data.get("city"),
                "neighborhood": data.get("neighborhood") or None,
                "street": data.get("street") or None,
                "ibge_city_code": (data.get("ibge") or {}).get("city"),
                "latitude": float(lat) if lat not in (None, "") else None,
                "longitude": float(lon) if lon not in (None, "") else None,
            },
        )
