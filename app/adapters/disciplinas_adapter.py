import os
from dotenv import load_dotenv
import requests

from app.services.academic_rules import decodificar_horarios
load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://52.90.225.159:8000/")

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
        response = requests.get(url, headers=headers)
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
            "message": f"Failed to retrieve disciplines: {str(e)}",
            "result": []
        }
    
def get_disciplines_unique(token: str, code: str) -> dict:
    """
    Obtém as informações de uma disciplina específica utilizando seu código e o token Bearer para autenticação.
    Filtra as informações retornando apenas o nome da disciplina, código da disciplina e nome do professor.
    """
    url = f"{BASE_URL_API}aluno/disciplinas/{code}"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        item = response.json()
        info = {
            "codDisciplina": item.get("codDisciplina"),
            "nome": item.get("nome"),
            "professor": item.get("professor"),
            "horario": decodificar_horarios(item.get("horario")),
            "carga_horaria": item.get("carga_horaria"),
            "tipo_disciplina": item.get("tipo_disciplina"),
            "tipo_avaliacao": item.get("tipo_avaliacao")
        }
            
        return {
            "success": True,
            "message": "Successfully retrieved discipline for request",
            "result": info
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve discipline: {str(e)}",
            "result": {}
        }