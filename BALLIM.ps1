$ErrorActionPreference = "Stop"

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Error "Ambiente Python não encontrado. Na raiz do projeto, execute: python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
    exit 1
}

$ollamaCommand = Get-Command "ollama.exe" -ErrorAction SilentlyContinue
$ollamaPath = if ($ollamaCommand) {
    $ollamaCommand.Source
} else {
    Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
}

if (-not (Test-Path $ollamaPath)) {
    Write-Error "O executável do Ollama não foi encontrado. Instale o Ollama ou adicione ollama.exe ao PATH."
    exit 1
}

& $ollamaPath show "BALLIM:orquestrado" *> $null
if ($LASTEXITCODE -ne 0) {
    & $ollamaPath create "BALLIM:orquestrado" -f (Join-Path $PSScriptRoot "Modelfile.orquestrado")
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

& $python (Join-Path $PSScriptRoot "Python.3\Orchestration.py")
exit $LASTEXITCODE
