from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.emit import emit
from brazil.holidays import fetch_holidays


class ListHolidaysTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        try:
            year = int(float(tool_parameters.get("year")))
        except (TypeError, ValueError) as exc:
            raise ValueError("year must be a number, e.g. 2027.") from exc
        month = tool_parameters.get("month")
        holidays = fetch_holidays(year)
        if month not in (None, "", 0):
            m = int(float(month))
            if not 1 <= m <= 12:
                raise ValueError("month must be between 1 and 12.")
            holidays = [h for h in holidays if h["date"] and int(h["date"][5:7]) == m]
        yield from emit(self, {"year": year, "count": len(holidays), "holidays": holidays})
