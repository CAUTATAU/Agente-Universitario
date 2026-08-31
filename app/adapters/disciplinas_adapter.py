import os
from dotenv import load_dotenv
import requests

from app.adapters.api_erros import eh_nao_encontrado, mensagem_de_erro, mensagem_para_modelo
from app.services.academic_rules import decodificar_horarios
load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")


def get_disciplines(token: str) -> dict:
    """
    Obtém as disciplinas do aluno utilizando o token Bearer para autenticação.
    Filtra as informações retornando apenas o nome da disciplina, código da disciplina e nome do professor.
    """
    url = f"{BASE_URL_API}aluno/disciplinas"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        data = response.json()
        disciplinas_filtradas = []

        for item in data:
            info = {
                "codDisciplina": item.get("codDisciplina"),
                "nome": item.get("nome"),
                "professor": item.get("professor"),
                "horario": decodificar_horarios(item.get("horario")),
                "carga_horaria": item.get("carga_horaria"),
                "tipo_disciplina": item.get("tipo_disciplina"),
                "tipo_avaliacao": item.get("tipo_avaliacao")
            }
            disciplinas_filtradas.append(info)

        return {
            "success": True,
            "message": "Successfully retrieved disciplines for request",
            "result": disciplinas_filtradas
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve disciplines: {mensagem_para_modelo(e)}",
            "result": []
        }


def get_disciplines_unique(token: str, code: str) -> dict:
    """
    Obtém as informações de uma disciplina específica utilizando seu código e o token Bearer.

    A rota /aluno/disciplinas/{codigo} devolve um DesempenhoOutput: o cadastro da
    disciplina vem no campo aninhado `disciplina`, nao no topo do objeto.
    """
    url = f"{BASE_URL_API}aluno/disciplinas/{code}"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        item = response.json()
        if isinstance(item, list) and len(item) > 0:
            item = item[0]
        elif not isinstance(item, dict):
            item = {}

        disciplina = item.get("disciplina") or {}
        info = {
            "codDisciplina": disciplina.get("codDisciplina", code),
            "nome": disciplina.get("nome"),
            "professor": disciplina.get("professor"),
            "horario": decodificar_horarios(disciplina.get("horario")),
            "carga_horaria": disciplina.get("carga_horaria"),
            "tipo_disciplina": disciplina.get("tipo_disciplina"),
            "tipo_avaliacao": disciplina.get("tipo_avaliacao"),
            "data_prova_av1": disciplina.get("data_prova_av1"),
            "data_prova_av2": disciplina.get("data_prova_av2"),
            "data_prova_av3": disciplina.get("data_prova_av3")
        }

        return {
            "success": True,
            "message": "Successfully retrieved discipline for request",
            "result": info
        }

    except requests.exceptions.RequestException as e:
        # disciplina que o aluno nao cursou nao e falha: e resposta vazia
        if eh_nao_encontrado(e):
            return {
                "success": True,
                "message": mensagem_de_erro(e),
                "result": {}
            }
        return {
            "success": False,
            "message": f"Failed to retrieve discipline: {mensagem_para_modelo(e)}",
            "result": {}
        }
