from strands.tools import tool

from app.adapters.disciplinas_adapter import get_disciplines, get_disciplines_unique
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="student_disciplines",
    description=(
        "Disciplines the student is enrolled in this semester, with code, name, professor, class "
        "schedule, workload and evaluation type. Also use it to map a discipline NAME to its code "
        "before calling a tool that requires a code. Returns no grades: for those use "
        "student_performance."
    )
)
def student_disciplines(agent=None) -> dict:
    return resultado_json(get_disciplines(resolve_token(agent)))


@tool(
    name="student_disciplines_unique",
    description=(
        "Details of ONE enrolled discipline: professor, schedule, workload and evaluation type. "
        "Input: discipline code. For grades in that discipline use student_performance_unique."
    )
)
def student_disciplines_unique(code: str, agent=None) -> dict:
    return resultado_json(get_disciplines_unique(resolve_token(agent), code))
