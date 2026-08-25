from strands.tools import tool

from app.adapters.disciplinas_adapter import get_disciplines, get_disciplines_unique
from app.tools.token_provider import resolve_token


@tool(
    name="student_disciplines",
    description="List the student's enrolled disciplines with code, name, professor and schedule."
)
def student_disciplines(agent=None) -> dict:
    return get_disciplines(resolve_token(agent))


@tool(
    name="student_disciplines_unique",
    description="Get details of one enrolled discipline. Input: discipline code."
)
def student_disciplines_unique(code: str, agent=None) -> dict:
    return get_disciplines_unique(resolve_token(agent), code)
