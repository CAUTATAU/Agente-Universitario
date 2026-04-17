from app.adapters.knowledge_adapter import query_knowledge_base
from strands.tools import tool

@tool(
    name="knowledge_base_query",
    description="Use this tool to query the knowledge base for information. Input should be a string"
)
def knowledge_base_query(query: str) -> str:
    """
    Queries the knowledge base with the given query string and returns the results.

    Args:
        query (str): The query string to search in the knowledge base.

    Returns:
        str: The results from the knowledge base query.
    """
    return query_knowledge_base(query)