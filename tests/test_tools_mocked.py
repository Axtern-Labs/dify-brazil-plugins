"""Tool tests with BrasilAPI mocked (responses library) — no network."""

import pytest
import responses

from brazil.client import BASE_URL, BrasilApiError
from tools.business_days import BusinessDaysTool
from tools.list_holidays import ListHolidaysTool
from tools.lookup_bank import LookupBankTool
from tools.lookup_cep import LookupCepTool
from tools.lookup_cnpj import LookupCnpjTool
from tools.lookup_ncm import LookupNcmTool

HOLIDAYS_2026 = [
    {"date": "2026-01-01", "name": "Confraternização mundial", "type": "national", "weekday": "quinta-feira"},
    {"date": "2026-12-25", "name": "Natal", "type": "national", "weekday": "sexta-feira"},
]
HOLIDAYS_2027 = [{"date": "2027-01-01", "name": "Confraternização mundial", "type": "national"}]

CNPJ_BODY = {
    "cnpj": "00000000000191",
    "razao_social": "BANCO DO BRASIL SA",
    "nome_fantasia": "DIRECAO GERAL",
    "descricao_identificador_matriz_filial": "MATRIZ",
    "descricao_situacao_cadastral": "ATIVA",
    "data_situacao_cadastral": "2005-11-03",
    "descricao_motivo_situacao_cadastral": "SEM MOTIVO",
    "data_inicio_atividade": "1966-08-01",
    "natureza_juridica": "Sociedade de Economia Mista",
    "porte": "DEMAIS",
    "capital_social": 120000000000,
    "cnae_fiscal": 6422100,
    "cnae_fiscal_descricao": "Bancos múltiplos, com carteira comercial",
    "cnaes_secundarios": [{"codigo": 6499999, "descricao": "Outras atividades"}, {"codigo": 0, "descricao": ""}],
    "descricao_tipo_de_logradouro": "QUADRA",
    "logradouro": "SAUN QUADRA 5 BLOCO B",
    "numero": "SN",
    "complemento": "",
    "bairro": "ASA NORTE",
    "municipio": "BRASILIA",
    "uf": "DF",
    "cep": "70040912",
    "codigo_municipio_ibge": 5300108,
    "ddd_telefone_1": "6134939002",
    "ddd_telefone_2": "",
    "email": None,
    "opcao_pelo_simples": False,
    "opcao_pelo_mei": False,
    "qsa": [{"nome_socio": "FULANO DE TAL", "qualificacao_socio": "Diretor", "data_entrada_sociedade": "2023-05-17", "faixa_etaria": "Entre 41 a 50 anos", "cnpj_cpf_do_socio": "***550179**"}],
}


@responses.activate
def test_lookup_cnpj_maps_fields_and_hides_partners(run):
    responses.get(f"{BASE_URL}/cnpj/v1/00000000000191", json=CNPJ_BODY)
    payload, variables = run(LookupCnpjTool, {"cnpj": "00.000.000/0001-91"})
    assert payload["found"] is True
    assert payload["legal_name"] == "BANCO DO BRASIL SA"
    assert payload["status"] == "ATIVA"
    assert payload["main_activity"] == {"code": "6422100", "description": "Bancos múltiplos, com carteira comercial"}
    assert payload["secondary_activities"] == [{"code": "6499999", "description": "Outras atividades"}]
    assert payload["address"]["street"] == "QUADRA SAUN QUADRA 5 BLOCO B"
    assert payload["phones"] == ["6134939002"]
    assert "partners" not in payload
    assert variables["cnpj"] == "00.000.000/0001-91"


@responses.activate
def test_lookup_cnpj_partners_only_when_enabled(run):
    responses.get(f"{BASE_URL}/cnpj/v1/00000000000191", json=CNPJ_BODY)
    payload, _ = run(LookupCnpjTool, {"cnpj": "00000000000191", "include_partners": True})
    assert payload["partners"] == [{"name": "FULANO DE TAL", "role": "Diretor", "entry_date": "2023-05-17", "age_range": "Entre 41 a 50 anos"}]
    assert "cnpj_cpf_do_socio" not in str(payload)


