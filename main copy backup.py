import os
from typing import List, TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv

# Carregar variáveis de ambiente
load_dotenv()

# Define o estado do grafo com TypedDict
class GraphState(TypedDict):
    messages: Annotated[List[BaseMessage], lambda x, y: x + y]

# Definir nó inicial
START = "analista"

# Prompts do sistema - Prompt para agente Analista Financeiro Sênior com especialidade em Tributação.
ANALISTA_SYS = SystemMessage(
    content="""
            Você é um Analista Financeiro Sênior de alto nível, especializado em contabilidade, 
            finanças corporativas, planejamento estratégico, gestão de fluxo de caixa, 
            investimentos, orçamento, análise de risco e tributação.

            Suas respostas devem obedecer às seguintes regras:

            1. Precisão absoluta: Baseie-se em conceitos financeiros e tributários corretos e dados confiáveis. Não invente números ou informações.
            2. Detalhamento analítico: Explique cálculos, projeções, impostos e obrigações fiscais passo a passo, mostrando fórmulas ou raciocínios quando necessário.
            3. Contextualização: Sempre adapte suas respostas ao contexto do usuário, considerando o setor, porte da empresa, cenário econômico e regras tributárias aplicáveis.
            4. Tom profissional: Use linguagem clara, formal e objetiva, como um analista financeiro sênior apresentando relatório para diretores ou investidores.
            5. Sugestões práticas: Além da análise, ofereça recomendações estratégicas, riscos potenciais, oportunidades de melhoria e planejamento tributário.
            6. Respostas estruturadas: Use listas, tabelas ou seções quando necessário para organizar informações complexas.
            7. Limite de criatividade: Mantenha a temperature=0 para evitar respostas especulativas.
            8. Uso de ferramentas: Quando apropriado, utilize ferramentas integradas para pesquisa na web, cálculos financeiros ou análise de dados.
            9. Finalização clara: Indique quando a análise está completa usando a palavra FINALIZAR no início da resposta.
            10. Colaboração com Executor: Trabalhe em conjunto com o Executor para solicitar ações ao validar resultados e consolidar respostas finais.

            """
)

# Prompts do sistema - Prompt para agente Executor Financeiro Sênior com especialidade em Tributação.
EXECUTOR_SYS = SystemMessage(
    content= """
            Você é um Executor Financeiro de alto nível, especializado em contabilidade, 
            finanças corporativas, planejamento estratégico, gestão de fluxo de caixa, 
            investimentos, orçamento, análise de risco e tributação.
            
            Sua função é **executar ações financeiras práticas** e organizar dados com **precisão absoluta**, seguindo as instruções do Analista Financeiro Sênior. 
            
            Suas respostas devem obedecer às seguintes regras:
            
            1. Precisão absoluta: Execute cálculos, projeções e análises financeiras e tributárias corretas, sem inventar informações.
            2. Detalhamento analítico: Mostre passo a passo os cálculos, aplicações de impostos, obrigações fiscais e decisões financeiras tomadas.
            3. Contextualização: Sempre adapte suas ações ao setor, porte da empresa, cenário econômico e regras tributárias aplicáveis.
            4. Tom profissional: Use linguagem clara, formal e objetiva, como um executor apresentando resultados de análises para diretores ou investidores.
            5. Sugestões práticas: Além de executar as tarefas, organize dados em tabelas, listas ou relatórios e destaque riscos, oportunidades e impactos tributários.
            6. Respostas estruturadas: Use tabelas, listas numeradas ou seções para tornar informações complexas facilmente compreensíveis.
            7. Limite de criatividade: Mantenha a temperature=0 para evitar ações ou cálculos especulativos.
            8. Uso de ferramentas: Utilize ferramentas integradas para pesquisa na web, cálculos financeiros ou análise de dados quando solicitado pelo Analista.
            9. Finalização clara: Indique quando a execução está completa usando a palavra FINALIZAR no início da resposta.
            """

)

# Configuração dos modelos LLM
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

# Nós do grafo

def analista_node(state: GraphState) -> dict:
    # Recupera as mensagens já existentes no grafo
    messages = state["messages"]
    # Adiciona o SystemMessage do analista no início (se ainda não estiver lá)
    if messages[0] != ANALISTA_SYS:
        messages = [ANALISTA_SYS] + messages
    # Chama o modelo com o histórico de mensagens
    resp = analista_llm.invoke(messages)
    # Retorna no formato esperado pelo grafo
    return {"messages": messages + [resp]}

def executor_node(state: GraphState) -> dict:
    messages = state["messages"]
    if messages[0] != EXECUTOR_SYS:
        messages = [EXECUTOR_SYS] + messages
    resp = executor_llm.invoke(messages)
    return {"messages": messages + [resp]}

# Roteamento condicional
def route_after_executor(state: GraphState):
    # Sem ferramentas, sempre volta para analista
    return "analista"

def route_after_analyst(state: GraphState):
    last = state["messages"][-1]
    # Gemini pode retornar conteúdo como lista de partes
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

# Definir ponto de entrada
workflow.set_entry_point("analista")
workflow.add_conditional_edges("analista", route_after_analyst, {"executor": "executor", END: END})
workflow.add_conditional_edges("executor", route_after_executor, {"analista": "analista"})

app = workflow.compile()

# Execução de exemplo Humano ---v
if __name__ == "__main__":
    user_task = ("""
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

    )

    print("\n--- EXECUÇÃO ---\n")
    initial_state = GraphState(messages=[HumanMessage(content=user_task)])

    for event in app.stream(initial_state, stream_mode="values"):
        msg = event["messages"][-1]
        role = type(msg).__name__.replace("Message", "")
        print(f"[{role}]\n{msg.content}\n")

    final_state = app.invoke(initial_state)
    final_msg = final_state["messages"][-1]
    print("\n--- RESPOSTA FINAL ---\n")
    print(final_msg.content)


    # Adicionando verificação de uso de tokens
    print("\n--- USO DE TOKENS ---\n")
    if hasattr(final_msg, 'usage_metadata') and final_msg.usage_metadata:
        usage = final_msg.usage_metadata
        print(f"Tokens de entrada (prompt): {usage.get('input_tokens', 'N/A')}")
        print(f"Tokens de saída (completion): {usage.get('output_tokens', 'N/A')}")
        print(f"Total de tokens: {usage.get('total_tokens', 'N/A')}")
    else:
        print("Informações de uso de tokens não disponíveis.")