"""Security / robustness tests: redirects, response size and time limits, malformed
upstream data and hostile inputs. BrasilAPI is mocked; no network."""

import gzip
import json
import time

import pytest
import responses

from brazil import client
from brazil.client import BASE_URL, BrasilApiError, get_json, read_limited
from brazil.holidays import HolidayCalendar
from tools.business_days import BusinessDaysTool
from tools.list_holidays import ListHolidaysTool
from tools.lookup_bank import LookupBankTool
from tools.lookup_cep import LookupCepTool
from tools.lookup_cnpj import LookupCnpjTool
from tools.lookup_ncm import LookupNcmTool

METADATA_URL = "http://169.254.169.254/latest/meta-data/"


class FakeResponse:
    """Minimal stand-in for a streamed requests.Response."""

    def __init__(self, chunks, headers=None, delay=0.0):
        self._chunks, self.headers, self._delay = chunks, headers or {}, delay

    def iter_content(self, _size):
        for c in self._chunks:
            if self._delay:
                time.sleep(self._delay)
            yield c


# --- 1. Redirects --------------------------------------------------------------------


@responses.activate
@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_redirect_is_not_followed(status):
    responses.get(f"{BASE_URL}/cep/v2/89010025", status=status, headers={"Location": METADATA_URL})
    responses.get(METADATA_URL, json={"leaked": "instance-metadata"})
    with pytest.raises(BrasilApiError, match="redirect"):
        get_json("cep/v2/89010025")
    assert [c.request.url for c in responses.calls] == [f"{BASE_URL}/cep/v2/89010025"]


@responses.activate
def test_redirect_surfaces_through_tool(run):
    responses.get(f"{BASE_URL}/cep/v2/89010025", status=302, headers={"Location": METADATA_URL})
    responses.get(METADATA_URL, json={"leaked": "instance-metadata"})
    with pytest.raises(BrasilApiError, match="not followed"):
        run(LookupCepTool, {"cep": "89010-025"})
    assert len(responses.calls) == 1


# --- 2. Size and time limits ---------------------------------------------------------


@responses.activate
def test_declared_oversized_body_is_rejected(monkeypatch):
    monkeypatch.setattr(client, "MAX_BYTES", 1000)
    responses.get(f"{BASE_URL}/banks/v1", body=json.dumps([{"name": "x" * 5000}]))
    with pytest.raises(BrasilApiError, match="too large"):
        get_json("banks/v1")


def test_streamed_body_without_length_is_capped(monkeypatch):
    monkeypatch.setattr(client, "MAX_BYTES", 1000)
    resp = FakeResponse([b"a" * 600, b"a" * 600, b"never read"])
    with pytest.raises(BrasilApiError, match="too large"):
        read_limited(resp, time.monotonic() + 10)


@responses.activate
def test_gzip_bomb_is_capped_after_decompression(monkeypatch):
    monkeypatch.setattr(client, "MAX_BYTES", 10_000)
    bomb = gzip.compress(b"[" + b" " * 2_000_000 + b"]")  # ~2 KB compressed, 2 MB decompressed
    assert len(bomb) < 10_000
    responses.get(f"{BASE_URL}/banks/v1", body=bomb, headers={"Content-Encoding": "gzip"})
    with pytest.raises(BrasilApiError, match="too large"):
        get_json("banks/v1")


def test_slow_drip_body_hits_total_deadline():
    resp = FakeResponse([b"a"] * 50, delay=0.02)
    with pytest.raises(BrasilApiError, match="in time"):
        read_limited(resp, time.monotonic() + 0.1)


def test_expired_deadline_makes_no_request():
    # No responses mock active: a real request would fail differently or hit the network.
    with responses.RequestsMock() as rsps:
        with pytest.raises(BrasilApiError, match="in time"):
            get_json("feriados/v1/2026", deadline=time.monotonic() - 1)
        assert len(rsps.calls) == 0


def test_holiday_calendar_budget_is_shared():
    cal = HolidayCalendar(budget_seconds=0)
    with responses.RequestsMock() as rsps:
        with pytest.raises(BrasilApiError, match="in time"):
            cal.holiday_name(__import__("datetime").date(2026, 1, 1))
        assert len(rsps.calls) == 0


@responses.activate
def test_request_uses_no_redirects_stream_and_bounded_timeouts(monkeypatch):
    seen = {}
    real_get = client.requests.get

    def spy(*args, **kwargs):
        seen.update(kwargs)
        return real_get(*args, **kwargs)

    monkeypatch.setattr(client.requests, "get", spy)
    responses.get(f"{BASE_URL}/banks/v1", json=[])
    get_json("banks/v1")
    assert seen["allow_redirects"] is False and seen["stream"] is True
    connect, read = seen["timeout"]
    assert connect <= client.CONNECT_TIMEOUT and read <= client.READ_TIMEOUT


# --- 5a. Malformed upstream data -----------------------------------------------------


@responses.activate
def test_cnpj_unexpected_top_level_type(run):
    responses.get(f"{BASE_URL}/cnpj/v1/00000000000191", json=["not", "an", "object"])
    with pytest.raises(BrasilApiError, match="unexpected format"):
        run(LookupCnpjTool, {"cnpj": "00000000000191"})


