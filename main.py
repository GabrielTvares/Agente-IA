import os
from typing import List, TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
from fpdf import FPDF
from colorama import init, Fore, Style

# Inicializa colorama para terminal
init(autoreset=True)

# Carregar variáveis de ambiente
load_dotenv()

# Define o estado do grafo
class GraphState(TypedDict):
    messages: Annotated[List[BaseMessage], lambda x, y: x + y]

# Ponto de entrada do grafo
START = "analista"

# Prompt do Analista Financeiro Sênior com Tributação
ANALISTA_SYS = SystemMessage(
    content="""
Você é um Analista Financeiro Sênior de alto nível, especializado em contabilidade, 
finanças corporativas, planejamento estratégico, gestão de fluxo de caixa, 
investimentos, orçamento, análise de risco e tributação.

Siga estas regras:
1. Precisão absoluta.
2. Detalhamento analítico passo a passo.
3. Contextualização conforme setor, porte e legislação.
4. Tom profissional.
5. Sugestões práticas e planejamento tributário.
6. Respostas estruturadas (listas, tabelas, seções).
7. Limite de criatividade: temperature=0.
8. Indique FINALIZAR quando a análise estiver completa.
9. Colabore com Executor para validação e consolidação de resultados.
"""
)

# Prompt do Executor Financeiro Sênior
EXECUTOR_SYS = SystemMessage(
    content="""
Você é um Executor Financeiro de alto nível, especializado em contabilidade, 
finanças corporativas, planejamento estratégico, gestão de fluxo de caixa, 
investimentos, orçamento, análise de risco e tributação.

Siga estas regras:
1. Execute ações financeiras precisas.
2. Detalhamento analítico dos cálculos e impostos.
3. Contextualização conforme setor e legislação.
4. Tom profissional.
5. Organize dados em tabelas, listas ou relatórios.
6. Respostas estruturadas.
7. Limite de criatividade: temperature=0.
8. Indique FINALIZAR quando a execução estiver completa.
"""
)

# Configuração dos modelos
analista_llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-flash-8b",
    temperature=0,
    google_api_key=os.getenv("GOOGLE_API_KEY")
)

executor_llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-flash-8b",
    temperature=0,
    google_api_key=os.getenv("GOOGLE_API_KEY")
)

# Funções dos nós
def analista_node(state: GraphState) -> dict:
    messages = state["messages"]
    if messages[0] != ANALISTA_SYS:
        messages = [ANALISTA_SYS] + messages
    resp = analista_llm.invoke(messages)
    return {"messages": messages + [resp]}

def executor_node(state: GraphState) -> dict:
    messages = state["messages"]
    if messages[0] != EXECUTOR_SYS:
        messages = [EXECUTOR_SYS] + messages
    resp = executor_llm.invoke(messages)
    return {"messages": messages + [resp]}

# Rotas condicionais
def route_after_executor(state: GraphState):
    return "analista"

def route_after_analyst(state: GraphState):
    last = state["messages"][-1]
    content = last.content
    if isinstance(content, list):
        content = " ".join([part.get("text", "") if isinstance(part, dict) else str(part) for part in content])
    if isinstance(last, AIMessage) and content:
        if "FINALIZAR" in content.upper():
            return END
    return "executor"

# Montagem do grafo
workflow = StateGraph(GraphState)
workflow.add_node("analista", analista_node)
workflow.add_node("executor", executor_node)
workflow.set_entry_point("analista")
workflow.add_conditional_edges("analista", route_after_analyst, {"executor": "executor", END: END})
workflow.add_conditional_edges("executor", route_after_executor, {"analista": "analista"})
app = workflow.compile()

# Função para imprimir no terminal com cores
def imprimir_relatorio_terminal(titulo, conteudo):
    print(Fore.CYAN + Style.BRIGHT + f"\n=== {titulo.upper()} ===\n")
    print(Fore.WHITE + conteudo)
    print(Fore.CYAN + Style.BRIGHT + "="*40 + "\n")

# Função para gerar PDF
def gerar_pdf(titulo, conteudo, nome_arquivo="relatorio_financeiro.pdf"):
    caminho = os.path.join("/home/turbineduca/Documentos", nome_arquivo)
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, titulo, ln=True, align="C")
    pdf.ln(10)
    pdf.set_font("Arial", '', 12)
    for linha in conteudo.split("\n"):
        pdf.multi_cell(0, 8, linha)
    pdf.output(caminho)
    print(f"Relatório PDF gerado: {caminho}")

# Execução principal
if __name__ == "__main__":
    user_task = """
Uma empresa de médio porte no setor de tecnologia apresenta os seguintes dados para o próximo ano fiscal: 
- Receita projetada: R$ 25.000.000
- Custos operacionais: R$ 12.000.000
- Despesas financeiras: R$ 1.500.000
- Estoque médio: R$ 3.000.000

Considerando as alíquotas de impostos federais e estaduais vigentes:
- IRPJ: 15% mais adicional 10%
- CSLL: 9%
- PIS: 0,65%
- COFINS: 3%
- ICMS: 18%

Calcule:
1. O lucro líquido projetado após impostos.
2. O impacto tributário de cada imposto sobre o lucro e o fluxo de caixa.
3. Sugira estratégias legais de planejamento tributário para otimizar o resultado financeiro.
4. Indique recomendações para melhorar o capital de giro, reduzir custos e aumentar a liquidez sem comprometer o crescimento da empresa.
"""

    initial_state = GraphState(messages=[HumanMessage(content=user_task)])

    print("\n--- EXECUÇÃO ---\n")
    for event in app.stream(initial_state, stream_mode="values"):
        msg = event["messages"][-1]
        role = type(msg).__name__.replace("Message", "")
        imprimir_relatorio_terminal(role, msg.content)

    final_state = app.invoke(initial_state)
    final_msg = final_state["messages"][-1]

    print("\n--- RESPOSTA FINAL ---\n")
    imprimir_relatorio_terminal("RELATÓRIO FINAL", final_msg.content)

    # Salvar PDF
    gerar_pdf("Relatório Financeiro", final_msg.content)

    # Uso de tokens
    print("\n--- USO DE TOKENS ---\n")
    if hasattr(final_msg, 'usage_metadata') and final_msg.usage_metadata:
        usage = final_msg.usage_metadata
        print(f"Tokens de entrada (prompt): {usage.get('input_tokens', 'N/A')}")
        print(f"Tokens de saída (completion): {usage.get('output_tokens', 'N/A')}")
        print(f"Total de tokens: {usage.get('total_tokens', 'N/A')}")
    else:
        print("Informações de uso de tokens não disponíveis.")
