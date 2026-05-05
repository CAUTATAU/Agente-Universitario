from app.adapters.desempenho_adapter import get_student_performance, get_student_performance_unique
from strands.tools import tool

@tool(
    name="student_performance",
    description="Use this tool to get the student's performance data, including grades and attendance. Input should be the student's authentication token."
)
def student_performance(token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwibm9tZSI6Ikx1Y2FzIFNpbHZhIEdvbWVzIiwiY3Vyc28iOiJNZWRpY2luYSIsImV4cCI6MTc3ODAwNDA4Nn0.9rtUe3yxEuPI9Bq62Cs531tzB5ayHUtCymtM2bfTj6c") -> dict:
    return get_student_performance(token)


@tool(
    name="student_performance_unique",
    description="Use this tool to get the student's performance data for a specific course, including grades and attendance. Input should be the student's authentication token and the course code (ex: 'S981')."
)
def student_performance_unique(code:str, token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIzIiwibm9tZSI6Ikx1Y2FzIFNpbHZhIEdvbWVzIiwiY3Vyc28iOiJNZWRpY2luYSIsImV4cCI6MTc3ODAwNDA4Nn0.9rtUe3yxEuPI9Bq62Cs531tzB5ayHUtCymtM2bfTj6c") -> dict:
    return get_student_performance_unique(token, code)