from strands.tools import tool

from app.adapters.desempenho_adapter import get_student_performance, get_student_performance_unique
from app.tools.token_provider import resolve_token


@tool(
    name="student_performance",
    description="Get the student's grades, attendance and computed averages/status for all enrolled disciplines."
)
def student_performance(agent=None) -> dict:
    return get_student_performance(resolve_token(agent))


@tool(
    name="student_performance_unique",
    description="Get grades, attendance and computed averages/status for one discipline. Input: discipline code (ex: 'S981')."
)
def student_performance_unique(code: str, agent=None) -> dict:
    return get_student_performance_unique(resolve_token(agent), code)
