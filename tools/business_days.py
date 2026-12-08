from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.emit import emit
from brazil.holidays import (
    HolidayCalendar,
    add_business_days,
    count_business_days,
    parse_date,
    parse_int,
    today_in_brazil,
)

MAX_SPAN_DAYS = 3660  # ~10 years, keeps the number of holiday lookups bounded


class BusinessDaysTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        start_raw = tool_parameters.get("start_date")
        start_is_today = start_raw in (None, "")
        start = today_in_brazil() if start_is_today else parse_date(start_raw, "start_date")
        end_raw = tool_parameters.get("end_date")
        add_raw = tool_parameters.get("add_days")
        has_end = end_raw not in (None, "")
        has_add = add_raw not in (None, "")
        if has_end == has_add:
            raise ValueError("Provide either end_date (to count business days) or add_days (to compute a due date), not both.")

        cal = HolidayCalendar()
        if has_end:
            end = parse_date(end_raw, "end_date")
            if (end - start).days > MAX_SPAN_DAYS:
                raise ValueError("The interval cannot exceed 10 years.")
            count, holidays = count_business_days(cal, start, end)
            result = {
                "mode": "count",
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "business_days": count,
                "result_date": end.isoformat(),
                "holidays_in_range": holidays,
            }
        else:
            days = parse_int(add_raw, "add_days")
            if abs(days) > 2500:
                raise ValueError("add_days must be between -2500 and 2500.")
            target, holidays = add_business_days(cal, start, days)
            result = {
                "mode": "add",
                "start_date": start.isoformat(),
                "end_date": None,
                "business_days": days,
                "result_date": target.isoformat(),
                "holidays_in_range": holidays,
            }
        result["note"] = "Weekends and Brazilian national holidays are excluded; state and municipal holidays are not." + (
            " start_date was not given, so today's date in Brasília time was used." if start_is_today else ""
        )
        yield from emit(self, result)
