from strands.tools import tool

from app.adapters.horario_disciplinas_adapter import get_disciplines_hour
from app.tools.token_provider import resolve_token


@tool(
    name="disciplines_schedule",
    description=(
        "Weekly class timetable: which weekday and clock time each discipline meets, already "
        "decoded to readable form. Use for 'what time is my class today'. For exam dates use "
        "exam_dates."
    )
)
def disciplines_schedule(agent=None) -> dict:
    return get_disciplines_hour(resolve_token(agent))
