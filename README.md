# 🤖 Assistente Pessoal Local com Ollama & Function Calling

Assistente de IA executado 100% localmente utilizando **Ollama**, customizado via `Modelfile` e integrado a um orquestrador em **Python** para execução de ferramentas em tempo real (*Tool Calling*).

## ✨ Funcionalidades

- **Customização de Comportamento (`Modelfile`):** Prompt de sistema estruturado para raciocínio analítico passo a passo, tarefas cotidianas e prevenção de alucinações.
- **Clima em Tempo Real:** Integração com API externa (`wttr.in`) acionada automaticamente pelo modelo ao detectar perguntas sobre temperatura ou previsão do tempo.
- **Pesquisa Web Dinâmica:** Busca de informações atualizadas na internet via `DDGS` (DuckDuckGo Search) para responder sobre notícias, fatos recentes e consultas gerais.
- **Otimizado para Hardware Doméstico:** Configurado para rodar integralmente em GPUs com **8 GB de VRAM** mantendo alta taxa de tokens por segundo.

## 🛠️ Tecnologias Utilizadas

- **[Ollama](https://ollama.com/):** Motor de inferência local.
- **Modelo Base:** `qwen3:8b` (escolhido pelo equilíbrio entre raciocínio lógico, suporte nativo a *Tool Calling* e desempenho em português).
- **Python 3:** Orquestração do loop de conversação e execução das ferramentas (`ollama`, `requests`, `ddgs`).

## 💻 Requisitos de Hardware Testados

- **GPU:** 8 GB de VRAM (consumo médio de ~6.5 GB com janela de contexto `num_ctx 8192`).
- **RAM:** 16 GB.

## 🚀 Como Executar

1. **Crie o modelo customizado no Ollama:**
   ```bash
   ollama create meu-assistente -f Modelfile
