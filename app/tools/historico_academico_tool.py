from strands.tools import tool
from app.adapters.historico_academico_adapter import get_student_history

@tool(
    name="academic_history",
    description="Use this tool to get the student's complete academic history, organized by semesters. Input should be the student's authentication token."
)
def academic_history(token: str) -> dict:
    return get_student_history(token)