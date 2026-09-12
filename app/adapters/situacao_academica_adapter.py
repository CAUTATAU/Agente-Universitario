import os
from dotenv import load_dotenv
import requests

from app.adapters.api_erros import mensagem_para_modelo
load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")

def get_student_academic_situation(token: str) -> dict:
    """
    Obtém a situação acadêmica do aluno utilizando o token Bearer para autenticação.
    Filtra as informações retornando apenas as horas de curso, nome da disciplina e código da disciplina.
    """
    url = f"{BASE_URL_API}aluno/situacao-academica"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        
        info = {
            "carga_horaria_obtida": data.get("carga_horaria_obrigatoria_obtida"),
            "carga_horaria_minima_exigida": data.get("carga_horaria_obrigatoria_exigida"),
            "carga_horaria_cursando": data.get("carga_horaria_cursando"),
            "progresso_pct": data.get("progresso_obrigatoria_pct"),
            # PMG: a media global do curso, do proprio portal. O adapter
            # descartava, entao o agente respondia que nao tinha o dado.
            "performance_media_global": data.get("performance_media_global"),
            "semestre_do_aluno": data.get("semestre_aluno"),
            "semestre_de_referencia": data.get("semestre_referencia"),
            "disciplinas_obrigatorias_total": data.get("disciplinas_obrigatorias_total"),
            "disciplinas_obrigatorias_aprovadas": data.get("disciplinas_obrigatorias_aprovadas"),
            "disciplinas_pendentes": data.get("disciplinas_pendentes"),
            "carga_horaria_optativa_obtida": data.get("carga_horaria_optativa_obtida"),
            # "unifor" = numeros oficiais do portal; "calculado" = estimativa da grade
            "fonte": data.get("fonte"),
            # nomes antigos, para nada que ja lia quebrar
            "carga_horaria_obrigatoria_obtida": data.get("carga_horaria_obrigatoria_obtida"),
            "carga_horaria_obrigatoria_exigida": data.get("carga_horaria_obrigatoria_exigida"),
            "progresso_obrigatoria_pct": data.get("progresso_obrigatoria_pct"),
            "carga_horaria_optativa_exigida": data.get("carga_horaria_optativa_exigida"),
            "progresso_optativa_pct": data.get("progresso_optativa_pct"),
        }
            
        return {
            "success": True,
            "message": "Successfully retrieved academic situation for request",
            "result": info
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve academic situation: {mensagem_para_modelo(e)}",
            "result": {}
        }
