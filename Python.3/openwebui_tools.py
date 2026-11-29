from fastapi import FastAPI
from pydantic import BaseModel, Field

from Orchestration import obter_clima as consultar_clima
from Orchestration import pesquisar_web as consultar_web


app = FastAPI(
    title="BALLIM Tools",
    description="Ferramentas de clima e pesquisa web para o modelo BALLIM.",
    version="1.0.0",
)


class ConsultaClima(BaseModel):
    cidade: str = Field(description="Cidade cujo clima atual será consultado.")


class ConsultaWeb(BaseModel):
    consulta: str = Field(description="Assunto ou pergunta a pesquisar na web.")


class ResultadoFerramenta(BaseModel):
    resultado: str


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/obter_clima",
    operation_id="obter_clima",
    summary="Consultar clima",
    description="Obtém temperatura, sensação térmica, umidade e condição do tempo de uma cidade.",
    response_model=ResultadoFerramenta,
)
def obter_clima_tool(request: ConsultaClima) -> ResultadoFerramenta:
    return ResultadoFerramenta(resultado=consultar_clima(request.cidade))


@app.post(
    "/pesquisar_web",
    operation_id="pesquisar_web",
    summary="Pesquisar na web",
    description="Pesquisa informações atuais e retorna títulos, resumos e fontes.",
    response_model=ResultadoFerramenta,
)
def pesquisar_web_tool(request: ConsultaWeb) -> ResultadoFerramenta:
    return ResultadoFerramenta(resultado=consultar_web(request.consulta))
