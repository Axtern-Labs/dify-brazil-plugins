# Dados do Brasil

Dados públicos brasileiros para agentes e workflows do Dify: consulta de empresa por CNPJ, endereço por CEP, feriados nacionais e dias úteis, bancos, códigos NCM e validação offline de CPF/CNPJ. Não precisa de chave de API.

## Funcionalidades

| Ferramenta | O que faz |
|---|---|
| Consultar CNPJ | Dados cadastrais da Receita Federal: razão social, nome fantasia, situação, atividades (CNAE), endereço, porte, Simples/MEI. Aceita o CNPJ alfanumérico (em vigor desde julho de 2026). Sócios (QSA) só quando ativado explicitamente. |
| Consultar CEP | Logradouro, bairro, cidade, UF, código IBGE e coordenadas. |
| Listar feriados nacionais | Feriados nacionais de um ano ou mês. |
| Dias úteis | Conta dias úteis entre duas datas ou soma N dias úteis a uma data (exclui fins de semana e feriados nacionais). |
| Consultar banco | Banco por código COMPE, nome ou ISPB. |
| Consultar NCM | Descrição de um NCM ou busca de NCMs por descrição. |
| Validar CPF/CNPJ | Validação offline dos dígitos verificadores e formatação (CNPJ numérico e alfanumérico). |

## Configuração

1. Instale **Brazil Data** pelo Dify Marketplace (ou envie o arquivo `.difypkg`).
2. Nenhuma credencial é necessária — as ferramentas já ficam prontas para uso.

## Uso

- **Agente / Chatflow:** adicione as ferramentas a um nó de Agente. Exemplo: *"Verifique o CNPJ 00.000.000/0001-91 e diga se a empresa está ativa."*
- **Workflow:** use um nó de ferramenta e referencie as variáveis de saída nos próximos nós, ex.: `{{lookup_cep.city}}` ou `{{business_days.result_date}}`.

## Conexão

O plugin faz chamadas HTTPS para a [BrasilAPI](https://brasilapi.com.br) (`brasilapi.com.br`). `validate_document` funciona offline.

**Uso justo:** a BrasilAPI pede que o volume de consultas tenha a natureza de uma pessoa real buscando um dado específico e que seus dados não sejam coletados por "crawling" automatizado ([termos de uso da BrasilAPI](https://github.com/BrasilAPI/BrasilAPI#termos-de-uso)). Use estas ferramentas para consultas pontuais em agentes e workflows, não para processamento em massa, como percorrer milhares de CNPJs ou CEPs.

## Observações

- Feriados e dias úteis consideram apenas feriados **nacionais**.
- A precisão depende da BrasilAPI e das fontes oficiais que ela consulta.

## Privacidade

Os dados informados (CNPJ, CEP, termos de busca) são enviados à BrasilAPI para a consulta. O plugin não armazena nada. Veja o [PRIVACY.md](../PRIVACY.md).

## Código e suporte

- Repositório: https://github.com/Axtern-Labs/dify-brazil-plugins
- Suporte: plugins@axternlabs.com

## Licença

Licenciado sob a [Apache License 2.0](../LICENSE).
