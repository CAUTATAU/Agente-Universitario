from strands.tools import tool

from app.adapters.situacao_academica_adapter import get_student_academic_situation
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="academic_situation",
    description=(
        "Inclui a performance media global (PMG), o semestre do aluno e o semestre de "
        "referencia, alem da carga horaria obtida, cursando e exigida. "
        "Progress towards graduation: required versus completed hours for mandatory and elective "
        "credits, with the percentage already completed. Use for 'how much is left to graduate' "
        "or 'how many hours do I still need'."
    )
)
def academic_situation(agent=None) -> dict:
    return resultado_json(get_student_academic_situation(resolve_token(agent)))
