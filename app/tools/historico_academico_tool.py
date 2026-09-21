from strands.tools import tool

from app.adapters.historico_academico_adapter import get_student_history
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="academic_history",
    description=(
        "Grades, attendance and final status of PAST semesters, grouped by semester. Use for "
        "already completed or failed disciplines and transcript questions. For the current "
        "semester use student_performance."
    )
)
def academic_history(agent=None) -> dict:
    return resultado_json(get_student_history(resolve_token(agent)))
