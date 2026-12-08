# Testando o spike `brazil_data` localmente

Tudo aqui roda na sua máquina. Nada é publicado: sem push, sem PR, sem Marketplace.

## 0. Pré-requisitos
- Docker Desktop rodando
- Python 3.12 (é o runtime dos plugins Dify; 3.13 também roda os testes)
- ~4 GB de RAM livres para o Dify

## 1. Testes automatizados (sem Dify)
```bash
cd brazil_data
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest "responses>=0.25,<1"
pytest            # 74 testes com a BrasilAPI mockada
pytest -m live    # 7 smoke tests contra a BrasilAPI real
```

## 2. Subir o Dify local (Community Edition via Docker)
```bash
git clone --depth 1 https://github.com/langgenius/dify.git ~/dify-local
cd ~/dify-local/docker
cp .env.example .env
docker compose up -d
```
Abra http://localhost/install, crie o usuário admin e configure pelo menos um provedor de modelo (Settings → Model Provider), porque o Agent precisa de um LLM.

A porta de debug remoto de plugins (5003) já é exposta por padrão no compose (`EXPOSE_PLUGIN_DEBUGGING_PORT` no `.env`).

## 3. Conectar o plugin por debug remoto (sem empacotar)
1. No Dify: **Plugins** → ícone de **Debugging** (canto superior direito) → copie o endereço e a **Debug Key**.
2. No spike:
   ```bash
   cp .env.example .env
   # edite .env:
   # INSTALL_METHOD=remote
   # REMOTE_INSTALL_URL=localhost:5003
   # REMOTE_INSTALL_KEY=<debug key copiada>
   python -m main
   ```
3. Volte em Plugins: o **Brazil Data** aparece com a etiqueta "debugging". Não há hot reload: depois de editar o código, `Ctrl+C` e `python -m main` de novo.

## 4. Roteiro de teste no Dify
**Agent (Chatflow ou Agent app)** → adicione as 7 tools do Brazil Data e pergunte:
- "Verifique o CNPJ 00.000.000/0001-91 e diga se a empresa está ativa e qual a atividade principal."
- "Esse CNPJ é válido: 00.000.000/E08G-12? E de quem é?" (CNPJ alfanumérico real)
- "Qual o endereço do CEP 89010-025?"
- "Se eu emitir um boleto hoje com vencimento em 10 dias úteis, qual a data?"
- "Quais são os feriados nacionais de abril de 2027?"
- "Qual o código do Nubank?" / "Qual o NCM de café torrado?"
- "O CPF 529.982.247-25 é válido?"

**Workflow** → Start (`cep`) → nó de ferramenta **Look up CEP** → nó End usando `{{lookup_cep.city}}` e `{{lookup_cep.state}}`. Confira se as variáveis de saída aparecem no seletor (é o `output_schema` funcionando).

Checklist:
- [ ] As 7 tools aparecem com labels em pt-BR quando a UI está em português
- [ ] O agente escolhe a tool certa só pela descrição
- [ ] `include_partners` aparece como opção no nó (form) e não é preenchido pelo LLM
- [ ] CNPJ inválido gera erro claro; CEP inexistente devolve `found=false` sem erro
- [ ] Variáveis de saída referenciáveis no Workflow

## 5. (Opcional) Instalar como pacote, como faria um usuário
```bash
brew tap langgenius/dify && brew install dify   # CLI de plugins
cd ..   # diretório pai de brazil_data
dify plugin package ./brazil_data                # gera brazil_data.difypkg
```
Em Plugins → Install plugin → Local Package File. O Dify self-hosted exige assinatura em pacotes que não vêm do Marketplace. Para teste local, defina `FORCE_VERIFYING_SIGNATURE=false` no `~/dify-local/docker/.env` e rode `docker compose up -d` de novo. Desfaça depois.

## 6. Validar como o CI do Marketplace (antes de um futuro PR)
```bash
git clone --depth 1 https://github.com/langgenius/dify-marketplace-toolkit ~/dify-marketplace-toolkit
brew install yq
python3 ~/dify-marketplace-toolkit/validator/validate-difypkg.py ./brazil_data.difypkg --output-dir ./validation
```
Espere 1 aviso informativo de domínio detectado (`brasilapi.com.br`, que está declarado) e nenhum erro.

## Placeholders a trocar antes de publicar
- `repo` e `contact` no `manifest.yaml`, README e PRIVACY (`Axtern-Labs/dify-brazil-plugins`, `plugins@axternlabs.com`)
- Ícone (`_assets/icon.svg` é provisório)