@responses.activate
def test_cnpj_junk_nested_lists_are_ignored(run):
    responses.get(
        f"{BASE_URL}/cnpj/v1/00000000000191",
        json={"razao_social": "X", "cnaes_secundarios": ["junk", None, {"codigo": 1, "descricao": "ok"}], "qsa": "junk"},
    )
    payload, _ = run(LookupCnpjTool, {"cnpj": "00000000000191", "include_partners": True})
    assert payload["secondary_activities"] == [{"code": "1", "description": "ok"}]
    assert payload["partners"] == []


@responses.activate
def test_holidays_unexpected_top_level_type(run):
    responses.get(f"{BASE_URL}/feriados/v1/2026", json={"message": "oops"})
    with pytest.raises(BrasilApiError, match="unexpected format"):
        run(ListHolidaysTool, {"year": 2026})


@responses.activate
def test_holidays_invalid_date_is_upstream_error(run):
    responses.get(f"{BASE_URL}/feriados/v1/2026", json=[{"date": "25/12/2026", "name": "Natal"}])
    with pytest.raises(BrasilApiError, match="invalid date"):
        run(BusinessDaysTool, {"start_date": "2026-12-18", "add_days": 5})


@responses.activate
def test_cep_junk_location_gives_null_coordinates(run):
    responses.get(
        f"{BASE_URL}/cep/v2/89010025",
        json={"cep": "89010025", "city": "Blumenau", "ibge": "junk",
              "location": {"coordinates": {"latitude": "abc", "longitude": "inf"}}},
    )
    payload, _ = run(LookupCepTool, {"cep": "89010025"})
    assert payload["latitude"] is None and payload["longitude"] is None
    assert payload["ibge_city_code"] is None


@responses.activate
def test_bank_list_with_junk_items(run):
    responses.get(f"{BASE_URL}/banks/v1", json=["junk", None, {"code": 341, "name": "ITAU", "fullName": "Itau"}])
    payload, _ = run(LookupBankTool, {"query": "itau"})
    assert payload["count"] == 1


@responses.activate
def test_ncm_search_unexpected_type(run):
    responses.get(f"{BASE_URL}/ncm/v1", json={"not": "a list"})
    with pytest.raises(BrasilApiError, match="unexpected format"):
        run(LookupNcmTool, {"query": "cafe"})


@responses.activate
def test_non_json_error_body(run):
    responses.get(f"{BASE_URL}/cep/v2/89010025", status=500, body=b"\xff\xfe<html>")
    with pytest.raises(BrasilApiError, match=r"HTTP 500\.$"):
        run(LookupCepTool, {"cep": "89010025"})


# --- 5b. Hostile / edge-case inputs (rejected before any request) ---------------------


@pytest.mark.parametrize(
    "tool, params, message",
    [
        (BusinessDaysTool, {"start_date": "2026-01-01", "add_days": "inf"}, "add_days must be an integer"),
        (BusinessDaysTool, {"start_date": "2026-01-01", "add_days": "nan"}, "add_days must be an integer"),
        (BusinessDaysTool, {"start_date": "9999-12-31", "add_days": 1}, "start_date must be between"),
        (BusinessDaysTool, {"start_date": "0001-01-01", "add_days": -1}, "start_date must be between"),
        (BusinessDaysTool, {"start_date": "2026-01-01", "end_date": "9999-12-31"}, "end_date must be between"),
        (ListHolidaysTool, {"year": "inf"}, "year must be an integer"),
        (ListHolidaysTool, {"year": None}, "year must be an integer"),
        (ListHolidaysTool, {"year": 2026, "month": "inf"}, "month must be an integer"),
        (ListHolidaysTool, {"year": 2026, "month": "abc"}, "month must be an integer"),
        (ListHolidaysTool, {"year": 2026, "month": 13}, "between 1 and 12"),
        (LookupCepTool, {"cep": "٨٩٠١٠٠٢٥"}, "8 digits"),  # Arabic-Indic digits
        (LookupNcmTool, {"code": "８５０４１０００"}, "Provide an NCM code"),  # full-width digits
        (LookupBankTool, {"code": "²"}, "numeric bank code"),
        (LookupBankTool, {"code": "٣٤١"}, "numeric bank code"),
        (LookupBankTool, {"code": "9" * 5000}, "numeric bank code"),
        (LookupBankTool, {"code": "1234"}, "numeric bank code"),
    ],
)
def test_bad_input_is_clean_value_error_without_request(run, tool, params, message):
    with responses.RequestsMock() as rsps:
        with pytest.raises(ValueError, match=message):
            run(tool, params)
        assert len(rsps.calls) == 0


@responses.activate
def test_bank_code_with_leading_zeros(run):
    responses.get(f"{BASE_URL}/banks/v1/1", json={"code": 1, "name": "BCO DO BRASIL S.A."})
    payload, _ = run(LookupBankTool, {"code": "001"})
    assert payload["found"] and payload["banks"][0]["code"] == 1
