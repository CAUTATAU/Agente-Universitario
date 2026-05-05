from strands.tools import tool
from app.adapters.data_avaliacoes_adapter import get_exams_date

@tool(
    name="exam_dates",
    description="Use this tool to get the exam dates for the student. Input should be the student's authentication token."
)
def exam_dates(token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0Iiwibm9tZSI6IlJhZmFlbGEgUmliZWlybyBMaW1hIiwiY3Vyc28iOiJDaVx1MDBlYW5jaWEgZGEgQ29tcHV0YVx1MDBlN1x1MDBlM28iLCJleHAiOjE3NzgwMDY3NjB9.LRMNRh_rGkQB-oVLLJAdmpyOmiQ7okCcLQv6T1asLhk") -> dict:
    return get_exams_date(token)