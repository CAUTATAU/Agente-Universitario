from strands.tools import tool
from app.adapters.historico_academico_adapter import get_student_history

@tool(
    name="academic_history",
    description="Use this tool to get the student's complete academic history, organized by semesters. Input should be the student's authentication token."
)
def academic_history(token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0Iiwibm9tZSI6IlJhZmFlbGEgUmliZWlybyBMaW1hIiwiY3Vyc28iOiJDaVx1MDBlYW5jaWEgZGEgQ29tcHV0YVx1MDBlN1x1MDBlM28iLCJleHAiOjE3NzgwMjcwNDd9.yHFk4ul7AAmW_O6txIxKtvnnpSvf_JZ9fYpIHVgbzJ0") -> dict:
    return get_student_history(token)