from strands.tools import tool

from app.adapters.horario_disciplinas_adapter import get_disciplines_hour
from app.tools.token_provider import resolve_token


@tool(
    name="disciplines_schedule",
    description="Get the student's weekly class schedule."
)
def disciplines_schedule(agent=None) -> dict:
    return get_disciplines_hour(resolve_token(agent))
