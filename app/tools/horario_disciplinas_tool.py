from strands.tools import tool
from app.adapters.horario_disciplinas_adapter import get_disciplines_hour

@tool(
    name="disciplines_schedule",
    description="Use this tool to get the student's disciplines schedule. Input should be the student's authentication token."
)
def disciplines_schedule(token: str) -> dict:
    return get_disciplines_hour(token)