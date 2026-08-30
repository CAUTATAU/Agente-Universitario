from strands.tools import tool

from app.adapters.knowledge_adapter import query_knowledge_base


@tool(
    name="knowledge_base_query",
    description=(
        "Search Unifor's institutional knowledge base. Use it for ANY question about the "
        "university itself rather than the student's own records: campus places and how to get "
        "around (blocks, sectors, parking), food courts and dining, library, sports complex, "
        "opening hours, enrollment and academic calendar, scholarships and financing, "
        "internships and careers, exchange programs, student services and support, rules and "
        "policies. Prefer calling this tool over saying you don't know. Input: a search query "
        "in Portuguese."
    )
)
def knowledge_base_query(query: str) -> str:
    return query_knowledge_base(query)
