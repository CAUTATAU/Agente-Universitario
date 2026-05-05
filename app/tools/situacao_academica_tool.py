from strands.tools import tool
from app.adapters.situacao_academica_adapter import get_student_academic_situation

@tool(
    name="academic_situation",
    description="Use this tool to get the student's academic situation, concluded course hours and pending course hours, including Input should be the student's authentication token."
)
def academic_situation(token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0Iiwibm9tZSI6IlJhZmFlbGEgUmliZWlybyBMaW1hIiwiY3Vyc28iOiJDaVx1MDBlYW5jaWEgZGEgQ29tcHV0YVx1MDBlN1x1MDBlM28iLCJleHAiOjE3NzgwMjMzOTJ9.a42ZhtetTepfzYLMvoCs4tzY_tmciwZY7bSuFRgAD00") -> dict:
    return get_student_academic_situation(token)