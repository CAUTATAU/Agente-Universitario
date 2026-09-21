from strands.tools import tool

from app.adapters.horario_disciplinas_adapter import get_disciplines_hour
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="disciplines_schedule",
    description=(
        "Weekly class timetable of the CURRENT semester: weekday, clock time and room "
        "(field `sala`) for each discipline, already decoded. Use for 'what time is my class "
        "today' and 'where is my class'. Exam dates do not exist in the Unifor portal."
    )
)
def disciplines_schedule(agent=None) -> dict:
    return resultado_json(get_disciplines_hour(resolve_token(agent)))
