from strands.tools import tool

from app.adapters.data_avaliacoes_adapter import get_exams_date
from app.tools.token_provider import resolve_token


@tool(
    name="exam_dates",
    description=(
        "Calendar dates of the AV1, AV2 and AV3 exams for each discipline. Use for 'when is my "
        "test' or 'exam schedule'. For the weekly class timetable use disciplines_schedule."
    )
)
def exam_dates(agent=None) -> dict:
    return get_exams_date(resolve_token(agent))
