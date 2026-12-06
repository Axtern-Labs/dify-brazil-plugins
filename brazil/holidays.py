"""National holidays (BrasilAPI) and business-day arithmetic."""

from __future__ import annotations

from datetime import date, timedelta

from brazil.client import get_json

MIN_YEAR = 1900
MAX_YEAR = 2199


def fetch_holidays(year: int) -> list[dict]:
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise ValueError(f"Year must be between {MIN_YEAR} and {MAX_YEAR}.")
    data = get_json(f"feriados/v1/{year}")
    if not data:
        return []
    return [
        {"date": h.get("date"), "name": h.get("name"), "type": h.get("type"), "weekday": h.get("weekday")}
        for h in data
    ]


class HolidayCalendar:
    """Lazily loads national holidays per year, once per tool invocation."""

    def __init__(self) -> None:
        self._by_year: dict[int, dict[date, str]] = {}

    def _year(self, year: int) -> dict[date, str]:
        if year not in self._by_year:
            self._by_year[year] = {
                date.fromisoformat(h["date"]): h["name"] for h in fetch_holidays(year) if h.get("date")
            }
        return self._by_year[year]

    def holiday_name(self, d: date) -> str | None:
        return self._year(d.year).get(d)

    def is_business_day(self, d: date) -> bool:
        return d.weekday() < 5 and self.holiday_name(d) is None


def parse_date(value: str, field: str) -> date:
    try:
        return date.fromisoformat(str(value).strip()[:10])
    except ValueError as exc:
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format.") from exc


def add_business_days(cal: HolidayCalendar, start: date, days: int) -> tuple[date, list[dict]]:
    """Move `days` business days from `start` (start itself is not counted).

    Negative values move backwards. Returns the result date and the holidays skipped.
    """
    step = 1 if days >= 0 else -1
    remaining = abs(days)
    current = start
    skipped: list[dict] = []
    while remaining:
        current += timedelta(days=step)
        name = cal.holiday_name(current)
        if current.weekday() < 5 and name is None:
            remaining -= 1
        elif name is not None and current.weekday() < 5:
            skipped.append({"date": current.isoformat(), "name": name})
    return current, skipped


def count_business_days(cal: HolidayCalendar, start: date, end: date) -> tuple[int, list[dict]]:
    """Business days in the interval (start, end] — start excluded, end included."""
    if end < start:
        raise ValueError("end_date must be on or after start_date.")
    count = 0
    holidays: list[dict] = []
    current = start
    while current < end:
        current += timedelta(days=1)
        name = cal.holiday_name(current)
        if current.weekday() < 5 and name is None:
            count += 1
        elif name is not None and current.weekday() < 5:
            holidays.append({"date": current.isoformat(), "name": name})
    return count, holidays
