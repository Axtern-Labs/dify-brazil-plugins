# Brazil Data

Brazilian public data for Dify agents and workflows: company lookup by CNPJ, address by CEP, national holidays and business days, banks, NCM product codes, and offline CPF/CNPJ validation. No API key is required.

## Features

| Tool | What it does |
|---|---|
| Look up CNPJ | Company registration data from Receita Federal: legal/trade name, status, activities (CNAE), address, size, Simples/MEI. Supports the alphanumeric CNPJ format (in force since July 2026). Partners (QSA) only when explicitly enabled. |
| Look up CEP | Street, neighborhood, city, state, IBGE code and coordinates for a postal code. |
| List national holidays | National holidays for a year or month. |
| Business days | Count business days between two dates, or add N business days to a date (weekends and national holidays excluded). |
| Look up bank | Bank by COMPE code, name or ISPB. |
| Look up NCM | NCM description by code, or search NCM codes by description. |
| Validate CPF/CNPJ | Offline check-digit validation and formatting (numeric and alphanumeric CNPJ). |

## Setup

1. Install **Brazil Data** from the Dify Marketplace (or upload the `.difypkg` file).
2. No configuration, credential, API key or token is needed — the tools are ready to use.

## Usage

- **Agent / Chatflow:** add the tools you need to an Agent node. Example prompt: *"Check CNPJ 00.000.000/0001-91 and tell me whether the company is active."*
- **Workflow:** add a tool node and reference its output variables in later nodes, e.g. `{{lookup_cep.city}}` or `{{business_days.result_date}}`.

Example — `business_days` with `start_date=2026-12-18` and `add_days=5` returns `result_date=2026-12-28` (Christmas is skipped).

## Connection requirements

The plugin makes outbound HTTPS requests to the public [BrasilAPI](https://brasilapi.com.br) endpoint (`brasilapi.com.br`). Your Dify instance needs network access to that host. `validate_document` works fully offline. BrasilAPI is a free community service; heavy use may be rate limited.

**Fair use:** BrasilAPI asks that request volume look like a real person looking up specific data, and that its data not be crawled with automated tools ([BrasilAPI terms of use](https://github.com/BrasilAPI/BrasilAPI#termos-de-uso)). Use these tools for individual lookups in agents and workflows, not for bulk jobs such as iterating over thousands of CNPJs or CEPs.

## Notes

- Holidays and business days cover **national** holidays only (state and municipal holidays are not included).
- Data accuracy depends on BrasilAPI and its upstream sources (Receita Federal, Correios, Banco Central and others).

## Privacy

Inputs (CNPJ, CEP, search terms) are sent to BrasilAPI to perform lookups. Nothing is stored by the plugin. See [PRIVACY.md](PRIVACY.md).

## Source and support

- Source repository: https://github.com/Axtern-Labs/dify-brazil-plugins
- Support: plugins@axternlabs.com
- Maintained by [Axtern Labs](https://axternlabs.com)

## License

Licensed under the [Apache License 2.0](LICENSE).
