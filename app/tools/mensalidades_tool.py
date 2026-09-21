from strands.tools import tool

from app.adapters.mensalidades_adapter import get_bills, get_pending_bills
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="student_bills",
    description=(
        "Tuition overview: precomputed totals (paid, open, overdue, bill count) plus every bill "
        "with reference month, due date, full/discount/final amount and payment status. Use for "
        "payment history, totals or a specific month. Totals come ready — do not add them up. "
        "For only what is still unpaid use student_pending_bills."
    )
)
def student_bills(agent=None) -> dict:
    return resultado_json(get_bills(resolve_token(agent)))


@tool(
    name="student_pending_bills",
    description=(
        "Only the unpaid tuition bills, with due dates and amounts. Use for 'what do I owe', 'is "
        "anything overdue' or 'next payment'."
    )
)
def student_pending_bills(agent=None) -> dict:
    return resultado_json(get_pending_bills(resolve_token(agent)))
