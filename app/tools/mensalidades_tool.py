from strands.tools import tool
from app.adapters.mensalidades_adapter import get_bills, get_pending_bills

@tool(
    name="student_bills",
    description="Use this tool to get the student's bills. Input should be the student's authentication token."
)
def student_bills(token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0Iiwibm9tZSI6IlJhZmFlbGEgUmliZWlybyBMaW1hIiwiY3Vyc28iOiJDaVx1MDBlYW5jaWEgZGEgQ29tcHV0YVx1MDBlN1x1MDBlM28iLCJleHAiOjE3NzgwMjcwNDd9.yHFk4ul7AAmW_O6txIxKtvnnpSvf_JZ9fYpIHVgbzJ0") -> dict:
    return get_bills(token)

@tool(
    name="student_pending_bills",
    description="Use this tool to get the student's pending bills. Input should be the student's authentication token."
)
def student_pending_bills(token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0Iiwibm9tZSI6IlJhZmFlbGEgUmliZWlybyBMaW1hIiwiY3Vyc28iOiJDaVx1MDBlYW5jaWEgZGEgQ29tcHV0YVx1MDBlN1x1MDBlM28iLCJleHAiOjE3NzgwMjcwNDd9.yHFk4ul7AAmW_O6txIxKtvnnpSvf_JZ9fYpIHVgbzJ0") -> dict:
    return get_pending_bills(token)