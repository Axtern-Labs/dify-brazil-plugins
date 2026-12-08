from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.emit import emit
from brazil.holidays import fetch_holidays, parse_int


class ListHolidaysTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        year = parse_int(tool_parameters.get("year"), "year")
        month = tool_parameters.get("month")
        m = None
        if month not in (None, "", 0):
            m = parse_int(month, "month")
            if not 1 <= m <= 12:
                raise ValueError("month must be between 1 and 12.")
        holidays = fetch_holidays(year)  # dates are validated ISO strings
        if m is not None:
            holidays = [h for h in holidays if int(h["date"][5:7]) == m]
        yield from emit(self, {"year": year, "count": len(holidays), "holidays": holidays})
