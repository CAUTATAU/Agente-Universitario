import os

import requests
from dotenv import load_dotenv

from app.adapters.api_erros import mensagem_de_erro

load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")


def get_current_grades(token: str) -> dict:
    """Notas parciais (AV1/AV2/AV3) do semestre em ANDAMENTO.

    Vem da tela "Notas". student_performance responde sobre o último período já
    fechado (o semestre passado) e não serve para "como estou nesse semestre".
    Avaliação ainda não lançada vem nula.
    """
    url = f"{BASE_URL_API}aluno/notas"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        disciplinas = []
        for item in response.json():
            disciplinas.append({
                "disciplina": item.get("nm_disciplina"),
                "codigo_disciplina": item.get("cd_disciplina"),
                "nota_av1": item.get("nota_av1"),
                "nota_av2": item.get("nota_av2"),
                "nota_av3": item.get("nota_av3"),
            })

        return {
            "success": True,
            "message": "Successfully retrieved current-semester grades",
            "result": disciplinas,
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve current grades: {mensagem_de_erro(e)}",
            "result": [],
        }
