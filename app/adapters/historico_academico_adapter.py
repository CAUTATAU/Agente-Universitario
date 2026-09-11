import os
from dotenv import load_dotenv
import requests

from app.adapters.api_erros import mensagem_para_modelo
load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")

def get_student_history(token: str) -> dict:
    """
    Obtém o histórico acadêmico completo do aluno, organizado por semestres.
    """
    url = f"{BASE_URL_API}aluno/historico"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        
        historico_filtrado = []
        
        # Percorre cada semestre retornado na lista
        for semestre_data in data:
            # ds_periodo e o rotulo que o aluno usa ("2024.2"); semestre_letivo e o
            # codigo interno do UnifOR (242). Mandar so o codigo fazia o modelo nao
            # achar o semestre que o aluno pediu pelo nome.
            periodo = semestre_data.get("ds_periodo")
            semestre_num = semestre_data.get("semestre_letivo")
            disciplinas_semestre = []
            
            # Percorre as disciplinas dentro daquele semestre
            for item in semestre_data.get("disciplinas", []):
                disc_info = item.get("disciplina") or {}
                info = {
                    "disciplina": disc_info.get("nome", "Desconhecida"),
                    "codigo": disc_info.get("codDisciplina"),
                    "nota_av1": item.get("nota_av1"),
                    "nota_av2": item.get("nota_av2"),
                    "nota_av3": item.get("nota_av3"),
                    "media": item.get("media"),
                    "frequencia": item.get("frequencia"),
                    "situacao": item.get("situacao")
                }
                disciplinas_semestre.append(info)
                
            # Adiciona o semestre e suas respectivas disciplinas na lista final
            if disciplinas_semestre:
                historico_filtrado.append({
                    "periodo": periodo or str(semestre_num),
                    # o aluno costuma escrever "24.2"; vai pronto para casar
                    "periodo_curto": (periodo[2:] if periodo and len(periodo) == 6 else None),
                    "semestre": semestre_num,
                    "disciplinas": disciplinas_semestre
                })
            
        return {
            "success": True,
            "message": "Successfully retrieved student history",
            "result": historico_filtrado
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve student history: {mensagem_para_modelo(e)}",
            "result": []
        }
