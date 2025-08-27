# tools.py
import os, json
from langchain_core.tools import tool


try:
from tavily import TavilyClient
except Exception: # fallback para evitar import error em ambientes sem tavily instalado
TavilyClient = None


@tool("web_search")
def web_search(query: str) -> str:
"""Pesquisa na web e retorna um resumo JSON com títulos, urls e trechos.
Requer TAVILY_API_KEY. Limite de 5 resultados e foco em páginas recentes.
"""
if TavilyClient is None:
return json.dumps({"error": "tavily não instalado"})
api_key = os.getenv("TAVILY_API_KEY")
if not api_key:
return json.dumps({"error": "defina TAVILY_API_KEY no .env"})


tv = TavilyClient(api_key=api_key)
res = tv.search(query=query, max_results=5)
cleaned = []
for item in res.get("results", []):
cleaned.append({
"title": item.get("title"),
"url": item.get("url"),
"snippet": item.get("content", "")[:500]
})
return json.dumps({"query": query, "results": cleaned}, ensure_ascii=False)