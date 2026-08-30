from strands.tools import tool

from app.adapters.mensalidades_adapter import get_bills, get_pending_bills
from app.tools.token_provider import resolve_token


@tool(
    name="student_bills",
    description=(
        "All tuition bills: reference month, due date, full/discount/final amount and payment "
        "status. Use for payment history or a specific month. For only what is still unpaid use "
        "student_pending_bills."
    )
)
def student_bills(agent=None) -> dict:
    return get_bills(resolve_token(agent))


@tool(
    name="student_pending_bills",
    description=(
        "Only the unpaid tuition bills, with due dates and amounts. Use for 'what do I owe', 'is "
        "anything overdue' or 'next payment'."
    )
)
def student_pending_bills(agent=None) -> dict:
    return get_pending_bills(resolve_token(agent))
