from strands.tools import tool
from app.adapters.mensalidades_adapter import get_bills, get_pending_bills

@tool(
    name="student_bills",
    description="Use this tool to get the student's bills. Input should be the student's authentication token."
)
def student_bills(token: str) -> dict:
    return get_bills(token)

@tool(
    name="student_pending_bills",
    description="Use this tool to get the student's pending bills. Input should be the student's authentication token."
)
def student_pending_bills(token: str) -> dict:
    return get_pending_bills(token)