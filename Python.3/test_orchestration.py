import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import requests
import Orchestration
import openwebui_tools


class OrchestrationTests(unittest.TestCase):
    def test_tool_call_result_is_returned_to_ballim(self) -> None:
        tool_call = SimpleNamespace(
            function=SimpleNamespace(
                name="obter_clima",
                arguments={"cidade": "Curitiba"},
            )
        )
        tool_response = SimpleNamespace(
            message=SimpleNamespace(tool_calls=[tool_call], content=None)
        )
        final_response = SimpleNamespace(
            message=SimpleNamespace(tool_calls=None, content="Está ensolarado.")
        )

        with (
            patch.object(
                Orchestration.ollama,
                "chat",
                side_effect=[tool_response, final_response],
            ) as chat,
            patch.dict(
                Orchestration.FERRAMENTAS_DISPONIVEIS,
                {"obter_clima": lambda cidade: f"Clima de {cidade}: sol"},
            ),
        ):
            historico: list[dict[str, str]] = []
            resposta = Orchestration.conversar("Como está o clima?", historico)

        self.assertEqual(resposta, "Está ensolarado.")
        self.assertEqual(chat.call_count, 2)
        self.assertEqual(
            chat.call_args_list[0].kwargs["model"],
            "BALLIM:orquestrado",
        )
        self.assertEqual(
            historico[2],
            {
                "role": "tool",
                "content": "Clima de Curitiba: sol",
                "tool_name": "obter_clima",
            },
        )

    def test_weather_request_failure_is_reported(self) -> None:
        with patch.object(
            Orchestration.requests,
            "get",
            side_effect=requests.Timeout("tempo esgotado"),
        ):
            resultado = Orchestration.obter_clima("Curitiba")

        self.assertIn("Não foi possível obter o clima para Curitiba", resultado)
        self.assertIn("tempo esgotado", resultado)

    def test_weather_response_is_formatted(self) -> None:
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "current_condition": [
                    {
                        "temp_C": "18",
                        "FeelsLikeC": "17",
                        "humidity": "60",
                        "weatherDesc": [{"value": "Parcialmente nublado"}],
                    }
                ]
            },
        )

        with patch.object(Orchestration.requests, "get", return_value=response):
            resultado = Orchestration.obter_clima("Curitiba")

        self.assertIn("18°C", resultado)
        self.assertIn("Parcialmente nublado", resultado)

    def test_web_search_formats_sources(self) -> None:
        response = SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {
                "items": [
                    {
                        "title": "Resultado",
                        "snippet": "Resumo",
                        "link": "https://example.com",
                    }
                ]
            },
        )

        with (
            patch.dict(
                os.environ,
                {"GOOGLE_API_KEY": "test-key", "GOOGLE_CSE_ID": "test-engine"},
            ),
            patch.object(Orchestration.requests, "get", return_value=response) as get,
        ):
            resultado = Orchestration.pesquisar_web("consulta")

        self.assertIn("Título: Resultado", resultado)
        self.assertIn("Resumo: Resumo", resultado)
        self.assertIn("Fonte: https://example.com", resultado)
        get.assert_called_once_with(
            Orchestration.GOOGLE_SEARCH_URL,
            params={
                "key": "test-key",
                "cx": "test-engine",
                "q": "consulta",
                "num": 5,
            },
            timeout=10,
        )

    def test_web_search_reports_missing_google_configuration(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            resultado = Orchestration.pesquisar_web("consulta")

        self.assertIn("GOOGLE_API_KEY", resultado)
        self.assertIn("GOOGLE_CSE_ID", resultado)

    def test_openapi_server_exposes_tool_operations(self) -> None:
        schema = openwebui_tools.app.openapi()

        self.assertEqual(
            schema["paths"]["/obter_clima"]["post"]["operationId"],
            "obter_clima",
        )
        self.assertEqual(
            schema["paths"]["/pesquisar_web"]["post"]["operationId"],
            "pesquisar_web",
        )

    def test_openapi_climate_tool_uses_existing_orchestrator(self) -> None:
        from fastapi.testclient import TestClient

        with (
            patch.dict(os.environ, {"BALLIM_TOOLS_API_KEY": "test-token"}),
            patch.object(
                openwebui_tools,
                "consultar_clima",
                return_value="Clima em Curitiba: 18°C",
            ) as consultar,
        ):
            response = TestClient(openwebui_tools.app).post(
                "/obter_clima",
                json={"cidade": "Curitiba"},
                headers={"Authorization": "Bearer test-token"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"resultado": "Clima em Curitiba: 18°C"})
        consultar.assert_called_once_with("Curitiba")

    def test_openapi_tools_reject_requests_without_bearer_token(self) -> None:
        from fastapi.testclient import TestClient

        with patch.dict(os.environ, {"BALLIM_TOOLS_API_KEY": "test-token"}):
            client = TestClient(openwebui_tools.app)
            for headers in ({}, {"Authorization": "Bearer wrong-token"}):
                with self.subTest(headers=headers):
                    response = client.post(
                        "/pesquisar_web",
                        json={"consulta": "consulta"},
                        headers=headers,
                    )

                    self.assertEqual(response.status_code, 401)
                    self.assertEqual(response.headers["www-authenticate"], "Bearer")

    def test_openapi_tools_fail_closed_without_configured_token(self) -> None:
        from fastapi.testclient import TestClient

        with patch.dict(os.environ, {"BALLIM_TOOLS_API_KEY": ""}):
            response = TestClient(openwebui_tools.app).get("/health")

        self.assertEqual(response.status_code, 503)
        self.assertIn("não está configurada", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
