from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from brazil.client import dicts, get_json
from brazil.documents import check_document
from brazil.emit import emit


def _phone(raw: Any) -> str | None:
    raw = str(raw or "").strip()
    return raw or None


class LookupCnpjTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        doc = check_document(tool_parameters.get("cnpj", ""))
        if doc.type != "cnpj" or not doc.valid:
            raise ValueError(f"Invalid CNPJ: {doc.reason}")
        include_partners = bool(tool_parameters.get("include_partners", False))

        data = get_json(f"cnpj/v1/{doc.normalized}", expect=dict)
        if data is None:
            yield from emit(self, {"found": False, "cnpj": doc.formatted})
            return

        result: dict[str, Any] = {
            "found": True,
            "cnpj": doc.formatted,
            "legal_name": data.get("razao_social"),
            "trade_name": data.get("nome_fantasia") or None,
            "branch_type": data.get("descricao_identificador_matriz_filial"),
            "status": data.get("descricao_situacao_cadastral"),
            "status_date": data.get("data_situacao_cadastral"),
            "status_reason": data.get("descricao_motivo_situacao_cadastral"),
            "opening_date": data.get("data_inicio_atividade"),
            "legal_nature": data.get("natureza_juridica"),
            "company_size": data.get("porte"),
            "share_capital": data.get("capital_social"),
            "main_activity": {
                "code": str(data.get("cnae_fiscal") or ""),
                "description": data.get("cnae_fiscal_descricao"),
            },
            "secondary_activities": [
                {"code": str(a.get("codigo") or ""), "description": a.get("descricao")}
                for a in dicts(data.get("cnaes_secundarios"))
                if a.get("codigo")
            ],
            "address": {
                "street": " ".join(
                    p for p in [data.get("descricao_tipo_de_logradouro"), data.get("logradouro")] if p
                ) or None,
                "number": data.get("numero"),
                "complement": data.get("complemento") or None,
                "neighborhood": data.get("bairro"),
                "city": data.get("municipio"),
                "state": data.get("uf"),
                "cep": data.get("cep"),
                "ibge_city_code": data.get("codigo_municipio_ibge"),
            },
            "phones": [p for p in [_phone(data.get("ddd_telefone_1")), _phone(data.get("ddd_telefone_2"))] if p],
            "email": data.get("email"),
            "simples_nacional": data.get("opcao_pelo_simples"),
            "mei": data.get("opcao_pelo_mei"),
        }
        if include_partners:
            result["partners"] = [
                {
                    "name": p.get("nome_socio"),
                    "role": p.get("qualificacao_socio"),
                    "entry_date": p.get("data_entrada_sociedade"),
                    "age_range": p.get("faixa_etaria"),
                }
                for p in dicts(data.get("qsa"))
            ]
        yield from emit(self, result)
