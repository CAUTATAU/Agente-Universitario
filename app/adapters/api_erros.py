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


def mensagem_para_modelo(exc: Exception) -> str:
    """Traduz falhas conhecidas na orientacao que o modelo deve seguir.

    Sem isso toda falha vira a mesma frase generica e o modelo responde "problema
    temporario, tente de novo" ate para sessao expirada, o que faz o aluno repetir
    uma acao que nunca vai funcionar. Timeout e ConnectionError ja sao subclasses de
    RequestException (os except existentes as capturam) - aqui cada uma ganha o
    significado certo. O sufixo [CODIGO] fica na mensagem de proposito: e o gancho
    estavel para o log e para os testes.
    """
    if isinstance(exc, requests.exceptions.Timeout):
        return ("Tempo limite excedido ao consultar o sistema academico; "
                "peca para o aluno tentar de novo em instantes. [TEMPO_EXCEDIDO]")
    if isinstance(exc, requests.exceptions.ConnectionError):
        return ("Sistema academico indisponivel no momento; "
                "avise o aluno e peca para tentar mais tarde. [API_INDISPONIVEL]")

    resposta = getattr(exc, "response", None)
    if resposta is not None:
        status = resposta.status_code
        if codigo_de_erro(exc) == "TOKEN_INVALIDO" or status == 401:
            return ("Sessao expirada: o aluno precisa fazer login novamente. "
                    "Nao diga que e problema temporario. [TOKEN_INVALIDO]")
        if status == 403:
            return "Requisicao sem autenticacao valida. [NAO_AUTENTICADO]"
        if status == 404:
            return mensagem_de_erro(exc)  # a API ja diz o que nao foi encontrado
        if status == 422:
            return f"Parametro invalido: {mensagem_de_erro(exc)} [DADOS_INVALIDOS]"
        if status >= 500:
            return ("Erro interno no sistema academico; "
                    "avise o aluno e peca para tentar mais tarde. [ERRO_INTERNO]")

    return mensagem_de_erro(exc)
