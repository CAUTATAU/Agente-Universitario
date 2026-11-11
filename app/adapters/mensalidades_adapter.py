import os

import requests
from dotenv import load_dotenv

from app.adapters.api_erros import mensagem_para_modelo
from app.services import academic_rules as regras

load_dotenv()

BASE_URL_API = os.getenv("BASE_URL_API", "http://agente-academico-alb-1773861184.us-east-1.elb.amazonaws.com/")


def _filtra_mensalidade(item: dict) -> dict:
    """Campos que interessam ao aluno. `id` e `fk_matricula_aluno` são ruído para o modelo.

    `quando` e `vencida` saem prontos: o modelo dizia "já venceu" para vencimento futuro.
    """
    hoje = regras.hoje_em_fortaleza()
    return {
        "mes_referencia": item.get("mes_referencia"),
        "valor_integral": item.get("valor_integral"),
        "valor_desconto": item.get("valor_desconto"),
        "valor_final": item.get("valor_final"),
        "data_vencimento": item.get("data_vencimento"),
        "status_pagamento": item.get("status_pagamento"),
        "quando": regras.quando(item.get("data_vencimento"), hoje),
        "vencida": regras.vencida(item.get("data_vencimento"), item.get("status_pagamento"), hoje),
    }


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def get_bills(token: str) -> dict:
    """
    Obtém o panorama financeiro do aluno a partir de `financeiro/resumo`.

    Usa o resumo em vez da lista crua porque a API já devolve os totais somados
    (pago, aberto, atrasado) — cálculo é responsabilidade do código, não do modelo.
    """
    url = f"{BASE_URL_API}financeiro/resumo"

    try:
        response = requests.get(url, headers=_headers(token), timeout=30)
        response.raise_for_status()

        data = response.json() or {}
        resumo = {
            "total_pago": data.get("total_pago"),
            "total_aberto": data.get("total_aberto"),
            "total_atrasado": data.get("total_atrasado"),
            "qtd_mensalidades": data.get("qtd_mensalidades"),
            "mensalidades": [_filtra_mensalidade(m) for m in data.get("mensalidades") or []],
        }

        return {
            "success": True,
            "message": "Successfully retrieved bills for request",
            "result": resumo,
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve bills: {mensagem_para_modelo(e)}",
            "result": {},
        }


def get_pending_bills(token: str) -> dict:
    """
    Obtém apenas as mensalidades em aberto ou atrasadas, com data de vencimento.
    """
    url = f"{BASE_URL_API}financeiro/mensalidades/pendentes"

    try:
        response = requests.get(url, headers=_headers(token), timeout=30)
        response.raise_for_status()

        mensalidades = [_filtra_mensalidade(item) for item in response.json() or []]

        return {
            "success": True,
            "message": "Successfully retrieved pending bills for request",
            "result": mensalidades,
        }

    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "message": f"Failed to retrieve pending bills: {mensagem_para_modelo(e)}",
            "result": [],
        }
