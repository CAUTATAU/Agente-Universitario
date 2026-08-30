from strands.tools import tool

from app.adapters.situacao_academica_adapter import get_student_academic_situation
from app.tools.token_provider import resolve_token


@tool(
    name="academic_situation",
    description="Get the student's academic situation: concluded and pending course hours."
)
def academic_situation(agent=None) -> dict:
    return get_student_academic_situation(resolve_token(agent))
