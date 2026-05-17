from strands.tools import tool
from app.adapters.data_avaliacoes_adapter import get_exams_date

@tool(
    name="exam_dates",
    description="Use this tool to get the exam dates for the student. Input should be the student's authentication token."
)
def exam_dates(token: str) -> dict:
    return get_exams_date(token)