@responses.activate
def test_lookup_cnpj_alphanumeric_uppercases_before_calling_api(run):
    # Only the upper-case URL is mocked: a lower-case request would raise ConnectionError.
    body = {**CNPJ_BODY, "cnpj": "00000000E08G12", "descricao_identificador_matriz_filial": "FILIAL"}
    responses.get(f"{BASE_URL}/cnpj/v1/00000000E08G12", json=body)
    payload, variables = run(LookupCnpjTool, {"cnpj": "00.000.000/e08g-12"})
    assert payload["found"] is True
    assert payload["cnpj"] == "00.000.000/E08G-12"
    assert payload["branch_type"] == "FILIAL"
    assert variables["cnpj"] == "00.000.000/E08G-12"
    assert len(responses.calls) == 1


def test_lookup_cnpj_rejects_invalid_before_calling_api(run):
    # no responses mock registered: any HTTP call would raise ConnectionError
    with pytest.raises(ValueError, match="Invalid CNPJ"):
        run(LookupCnpjTool, {"cnpj": "11.222.333/0001-80"})


@responses.activate
def test_lookup_cnpj_not_found(run):
    responses.get(f"{BASE_URL}/cnpj/v1/11222333000181", status=404, json={"message": "not found"})
    payload, _ = run(LookupCnpjTool, {"cnpj": "11222333000181"})
    assert payload == {"found": False, "cnpj": "11.222.333/0001-81"}


@responses.activate
def test_lookup_cep_ok(run):
    responses.get(
        f"{BASE_URL}/cep/v2/89010025",
        json={"cep": "89010025", "state": "SC", "city": "Blumenau", "neighborhood": "Centro",
              "street": "Rua Doutor Luiz de Freitas Melro", "ibge": {"city": "4202404"},
              "location": {"type": "Point", "coordinates": {"longitude": "-49.06611", "latitude": "-26.91944"}}},
    )
    payload, variables = run(LookupCepTool, {"cep": "89010-025"})
    assert payload["city"] == "Blumenau" and payload["latitude"] == -26.91944
    assert variables["ibge_city_code"] == "4202404"


@responses.activate
def test_lookup_cep_not_found(run):
    responses.get(f"{BASE_URL}/cep/v2/99999999", status=404, json={"message": "x"})
    payload, _ = run(LookupCepTool, {"cep": "99999-999"})
    assert payload["found"] is False


def test_lookup_cep_bad_input(run):
    with pytest.raises(ValueError, match="8 digits"):
        run(LookupCepTool, {"cep": "123"})


@responses.activate
def test_upstream_error_is_clean(run):
    responses.get(f"{BASE_URL}/cep/v2/89010025", status=503, json={"message": "down"})
    with pytest.raises(BrasilApiError, match="HTTP 503: down"):
        run(LookupCepTool, {"cep": "89010025"})


@responses.activate
def test_list_holidays_month_filter(run):
    responses.get(f"{BASE_URL}/feriados/v1/2026", json=HOLIDAYS_2026)
    payload, _ = run(ListHolidaysTool, {"year": 2026, "month": 12})
    assert payload["count"] == 1 and payload["holidays"][0]["name"] == "Natal"


@responses.activate
def test_business_days_add_skips_christmas_and_weekend(run):
    responses.get(f"{BASE_URL}/feriados/v1/2026", json=HOLIDAYS_2026)
    payload, _ = run(BusinessDaysTool, {"start_date": "2026-12-18", "add_days": 5})
    assert payload["result_date"] == "2026-12-28"
    assert payload["holidays_in_range"] == [{"date": "2026-12-25", "name": "Natal"}]


@responses.activate
def test_business_days_count_across_years(run):
    responses.get(f"{BASE_URL}/feriados/v1/2026", json=HOLIDAYS_2026)
    responses.get(f"{BASE_URL}/feriados/v1/2027", json=HOLIDAYS_2027)
    # (2026-12-24, 2027-01-04]: 28,29,30,31 Dec + 4 Jan = 5 (25 Dec and 1 Jan are holidays)
    payload, _ = run(BusinessDaysTool, {"start_date": "2026-12-24", "end_date": "2027-01-04"})
    assert payload["business_days"] == 5


@responses.activate
def test_business_days_negative(run):
    responses.get(f"{BASE_URL}/feriados/v1/2026", json=HOLIDAYS_2026)
    payload, _ = run(BusinessDaysTool, {"start_date": "2026-12-28", "add_days": -1})
    assert payload["result_date"] == "2026-12-24"


