import os
from dotenv import load_dotenv
import requests

from app.adapters.api_erros import mensagem_para_modelo
load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")

def get_exams_date(token: str) -> dict:
    """
    Obtém as datas de exames do aluno utilizando o token Bearer para autenticação.
    Filtra as informações retornando apenas as datas dos exames, nome da disciplina e tipo de exame.
    """
    url = f"{BASE_URL_API}aluno/calendario-avaliacoes"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        exames_filtrados = []
        
        for item in data:
            info = {
                "disciplina": item.get("disciplina"),
                "codigo_disciplina": item.get("codigo"),
                "tipo_exame": item.get("tipo_avaliacao"),
                "data_av1": item.get("data_prova_av1"),
                "data_av2": item.get("data_prova_av2"),
                "data_av3": item.get("data_prova_av3")
            }
            exames_filtrados.append(info)
            
        return {
            "success": True,
            "message": "Successfully retrieved exam dates for request",
            "result": exames_filtrados
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve exam dates: {mensagem_para_modelo(e)}",
            "result": []
        }