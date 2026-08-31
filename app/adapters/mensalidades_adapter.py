import os
from dotenv import load_dotenv
import requests

from app.adapters.api_erros import mensagem_para_modelo
load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")

def get_bills(token: str) -> dict:
    """
    Obtém as mensalidades do aluno utilizando o token Bearer para autenticação.
    Filtra as informações retornando apenas o valor da mensalidade, data de vencimento e status de pagamento.
    """
    url = f"{BASE_URL_API}financeiro/mensalidades"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        mensalidades_filtradas = []
        
        for item in data:
            info = {
                "mes_referencia": item.get("mes_referencia"),
                "valor_integral": item.get("valor_integral"),
                "valor_desconto": item.get("valor_desconto"),
                "valor_final": item.get("valor_final"),
                #"data_vencimento": item.get("data_vencimento"),
                "status_pagamento": item.get("status_pagamento")
            }
            mensalidades_filtradas.append(info)
            
        return {
            "success": True,
            "message": "Successfully retrieved bills for request",
            "result": mensalidades_filtradas
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve bills: {mensagem_para_modelo(e)}",
            "result": []
        }
    

def get_pending_bills(token: str) -> dict:
    """
    Obtém as mensalidades pendentes do aluno utilizando o token Bearer para autenticação.
    Filtra as informações retornando apenas o valor da mensalidade, data de vencimento e status de pagamento.
    """
    url = f"{BASE_URL_API}financeiro/mensalidades/pendentes"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        mensalidades_filtradas = []
        
        for item in data:
            info = {
                "mes_referencia": item.get("mes_referencia"),
                "valor_integral": item.get("valor_integral"),
                "valor_desconto": item.get("valor_desconto"),
                "valor_final": item.get("valor_final"),
                #"data_vencimento": item.get("data_vencimento"),
                "status_pagamento": item.get("status_pagamento")
            }
            mensalidades_filtradas.append(info)
            
        return {
            "success": True,
            "message": "Successfully retrieved pending bills for request",
            "result": mensalidades_filtradas
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve pending bills: {mensagem_para_modelo(e)}",
            "result": []
        }