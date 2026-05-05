from strands.tools import tool
from app.adapters.disciplinas_adapter import get_disciplines

@tool(
    name="student_disciplines",
    description="Use this tool to get the student's disciplines. Input should be the student's authentication token."
)
def student_disciplines(token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0Iiwibm9tZSI6IlJhZmFlbGEgUmliZWlybyBMaW1hIiwiY3Vyc28iOiJDaVx1MDBlYW5jaWEgZGEgQ29tcHV0YVx1MDBlN1x1MDBlM28iLCJleHAiOjE3NzgwMjMzOTJ9.a42ZhtetTepfzYLMvoCs4tzY_tmciwZY7bSuFRgAD00") -> dict:
    return get_disciplines(token)