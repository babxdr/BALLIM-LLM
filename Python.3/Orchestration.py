import os
import sys
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

import httpx
import ollama
import requests
from requests.exceptions import RequestException


MODEL_NAME = "BALLIM:orquestrado"
GOOGLE_SEARCH_URL = "https://www.googleapis.com/customsearch/v1"


def obter_clima(cidade: str) -> str:
    """Obtém as condições atuais do tempo para uma cidade."""
    if not cidade.strip():
        return "Informe uma cidade para consultar o clima."

    url = f"https://wttr.in/{quote(cidade, safe='')}"

    try:
        response = requests.get(url, params={"format": "j1"}, timeout=8)
        response.raise_for_status()
        atual = response.json()["current_condition"][0]
        descricao = atual["weatherDesc"][0]["value"]
        return (
            f"Clima em {cidade}: {atual['temp_C']}°C "
            f"(sensação de {atual['FeelsLikeC']}°C), "
            f"umidade: {atual['humidity']}%, "
            f"condição: {descricao}"
        )
    except (RequestException, ValueError, KeyError, IndexError, TypeError) as error:
        return f"Não foi possível obter o clima para {cidade}: {error}"


def pesquisar_web(consulta: str) -> str:
    """Pesquisa informações atuais na web e retorna títulos, resumos e fontes."""
    if not consulta.strip():
        return "Informe o que deve ser pesquisado na web."

    api_key = os.getenv("GOOGLE_API_KEY")
    search_engine_id = os.getenv("GOOGLE_CSE_ID")
    if not api_key or not search_engine_id:
        return (
            "A pesquisa Google não está configurada. Defina GOOGLE_API_KEY e "
            "GOOGLE_CSE_ID no PowerShell antes de iniciar o BALLIM."
        )

    try:
        response = requests.get(
            GOOGLE_SEARCH_URL,
            params={
                "key": api_key,
                "cx": search_engine_id,
                "q": consulta,
                "num": 5,
            },
            timeout=10,
        )
        response.raise_for_status()
        resultados = response.json().get("items", [])
    except RequestException as error:
        status = error.response.status_code if error.response is not None else "indisponível"
        return f"A pesquisa na API do Google falhou (HTTP {status})."
    except (ValueError, TypeError) as error:
        return f"A API do Google retornou uma resposta inválida: {error}"

    if not resultados:
        return "Nenhum resultado encontrado na web."

    return "\n\n---\n\n".join(
        f"Título: {resultado.get('title', 'Sem título')}\n"
        f"Resumo: {resultado.get('snippet', 'Sem resumo')}\n"
        f"Fonte: {resultado.get('link', 'Fonte não informada')}"
        for resultado in resultados
    )


FERRAMENTAS_DISPONIVEIS: dict[str, Callable[..., str]] = {
    "obter_clima": obter_clima,
    "pesquisar_web": pesquisar_web,
}


def conversar(
    pergunta: str,
    historico: list[ollama.Message | dict[str, Any]],
) -> str:
    historico.append({"role": "user", "content": pergunta})
    resposta = ollama.chat(
        model=MODEL_NAME,
        messages=historico,
        tools=[obter_clima, pesquisar_web],
    )

    while resposta.message.tool_calls:
        historico.append(resposta.message)

        for chamada in resposta.message.tool_calls:
            nome_funcao = chamada.function.name
            argumentos = chamada.function.arguments
            print(f"  [Executando ferramenta: {nome_funcao} com {argumentos}...]")

            funcao = FERRAMENTAS_DISPONIVEIS.get(nome_funcao)
            if funcao is None:
                resultado = f"Erro: ferramenta '{nome_funcao}' não está disponível."
            else:
                resultado = funcao(**argumentos)

            historico.append(
                {
                    "role": "tool",
                    "content": str(resultado),
                    "tool_name": nome_funcao,
                }
            )

        resposta = ollama.chat(
            model=MODEL_NAME,
            messages=historico,
            tools=[obter_clima, pesquisar_web],
        )

    texto = resposta.message.content or ""
    historico.append({"role": "assistant", "content": texto})
    return texto


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    historico: list[ollama.Message | dict[str, Any]] = []
    print(f"Assistente {MODEL_NAME} iniciado! Digite 'sair' para encerrar.\n")

    while True:
        try:
            pergunta = input("Você: ")
        except EOFError:
            print()
            break

        if pergunta.strip().casefold() in {"sair", "exit"}:
            break
        if not pergunta.strip():
            continue

        try:
            resposta = conversar(pergunta, historico)
        except (ollama.ResponseError, httpx.HTTPError) as error:
            historico.clear()
            print(f"\nErro ao comunicar com o Ollama: {error}\n")
            continue

        print(f"\nAssistente: {resposta}\n")


if __name__ == "__main__":
    main()
