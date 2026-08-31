"""Resolve o token do aluno sem expo-lo no schema das tools.

Provisorio ate a SEG-03 (Sprint 3): sessao (agent.state) com fallback em env.
"""
import base64
import json
import os
import time


def resolve_token(agent=None):
    if agent is not None:
        token = agent.state.get("token")
        if token:
            return token
    return os.getenv("STUDENT_TOKEN")


def dados_do_token(token: str | None) -> dict:
    """Le o payload do JWT (sub, nome, curso, exp) sem chamar a API.

    A assinatura NAO e verificada: isto serve so para personalizar a conversa, nunca
    para autorizar. Quem apresentar um token forjado sera chamado pelo nome que
    inventou, mas a API recusa qualquer consulta de dados. Decodificar funciona com
    token expirado (e base64, nao criptografia), o que e proposital: da para dizer
    "Tatiana, sua sessao expirou" em vez de um erro anonimo.

    Devolve {} para token ausente ou malformado.
    """
    if not token:
        return {}
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        dados = json.loads(base64.urlsafe_b64decode(payload))
    except (IndexError, ValueError, TypeError):
        return {}
    if not isinstance(dados, dict):
        return {}
    return dados


def token_expirado(token: str | None) -> bool:
    """True se o `exp` do JWT ja passou. Token sem `exp` legivel conta como nao expirado."""
    exp = dados_do_token(token).get("exp")
    return isinstance(exp, (int, float)) and exp < time.time()
