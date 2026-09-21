from strands.tools import tool

from app.adapters.notas_adapter import get_current_grades
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="current_semester_grades",
    description=(
        "Notas parciais (AV1, AV2, AV3) do semestre em ANDAMENTO. Use sempre que o aluno "
        "perguntar sobre a nota deste semestre, como foi numa prova recente, ou como está "
        "indo agora - student_performance responde sobre o ultimo periodo ja fechado (o "
        "semestre passado) e nao serve para isso. Nota ainda nao lancada vem nula."
    )
)
def current_semester_grades(agent=None) -> dict:
    return resultado_json(get_current_grades(resolve_token(agent)))
