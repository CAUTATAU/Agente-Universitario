import os

import requests
from dotenv import load_dotenv

from app.adapters.api_erros import mensagem_para_modelo

load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")


def get_student_profile(token: str) -> dict:
    """
    Obtém o perfil do aluno (nome, curso, semestre atual e status da matrícula).

    A API devolve também CPF e matrícula; ambos são deliberadamente descartados aqui.
    O modelo não precisa deles para responder nada, e o que não chega ao contexto
    não corre o risco de ser ecoado numa resposta.
    """
    url = f"{BASE_URL_API}aluno/perfil"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        data = response.json() or {}
        info = {
            "nome": data.get("nome"),
            "curso": data.get("curso"),
            "semestre_atual": data.get("semestre_atual"),
            "status_aluno": data.get("status_aluno"),
        }

        return {
            "success": True,
            "message": "Successfully retrieved student profile",
            "result": info,
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve student profile: {mensagem_para_modelo(e)}",
            "result": {},
        }
