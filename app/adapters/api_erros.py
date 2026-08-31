"""
Leitura do envelope de erro unico da API academica.

A API responde erro sempre assim:

    {"erro": {"codigo": "DISCIPLINA_NAO_ENCONTRADA", "mensagem": "..."}, "detail": "..."}

Este modulo transforma a excecao do `requests` na mensagem que o agente deve ver,
com fallback para o texto do proprio erro HTTP quando a resposta nao tiver corpo
(timeout, conexao recusada, 502 do ALB).
"""
import requests


def codigo_de_erro(exc: Exception) -> str:
    """Codigo estavel do erro (ex.: 'DISCIPLINA_NAO_ENCONTRADA') ou '' se nao houver."""
    resposta = getattr(exc, "response", None)
    if resposta is None:
        return ""
    try:
        return (resposta.json().get("erro") or {}).get("codigo", "")
    except (ValueError, AttributeError):
        return ""


def mensagem_de_erro(exc: Exception) -> str:
    """Mensagem legivel do erro, preferindo a que a API mandou."""
    resposta = getattr(exc, "response", None)
    if resposta is not None:
        try:
            corpo = resposta.json()
        except (ValueError, AttributeError):
            corpo = None
        if isinstance(corpo, dict):
            erro = corpo.get("erro") or {}
            mensagem = erro.get("mensagem") or corpo.get("detail")
            if mensagem:
                codigo = erro.get("codigo")
                return f"{mensagem} [{codigo}]" if codigo else str(mensagem)
    return str(exc)


def eh_nao_encontrado(exc: Exception) -> bool:
    """True para 404, para o adapter devolver lista vazia em vez de falha."""
    resposta = getattr(exc, "response", None)
    return isinstance(exc, requests.exceptions.HTTPError) and resposta is not None and resposta.status_code == 404
