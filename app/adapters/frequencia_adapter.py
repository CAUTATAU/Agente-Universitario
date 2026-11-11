import os

import requests
from dotenv import load_dotenv

from app.adapters.api_erros import mensagem_de_erro
from app.adapters.disciplinas_adapter import get_disciplines
from app.services.academic_rules import faltas_restantes, limite_faltas

load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")

_MESES = {
    1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril", 5: "maio", 6: "junho",
    7: "julho", 8: "agosto", 9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro",
}


def get_student_attendance(token: str) -> dict:
    """Faltas e presenças por disciplina no semestre CORRENTE.

    Este é o único dado do semestre em andamento: notas só entram no histórico
    quando o período fecha, então `get_student_performance` responde sobre o
    semestre anterior. A API já soma as turmas de cada disciplina (uma
    disciplina com dois encontros semanais tem duas turmas no UnifOR).

    A carga horaria nao vem nesta rota: sai de /aluno/disciplinas, para o limite de
    faltas ser calculado aqui e nao pelo modelo (que errava a unidade: faltas sao
    horas-aula, nao dias de aula). Se essa segunda consulta falhar, os campos vem nulos.
    """
    url = f"{BASE_URL_API}aluno/frequencia"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        lista = get_disciplines(token)
        carga_por_codigo = {d.get("codDisciplina"): d.get("carga_horaria")
                            for d in lista["result"]} if lista["success"] else {}

        disciplinas = []
        for item in response.json():
            meses = [
                {
                    "mes": _MESES.get(mes.get("nr_mes"), mes.get("nr_mes")),
                    "faltas": mes.get("nr_faltas"),
                    "presencas": mes.get("nr_presencas"),
                }
                for mes in item.get("meses") or []
                if mes.get("mes_disponivel")
            ]
            frequencia = item.get("pc_frequencia")
            carga = carga_por_codigo.get(item.get("cd_disciplina"))
            disciplinas.append({
                "disciplina": item.get("nm_disciplina"),
                "codigo_disciplina": item.get("cd_disciplina"),
                "total_faltas": item.get("nr_faltas"),
                "total_presencas": item.get("nr_presencas"),
                "percentual_frequencia": frequencia,
                "abaixo_do_minimo": frequencia is not None and frequencia < 75,
                "carga_horaria": carga,
                "limite_faltas": limite_faltas(carga),
                "faltas_restantes": faltas_restantes(carga, item.get("nr_faltas")),
                "meses": meses,
            })

        return {
            "success": True,
            "message": "Successfully retrieved attendance for request",
            "result": disciplinas,
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve attendance: {mensagem_de_erro(e)}",
            "result": [],
        }
