from strands.tools import tool

from app.adapters.situacao_academica_adapter import get_student_academic_situation
from app.tools.token_provider import resolve_token


@tool(
    name="academic_situation",
    description=(
        "Progress towards graduation: required versus completed hours for mandatory and elective "
        "credits, with the percentage already completed. Use for 'how much is left to graduate' "
        "or 'how many hours do I still need'."
    )
)
def academic_situation(agent=None) -> dict:
    return get_student_academic_situation(resolve_token(agent))
