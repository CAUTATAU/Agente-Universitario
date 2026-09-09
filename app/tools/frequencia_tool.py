from strands.tools import tool

from app.adapters.frequencia_adapter import get_student_attendance
from app.tools.token_provider import resolve_token


@tool(
    name="student_attendance",
    description=(
        "Faltas e presencas por disciplina no semestre CORRENTE, com o detalhe por mes. "
        "Use sempre que o aluno perguntar sobre faltas ou frequencia deste semestre - "
        "student_performance responde sobre o ultimo periodo ja lancado, que e o semestre "
        "anterior, e nao serve para essa pergunta."
    )
)
def student_attendance(agent=None) -> dict:
    return get_student_attendance(resolve_token(agent))
