import os
from dotenv import load_dotenv
import requests

from app.adapters.api_erros import eh_nao_encontrado, mensagem_de_erro, mensagem_para_modelo
from app.services.academic_rules import analisar_disciplina
load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")


def get_student_performance(token: str) -> dict:
    """
    Obtém o desempenho do aluno utilizando o token Bearer para autenticação.
    Filtra as informações retornando apenas as notas, frequência, situação,
    risco de reprovação e o nome da disciplina.
    """
    url = f"{BASE_URL_API}aluno/desempenho"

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
            # o cadastro da disciplina vem aninhado em `disciplina`
            disciplina = item.get("disciplina") or {}
            info = {
                "disciplina": disciplina.get("nome", "Desconhecida"),
                "codigo_disciplina": disciplina.get("codDisciplina", "Desconhecido"),
                "nota_av1": item.get("nota_av1"),
                "nota_av2": item.get("nota_av2"),
                "nota_av3": item.get("nota_av3"),
                "frequencia": item.get("frequencia"),
                "situacao": item.get("situacao"),
                "numero_faltas": item.get("num_faltas"),
                "carga_horaria": disciplina.get("carga_horaria"),
                "risco_reprovacao": item.get("risco_reprovacao")
            }
            info.update(analisar_disciplina(
                info["nota_av1"], info["nota_av2"], info["nota_av3"], info["frequencia"]
            ))
            disciplinas_filtradas.append(info)

        return {
            "success": True,
            "message": "Successfully retrieved status for request",
            "result": disciplinas_filtradas
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve student performance: {mensagem_para_modelo(e)}",
            "result": []
        }


def get_student_performance_unique(token: str, code: str) -> dict:
    """
    Obtém o desempenho do aluno em uma disciplina específica utilizando seu código.

    Args:
        token (str): Token Bearer de autenticação do aluno.
        code (str): Código da disciplina (ex: 'S981').

    Returns:
        dict: Dicionário contendo o status da requisição e os dados da disciplina em uma lista.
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

        # Garante que o item lido é um dicionário antes de tentar extrair os dados.
        # Caso a API retorne uma lista de 1 elemento, ele pega o primeiro item.
        if isinstance(item, list) and len(item) > 0:
            item = item[0]
        elif not isinstance(item, dict):
            item = {}

        if not item:
            return {
                "success": True,
                "message": f"No data found for discipline {code}",
                "result": []
            }

        disciplina = item.get("disciplina") or {}
        info = {
            "disciplina": disciplina.get("nome", "Desconhecida"),
            "codigo": disciplina.get("codDisciplina", code),
            "nota_av1": item.get("nota_av1"),
            "nota_av2": item.get("nota_av2"),
            "nota_av3": item.get("nota_av3"),
            "frequencia": item.get("frequencia"),
            "situacao": item.get("situacao"),
            "numero_faltas": item.get("num_faltas"),
            "carga_horaria": disciplina.get("carga_horaria"),
            "risco_reprovacao": item.get("risco_reprovacao")
        }
        info.update(analisar_disciplina(
            info["nota_av1"], info["nota_av2"], info["nota_av3"], info["frequencia"]
        ))

        return {
            "success": True,
            "message": f"Successfully retrieved status for discipline {code}",
            "result": [info]
        }

    except requests.exceptions.RequestException as e:
        # disciplina que o aluno nao cursou nao e falha: e resposta vazia
        if eh_nao_encontrado(e):
            return {
                "success": True,
                "message": mensagem_de_erro(e),
                "result": []
            }
        return {
            "success": False,
            "message": f"Failed to retrieve student performance for {code}: {mensagem_para_modelo(e)}",
            "result": []
        }
