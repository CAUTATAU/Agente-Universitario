from strands.tools import tool

from app.adapters.data_avaliacoes_adapter import get_exams_date
from app.tools.token_provider import resolve_token


@tool(
    name="exam_dates",
    description="Get the student's exam dates."
)
def exam_dates(agent=None) -> dict:
    return get_exams_date(resolve_token(agent))
