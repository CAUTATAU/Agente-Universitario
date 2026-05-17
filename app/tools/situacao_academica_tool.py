from strands.tools import tool
from app.adapters.situacao_academica_adapter import get_student_academic_situation

@tool(
    name="academic_situation",
    description="Use this tool to get the student's academic situation, concluded course hours and pending course hours, including Input should be the student's authentication token."
)
def academic_situation(token: str) -> dict:
    return get_student_academic_situation(token)