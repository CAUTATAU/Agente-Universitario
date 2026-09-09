import os
from dotenv import load_dotenv
import requests

from app.adapters.api_erros import mensagem_para_modelo

from app.services.academic_rules import decodificar_horarios
load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")

def get_disciplines_hour(token: str) -> dict:
    """
    Obtém os horários das disciplinas do aluno utilizando o token Bearer para autenticação.
    Filtra as informações retornando apenas o nome da disciplina, código da disciplina e horário.
    """
    url = f"{BASE_URL_API}aluno/horarios"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        horarios_filtrados = []
        
        for item in data:
            info = {
                "disciplina": item.get("nm_disciplina") or item.get("disciplina"),
                "codDisciplina": item.get("cd_disciplina") or item.get("codigo"),
                "horario": decodificar_horarios(item.get("horario")),
                "dia_semana": item.get("dia_semana"),
                "hora_inicio": item.get("hr_inicio"),
                "hora_fim": item.get("hr_fim"),
                "sala": item.get("cd_sala"),
                "turma": item.get("nr_turma"),
                "sem_horario_fixo": item.get("sem_horario_fixo", False),
            }
            horarios_filtrados.append(info)
            
        return {
            "success": True,
            "message": "Successfully retrieved disciplines' schedules for request",
            "result": horarios_filtrados
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve disciplines' schedules: {mensagem_para_modelo(e)}",
            "result": []
        }