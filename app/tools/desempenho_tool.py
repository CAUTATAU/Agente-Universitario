from app.adapters.desempenho_adapter import get_student_performance, get_student_performance_unique
from strands.tools import tool

@tool(
    name="student_performance",
    description="Use this tool to get the student's performance data, including grades and attendance. Input should be the student's authentication token."
)
def student_performance(token: str) -> dict:
    return get_student_performance(token)


@tool(
    name="student_performance_unique",
    description="Use this tool to get the student's performance data for a specific course, including grades and attendance. Input should be the student's authentication token and the course code (ex: 'S981')."
)
def student_performance_unique(code:str, token: str) -> dict:
    return get_student_performance_unique(token, code)