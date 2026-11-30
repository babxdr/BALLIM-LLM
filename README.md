# BALLIM — Assistente Local com Function Calling

Assistente executado pelo Ollama. O modelo `BALLIM:orquestrado` é usado pelo orquestrador Python, que executa as ferramentas de clima e pesquisa Google. O Open WebUI pode usar o perfil `BALLIM Orquestrado` para executar as mesmas ferramentas.

## Requisitos

- Ollama instalado e em execução, com `qwen3:8b` disponível para criar os modelos BALLIM.
- Python 3.10 ou superior.
- Acesso à internet para as ferramentas de clima e pesquisa.
- Uma chave da Google Custom Search API e um ID de mecanismo de pesquisa (CSE).
- Docker Desktop com WSL 2 para executar Open WebUI em contêiner no Windows.

## Ambiente Python

Na raiz do repositório, instale as dependências no ambiente virtual:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Configure as credenciais da Google Custom Search API no PowerShell em que vai iniciar o assistente:

```powershell
$env:GOOGLE_API_KEY = "sua-chave-da-api"
$env:GOOGLE_CSE_ID = "seu-id-do-mecanismo-de-pesquisa"
$env:BALLIM_TOOLS_API_KEY = "seu-token-bearer-aleatorio"
```

Configure no Open WebUI a autenticação da conexão OpenAPI como **Bearer**, usando o mesmo token. Não coloque esse token no código, no README nem no GitHub.

Crie o modelo com ferramentas uma vez e inicie o orquestrador:

```powershell
ollama create BALLIM:orquestrado -f .\Modelfile.orquestrado
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\BALLIM.ps1
```

O `ExecutionPolicy Bypass` acima vale somente para esse processo do PowerShell; não altera a política permanente do Windows. `ollama run BALLIM` inicia somente o modelo de texto: o comando Ollama não fornece as funções Python nem executa as chamadas de ferramentas. Para clima e pesquisa no terminal, use o comando do lançador; ele conversa com `BALLIM:orquestrado` e executa as ferramentas.

## Open WebUI com Docker Desktop

Se o WSL 2 ainda não estiver instalado, abra o PowerShell como administrador e execute:

```powershell
winget install --id Microsoft.WSL --exact --accept-package-agreements --accept-source-agreements
wsl --install --no-distribution
```

Reinicie o Windows se solicitado e inicie o Docker Desktop. Antes de iniciar o servidor de ferramentas, configure `GOOGLE_API_KEY`, `GOOGLE_CSE_ID` e `BALLIM_TOOLS_API_KEY` nesse PowerShell; o token Bearer deve ser o mesmo configurado na conexão OpenAPI. Na raiz do repositório, inicie o servidor:

```powershell
.\.venv\Scripts\python.exe -m uvicorn openwebui_tools:app --app-dir .\Python.3 --host 0.0.0.0 --port 8001
```

Em outro PowerShell, inicie o Open WebUI:

```powershell
docker run -d -p 3000:8080 `
  --add-host=host.docker.internal:host-gateway `
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 `
  -v open-webui:/app/backend/data `
  --name open-webui --restart always `
  ghcr.io/open-webui/open-webui:main
```

Abra `http://localhost:3000`, crie a conta de administrador e, em **Admin Settings → Integrations → Tools**, adicione uma conexão **OpenAPI** com:

```text
http://host.docker.internal:8001
```

Use autenticação **Bearer** com o valor de `BALLIM_TOOLS_API_KEY`, verifique a conexão e salve. Em seguida, acesse **Workspace → Models → Create** e crie o perfil `BALLIM Orquestrado` com `BALLIM:orquestrado` como modelo base e `BALLIM Python Tools` selecionado em **Tools**. Salve e defina esse perfil como modelo padrão no seletor de modelos. Servidores globais ficam desativados por padrão em chats que usam o modelo bruto; o perfil os ativa automaticamente.

O servidor Python expõe `obter_clima` e `pesquisar_web` via OpenAPI; o Open WebUI executa as chamadas de ferramenta.

## Ferramentas

- **Clima:** consulta as condições atuais em `wttr.in`.
- **Pesquisa web:** usa a Google Custom Search JSON API e retorna títulos, resumos e fontes. Configure `GOOGLE_API_KEY` e `GOOGLE_CSE_ID`; sem essas variáveis, a ferramenta informa explicitamente que não está configurada.

As dependências Python estão em [requirements.txt](requirements.txt).

## Visualizador 3D da arquitetura

O Ollama deste ambiente não disponibiliza o endpoint de embeddings para o modelo. O visualizador usa, portanto, os metadados reais de arquitetura do `BALLIM:orquestrado` (Qwen3) e desenha uma malha esférica interativa. Os nós representam cabeças de atenção/KV e blocos MLP; as conexões são ilustrativas, não pesos ou ativações reais.

Com o Ollama em execução e o modelo criado, inicie o visualizador em outro PowerShell:

```powershell
.\.venv\Scripts\python.exe -m uvicorn architecture_visualizer:app --app-dir .\Python.3 --host 127.0.0.1 --port 8002
```

Abra `http://127.0.0.1:8002`. O navegador carrega Three.js de um CDN; os metadados do modelo são consultados somente no Ollama local.
