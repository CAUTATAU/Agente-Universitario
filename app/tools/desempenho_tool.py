from strands.tools import tool

from app.adapters.desempenho_adapter import get_student_performance, get_student_performance_unique
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="student_performance",
    description=(
        "Current-semester grades (AV1/AV2/AV3), attendance, absences and the computed average, "
        "pass/fail status and score still needed in AV3, for ALL enrolled disciplines. Use for "
        "'my grades' or 'how am I doing'. For previous semesters use academic_history."
    )
)
def student_performance(agent=None) -> dict:
    return resultado_json(get_student_performance(resolve_token(agent)))


@tool(
    name="student_performance_unique",
    description=(
        "Same data as student_performance but for ONE discipline. Input: discipline code (ex: "
        "'S981'). Use when the student asks about grades or attendance in a specific subject. For "
        "its professor or workload use student_disciplines_unique."
    )
)
def student_performance_unique(code: str, agent=None) -> dict:
    return resultado_json(get_student_performance_unique(resolve_token(agent), code))
