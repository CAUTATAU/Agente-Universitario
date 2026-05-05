from strands.tools import tool
from app.adapters.data_avaliacoes_adapter import get_exams_date

@tool(
    name="exam_dates",
    description="Use this tool to get the exam dates for the student. Input should be the student's authentication token."
)
def exam_dates(token: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI0Iiwibm9tZSI6IlJhZmFlbGEgUmliZWlybyBMaW1hIiwiY3Vyc28iOiJDaVx1MDBlYW5jaWEgZGEgQ29tcHV0YVx1MDBlN1x1MDBlM28iLCJleHAiOjE3NzgwMjcwNDd9.yHFk4ul7AAmW_O6txIxKtvnnpSvf_JZ9fYpIHVgbzJ0") -> dict:
    return get_exams_date(token)