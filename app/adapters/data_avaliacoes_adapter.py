import os

import requests
from dotenv import load_dotenv

from app.adapters.api_erros import mensagem_de_erro
from app.services import academic_rules as regras

load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")

_MESES = {
    1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril", 5: "maio", 6: "junho",
    7: "julho", 8: "agosto", 9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro",
}


def _por_extenso(iso: str | None) -> str | None:
    """'2026-12-08' -> '8 de dezembro de 2026'."""
    if not iso:
        return None
    try:
        ano, mes, dia = (int(x) for x in iso.split("-"))
        return f"{dia} de {_MESES.get(mes, mes)} de {ano}"
    except (ValueError, AttributeError):
        return iso


def get_exams_date(token: str) -> dict:
    """Datas de prova do semestre corrente, já ordenadas (próximas primeiro).

    A API devolve uma prova por item (AV1/AV2/AV3 com sequência), com `futura`
    marcando as que ainda vão acontecer e `data_prova` nula para as sem data.
    """
    url = f"{BASE_URL_API}aluno/calendario-avaliacoes"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        hoje = regras.hoje_em_fortaleza()
        provas = []
        for item in response.json():
            provas.append({
                "disciplina": item.get("nm_disciplina") or item.get("disciplina"),
                "codigo_disciplina": item.get("cd_disciplina") or item.get("codigo"),
                "prova": item.get("tipo_prova"),
                "sequencia": item.get("nr_sequencia"),
                "data": _por_extenso(item.get("data_prova")),
                "quando": regras.quando(item.get("data_prova"), hoje),
                "futura": item.get("futura", False),
                "situacao": item.get("situacao"),
            })

        futuras = [p for p in provas if p["futura"]]
        return {
            "success": True,
            "message": ("Provas futuras encontradas" if futuras
                        else "Nenhuma prova futura com data marcada"),
            "result": provas,
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve exam dates: {mensagem_de_erro(e)}",
            "result": [],
        }
