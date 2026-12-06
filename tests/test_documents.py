import pytest

from brazil.documents import check_document, is_valid_cnpj, is_valid_cpf
from tools.validate_document import ValidateDocumentTool


@pytest.mark.parametrize(
    "cnpj",
    [
        "00.000.000/0001-91",  # Banco do Brasil (numeric)
        "00000000000191",
        "11.222.333/0001-81",
        "00.000.000/E08G-12",  # first alphanumeric CNPJ issued (Banco do Brasil branch, 31/07/2026)
        "00000000e08g12",  # lower case is normalized
        "12.ABC.345/01DE-35",  # Receita's worked example of the alphanumeric DV
    ],
)
def test_valid_cnpj(cnpj):
    assert is_valid_cnpj(cnpj)


@pytest.mark.parametrize(
    "cnpj",
    ["00.000.000/0001-92", "11222333000180", "00000000000000", "11111111111111", "00000000E08G13", "0000000000019A", "123"],
)
def test_invalid_cnpj(cnpj):
    assert not is_valid_cnpj(cnpj)


@pytest.mark.parametrize("cpf", ["529.982.247-25", "52998224725", "111.444.777-35"])
def test_valid_cpf(cpf):
    assert is_valid_cpf(cpf)


@pytest.mark.parametrize("cpf", ["529.982.247-26", "111.111.111-11", "123"])
def test_invalid_cpf(cpf):
    assert not is_valid_cpf(cpf)


def test_check_document_types():
    assert check_document("529.982.247-25").type == "cpf"
    assert check_document("00000000000191").formatted == "00.000.000/0001-91"
    bad = check_document("12345")
    assert not bad.valid and bad.type == "unknown"
    letters_in_dv = check_document("00000000E08GAB")
    assert not letters_in_dv.valid and "format" in letters_in_dv.reason


def test_validate_document_tool_emits_variables(run):
    payload, variables = run(ValidateDocumentTool, {"document": "00.000.000/E08G-12"})
    assert payload["valid"] is True
    assert variables == payload
