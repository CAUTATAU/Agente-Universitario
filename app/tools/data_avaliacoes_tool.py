from strands.tools import tool

from app.adapters.data_avaliacoes_adapter import get_exams_date
from app.tools.token_provider import resolve_token
from app.tools.tool_result import resultado_json


@tool(
    name="exam_dates",
    description=(
        "Datas de prova (AV1/AV2/AV3) do semestre corrente, ja ordenadas com as PROXIMAS "
        "primeiro (campo futura=true). Use para 'quando e minha prova', 'minhas proximas "
        "provas', 'quando e a AV2'. Prova sem data marcada vem com data nula. Para o horario "
        "de aula da semana use disciplines_schedule."
    )
)
def exam_dates(agent=None) -> dict:
    return resultado_json(get_exams_date(resolve_token(agent)))
