from strands.tools import tool

from app.adapters.knowledge_adapter import query_knowledge_base


@tool(
    name="knowledge_base_query",
    description="Search the university knowledge base for institutional information. Input: a search query."
)
def knowledge_base_query(query: str) -> str:
    return query_knowledge_base(query)
