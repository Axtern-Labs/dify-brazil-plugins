"""National holidays (BrasilAPI) and business-day arithmetic."""

from __future__ import annotations

import math
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any

from brazil.client import BrasilApiError, dicts, get_json

# Brasília time (America/Sao_Paulo) has been a fixed UTC-3 since DST was abolished in 2019.
# A fixed offset avoids depending on the tz database being present in the plugin runtime.
BRASILIA_TZ = timezone(timedelta(hours=-3), "BRT")

MIN_YEAR = 1900
MAX_YEAR = 2199
# Total time budget for all holiday requests of one tool call; below the plugin's
# MAX_REQUEST_TIMEOUT (120 s, main.py) so the user gets a clean error instead of a kill.
CALENDAR_BUDGET_SECONDS = 90.0


def parse_int(value: Any, field: str) -> int:
    """Parse an integer parameter (Dify may send 5, 5.0 or "5"); never raises anything but ValueError."""
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be an integer.") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field} must be an integer.")
    return int(number)


def fetch_holidays(year: int, deadline: float | None = None) -> list[dict]:
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise ValueError(f"Year must be between {MIN_YEAR} and {MAX_YEAR}.")
    data = get_json(f"feriados/v1/{year}", expect=list, deadline=deadline)
    holidays = []
    for h in dicts(data):
        raw = h.get("date")
        try:
            day = date.fromisoformat(str(raw))
        except ValueError as exc:
            raise BrasilApiError("BrasilAPI returned a holiday with an invalid date.") from exc
        holidays.append({"date": day.isoformat(), "name": h.get("name"), "type": h.get("type"), "weekday": h.get("weekday")})
    return holidays


class HolidayCalendar:
    """Lazily loads national holidays per year, once per tool invocation, within a shared time budget."""

    def __init__(self, budget_seconds: float = CALENDAR_BUDGET_SECONDS) -> None:
        self._by_year: dict[int, dict[date, str]] = {}
        self._deadline = time.monotonic() + budget_seconds

    def _year(self, year: int) -> dict[date, str]:
        if year not in self._by_year:
            self._by_year[year] = {
                date.fromisoformat(h["date"]): h["name"] for h in fetch_holidays(year, deadline=self._deadline)
            }
        return self._by_year[year]

    def holiday_name(self, d: date) -> str | None:
        return self._year(d.year).get(d)

    def is_business_day(self, d: date) -> bool:
        return d.weekday() < 5 and self.holiday_name(d) is None


def today_in_brazil(now: datetime | None = None) -> date:
    """Today's date in Brasília time (the model does not know the current date)."""
    return (now or datetime.now(timezone.utc)).astimezone(BRASILIA_TZ).date()


def parse_date(value: str, field: str) -> date:
    try:
        d = date.fromisoformat(str(value).strip()[:10])
    except ValueError as exc:
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format.") from exc
    if not MIN_YEAR <= d.year <= MAX_YEAR:
        # Also keeps date arithmetic far from date.min/date.max (no OverflowError).
        raise ValueError(f"{field} must be between {MIN_YEAR}-01-01 and {MAX_YEAR}-12-31.")
    return d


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
