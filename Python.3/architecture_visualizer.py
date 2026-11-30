import os
from pathlib import Path
from typing import Any

import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from requests.exceptions import RequestException


MODEL_NAME = os.getenv("BALLIM_MODEL_NAME", "BALLIM:orquestrado")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
PAGE_PATH = Path(__file__).parent / "static" / "architecture.html"

app = FastAPI(title="BALLIM Model Architecture")


def extract_architecture(payload: dict[str, Any]) -> dict[str, Any]:
    model_info = payload.get("model_info")
    details = payload.get("details")
    if not isinstance(model_info, dict) or not isinstance(details, dict):
        raise HTTPException(
            status_code=502,
            detail="Ollama não retornou metadados completos para o modelo.",
        )

    architecture = model_info.get("general.architecture") or details.get("family")
    if not isinstance(architecture, str) or not architecture:
        raise HTTPException(
            status_code=502,
            detail="Os metadados do Ollama não identificam a arquitetura do modelo.",
        )

    prefix = f"{architecture}."
    fields = {
        "layers": "block_count",
        "embedding_length": "embedding_length",
        "attention_heads": "attention.head_count",
        "kv_heads": "attention.head_count_kv",
        "feed_forward_length": "feed_forward_length",
        "context_length": "context_length",
    }
    extracted: dict[str, int] = {}
    for output_name, metadata_name in fields.items():
        value = model_info.get(prefix + metadata_name)
        if not isinstance(value, int) or value <= 0:
            raise HTTPException(
                status_code=502,
                detail=f"Metadado ausente ou inválido: {prefix + metadata_name}.",
            )
        extracted[output_name] = value

    return {
        "model": MODEL_NAME,
        "architecture": architecture,
        "parameter_size": details.get("parameter_size", "desconhecido"),
        "quantization": details.get("quantization_level", "desconhecida"),
        **extracted,
    }


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(PAGE_PATH)


@app.get("/api/architecture")
def get_architecture() -> dict[str, Any]:
    try:
        response = requests.post(
            f"{OLLAMA_HOST}/api/show",
            json={"model": MODEL_NAME, "verbose": True},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
    except RequestException as error:
        raise HTTPException(
            status_code=503,
            detail=(
                f"Não foi possível consultar o Ollama em {OLLAMA_HOST}. "
                f"Confirme se o serviço está ativo e se {MODEL_NAME} existe."
            ),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=502,
            detail="O Ollama retornou uma resposta JSON inválida.",
        ) from error

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=502,
            detail="O Ollama retornou metadados em formato inesperado.",
        )
    return extract_architecture(payload)
