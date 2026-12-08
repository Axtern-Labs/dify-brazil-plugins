"""Smoke tests against the real BrasilAPI. Run with: pytest -m live"""

import pytest

from tools.business_days import BusinessDaysTool
from tools.lookup_bank import LookupBankTool
from tools.lookup_cep import LookupCepTool
from tools.lookup_cnpj import LookupCnpjTool
from tools.lookup_ncm import LookupNcmTool

pytestmark = pytest.mark.live


def test_live_cnpj_numeric(run):
    payload, _ = run(LookupCnpjTool, {"cnpj": "00.000.000/0001-91"})
    assert payload["found"] and "BANCO DO BRASIL" in payload["legal_name"]


def test_live_cnpj_alphanumeric(run):
    payload, _ = run(LookupCnpjTool, {"cnpj": "00.000.000/E08G-12"})
    assert payload["found"] and payload["cnpj"] == "00.000.000/E08G-12"


def test_live_cnpj_alphanumeric_lowercase(run):
    # BrasilAPI is case-sensitive (lowercase -> 404); the tool must upper-case before calling it.
    payload, _ = run(LookupCnpjTool, {"cnpj": "00.000.000/e08g-12"})
    assert payload["found"] and payload["cnpj"] == "00.000.000/E08G-12"


def test_live_cep(run):
    payload, _ = run(LookupCepTool, {"cep": "89010-025"})
    assert payload["city"] == "Blumenau" and payload["state"] == "SC"


def test_live_business_days_christmas(run):
    payload, _ = run(BusinessDaysTool, {"start_date": "2026-12-18", "add_days": 5})
    assert payload["result_date"] == "2026-12-28"


def test_live_bank(run):
    payload, _ = run(LookupBankTool, {"code": "341"})
    assert payload["found"]


def test_live_ncm_search(run):
    payload, _ = run(LookupNcmTool, {"query": "café"})
    assert payload["found"]


def test_live_bank_brand_alias(run):
    payload, _ = run(LookupBankTool, {"query": "Nubank"})
    assert payload["found"] and payload["banks"][0]["code"] == 260


def test_live_business_days_defaults_to_today(run):
    payload, _ = run(BusinessDaysTool, {"add_days": 10})
    assert payload["start_date"] and payload["result_date"] > payload["start_date"]
