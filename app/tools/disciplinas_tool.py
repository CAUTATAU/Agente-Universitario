from strands.tools import tool
from app.adapters.disciplinas_adapter import get_disciplines, get_disciplines_unique

@tool(
    name="student_disciplines",
    description="Use this tool to get the student's disciplines. Input should be the student's authentication token."
)
def student_disciplines(token: str) -> dict:
    return get_disciplines(token)


@tool(
    name="student_disciplines_unique",
    description="Use this tool to get the information of a specific discipline for the student. Input should be the student's authentication token and the discipline code."
)
def student_disciplines_unique(code: str, token: str) -> dict:
    return get_disciplines_unique(token, code)