# 01 Visão geral da arquitetura

Agente Analista (Planner/Reviewer)

Papel: decompor tarefa, requisitar ações ao Executor, revisar e consolidar o resultado final.

Não usa tools diretamente (foco em raciocínio e validação).

Agente Executor (Researcher/Doer)

Papel: executar ações concretas (ex.: web_search) e retornar achados estruturados.

Usa tools (ex.: Tavily, bancos de dados, etc.).

Orquestração com LangGraph

Grafo com 3 nós: analista, executor, tools.

Fluxo: START → analista → executor → (tools?) → executor → analista … → END.

Encerramento: quando o Analista marcar a resposta final (palavra-chave FINALIZAR).

# 02 Diagrama de fluxo (Mermaid)
```flowchart LR
START([START]) --> A[Agente Analista\n(planeja e valida)]
A --> B[Agente Executor\n(executa e pode chamar tools)]
B -->|Se pediu tool| T[[ToolNode\n(web_search, etc.)]]
T --> B
B -->|Sem tool call| A
A `->|Concluiu\nFINALIZAR| END([END])
```

# 03 Diagrama de sequência (Mermaid)
sequenceDiagram
participant User as Usuário
participant Ana as Agente Analista
participant Exe as Agente Executor
participant Tools as Tools (ex.: web_search)


User->>Ana: Objetivo (tarefa)
Ana->>Exe: Plano + pedidos de ação
Exe->>Tools: Chama tool (ex.: pesquisa)
Tools-->>Exe: Resultados (fontes)
Exe-->>Ana: Achados estruturados
Ana-->>User: Resposta consolidada (FINALIZAR)

# 04 Pré‑requisitos

Python 3.10+

Conta/Chave da sua LLM (Gemini 1.5 Flash via langchain-google-genai).

Opcional: chave Tavily para pesquisa web.

# 05 INSTALAÇÃO: CRIAR E ATIVAR AMBIENTE VIRTUAL

python3 -m venv .venv && source .venv/bin/activate

# 06 INSTALAÇÃO: PACOTES Python, Langchain, langgraph, Langchain-google-genai, Tavily-Python, Python-Dotenv.

pip install -U langchain langgraph langchain-google-genai tavily-python python-dotenv

# 07 INSTALAR COLORAMA(colorir terminal):
source .venv/bin/activate  # ativa o venv
pip install colorama

# 08 INSTALAR FPDF (exporta resposta em pdf):
source .venv/bin/activate  # ativar venv
pip install fpdf

# 07 CONFIGURAR .env:
GOOGLE_API_KEY=coloque_sua_chave_gemini
--v Opcional, só se usar a tool de pesquisa Tavily
TAVILY_API_KEY=coloque_sua_chave_tavily

# INFORMAÇÕES ADICIONAIS

main.py — grafo com 2 agentes (Analista & Executor usando Gemini 1.5 Flash-8b)

tools.py — exemplo de tool de pesquisa web
Usa Tavily como motor (simples e rápido). Você pode trocar por SerpAPI, DuckDuckGo, etc.

# Como rodar (passo a passo)

# 01-Criar ambiente e instalar deps (vide seção de instalação).

# 02-Configurar .env com GOOGLE_API_KEY (e opcional TAVILY_API_KEY).

# 03-Salvar arquivos tools.py e main.py conforme acima.

# 04-Executar: python3 main.py