from strands.tools import tool

from app.adapters.mensalidades_adapter import get_bills, get_pending_bills
from app.tools.token_provider import resolve_token


@tool(
    name="student_bills",
    description="Get all the student's tuition bills."
)
def student_bills(agent=None) -> dict:
    return get_bills(resolve_token(agent))


@tool(
    name="student_pending_bills",
    description="Get the student's pending (unpaid) tuition bills."
)
def student_pending_bills(agent=None) -> dict:
    return get_pending_bills(resolve_token(agent))