def test_business_days_requires_exactly_one_mode(run):
    with pytest.raises(ValueError, match="either end_date"):
        run(BusinessDaysTool, {"start_date": "2026-12-18"})
    with pytest.raises(ValueError, match="either end_date"):
        run(BusinessDaysTool, {"start_date": "2026-12-18", "end_date": "2026-12-30", "add_days": 2})


@responses.activate
def test_lookup_bank_by_name_accent_insensitive(run):
    responses.get(
        f"{BASE_URL}/banks/v1",
        json=[{"ispb": "60701190", "name": "ITAÚ UNIBANCO S.A.", "code": 341, "fullName": "Itaú Unibanco S.A."},
              {"ispb": "00000000", "name": "BCO DO BRASIL S.A.", "code": 1, "fullName": "Banco do Brasil S.A."}],
    )
    payload, _ = run(LookupBankTool, {"query": "itau"})
    assert payload["count"] == 1 and payload["banks"][0]["code"] == 341


@responses.activate
def test_lookup_ncm_by_code_and_search(run):
    item = {"codigo": "8504.10.00", "descricao": "- Reatores", "data_inicio": "2022-04-01", "data_fim": "9999-12-31",
            "tipo_ato": "Res Camex", "numero_ato": "000272", "ano_ato": "2021"}
    responses.get(f"{BASE_URL}/ncm/v1/85041000", json=item)
    responses.get(f"{BASE_URL}/ncm/v1", json=[item])
    payload, _ = run(LookupNcmTool, {"code": "8504.10.00"})
    assert payload["items"][0] == {"code": "8504.10.00", "description": "- Reatores", "start_date": "2022-04-01",
                                   "end_date": None, "legal_act": "Res Camex 000272 2021"}
    payload, _ = run(LookupNcmTool, {"query": "reatores"})
    assert payload["count"] == 1
    assert responses.calls[-1].request.url.endswith("search=reatores")


@responses.activate
def test_business_days_without_start_date_uses_today_in_brazil(run, monkeypatch):
    import tools.business_days as bd
    from datetime import date

    monkeypatch.setattr(bd, "today_in_brazil", lambda: date(2026, 12, 18))
    responses.get(f"{BASE_URL}/feriados/v1/2026", json=HOLIDAYS_2026)
    payload, _ = run(BusinessDaysTool, {"add_days": 5})
    assert payload["start_date"] == "2026-12-18" and payload["result_date"] == "2026-12-28"
    assert "today's date in Brasília time was used" in payload["note"]


def test_today_in_brazil_is_utc_minus_3():
    from datetime import datetime, timezone

    from brazil.holidays import today_in_brazil

    # 02:00 UTC on 9 Dec is still 23:00 on 8 Dec in Brasília
    assert str(today_in_brazil(datetime(2026, 12, 9, 2, 0, tzinfo=timezone.utc))) == "2026-12-08"
    assert str(today_in_brazil(datetime(2026, 12, 9, 3, 0, tzinfo=timezone.utc))) == "2026-12-09"


BANKS = [
    {"ispb": "36113876", "name": "TRINUS CAPITAL DTVM", "code": 360, "fullName": "TRINUS CAPITAL DTVM"},
    {"ispb": "18236120", "name": "NU PAGAMENTOS - IP", "code": 260, "fullName": "NU PAGAMENTOS S.A. - INSTITUIÇÃO DE PAGAMENTO"},
    {"ispb": "60746948", "name": "BCO BRADESCO S.A.", "code": 237, "fullName": "Banco Bradesco S.A."},
    {"ispb": "07207996", "name": "BCO BRADESCO FINANC. S.A.", "code": 394, "fullName": "Banco Bradesco Financiamentos S.A."},
]


@responses.activate
@pytest.mark.parametrize("query, codes", [("Nubank", [260]), ("  NU BANK ", [260]), ("next", [237]), ("bradesco", [237, 394])])
def test_lookup_bank_brand_aliases(run, query, codes):
    responses.get(f"{BASE_URL}/banks/v1", json=BANKS)
    payload, _ = run(LookupBankTool, {"query": query})
    assert [b["code"] for b in payload["banks"]] == codes
