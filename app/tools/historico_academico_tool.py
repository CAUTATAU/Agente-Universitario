from strands.tools import tool

from app.adapters.historico_academico_adapter import get_student_history
from app.tools.token_provider import resolve_token


@tool(
    name="academic_history",
    description="Get the student's academic history by semester."
)
def academic_history(agent=None) -> dict:
    return get_student_history(resolve_token(agent))
