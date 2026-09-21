from strands.tools import tool

from app.adapters.perfil_adapter import get_student_profile
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="student_profile",
    description=(
        "The student's own profile: name, course, current semester and enrollment status. Use "
        "when the student asks about themselves ('what is my course', 'what semester am I in')."
    )
)
def student_profile(agent=None) -> dict:
    return resultado_json(get_student_profile(resolve_token(agent)))
