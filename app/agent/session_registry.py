"""Registry em memoria de agentes por sessao (um aluno = uma sessao isolada).

TTL por inatividade + limite de sessoes para nao vazar memoria. Persistencia
entre restarts fica para quando a infra AWS voltar (S3SessionManager).
"""
import os
import time

from strands import Agent

from app.agent.agent_factory import create_agent
from app.tools.token_provider import dados_do_token

SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "1800"))
MAX_SESSIONS = int(os.getenv("MAX_SESSIONS", "500"))

_sessions: dict[str, dict] = {}


def _contexto_do_aluno(token: str | None) -> list[dict]:
    """Semeia a conversa com nome e curso, lidos do proprio JWT.

    Fica nas MENSAGENS, nunca no system prompt: o cachePoint cobre system + tools, e
    um prefixo diferente por aluno acabaria com o reaproveitamento de cache entre
    sessoes. Custa ~43 tokens contra ~2400 de mandar o modelo chamar student_profile
    a cada saudacao (medido em docs/metrics/README.md).
    """
    dados = dados_do_token(token)
    nome = dados.get("nome")
    if not nome:
        return []
    curso = dados.get("curso")
    descricao = f"{nome} — {curso}" if curso else nome
    return [
        {"role": "user", "content": [{"text": f"[contexto da sessão] Aluno: {descricao}."}]},
        {"role": "assistant", "content": [{"text": "Contexto recebido."}]},
    ]


def _cria_entrada(token: str | None, now: float) -> dict:
    agent = create_agent(token=token)
    agent.messages.extend(_contexto_do_aluno(token))
    return {"agent": agent, "last_access": now, "sub": dados_do_token(token).get("sub")}


def get_agent(session_id: str, token: str | None = None) -> Agent:
    now = time.time()
    _evict_expired(now)
    entry = _sessions.get(session_id)

    # Token de outro aluno na mesma sessao: comeca do zero, senao o novo aluno herdaria
    # o historico (e o nome) do anterior. Acontece em aparelho compartilhado ou se o
    # session_id for reaproveitado.
    if entry is not None and token:
        sub_novo = dados_do_token(token).get("sub")
        if sub_novo and entry.get("sub") and sub_novo != entry["sub"]:
            entry = None

    if entry is None:
        if len(_sessions) >= MAX_SESSIONS:
            oldest = min(_sessions, key=lambda sid: _sessions[sid]["last_access"])
            del _sessions[oldest]
        entry = _cria_entrada(token, now)
        _sessions[session_id] = entry

    entry["last_access"] = now
    if token:
        entry["agent"].state.set("token", token)
    return entry["agent"]


def _evict_expired(now: float) -> None:
    for sid in [s for s, e in _sessions.items() if now - e["last_access"] > SESSION_TTL_SECONDS]:
        del _sessions[sid]


def clear_sessions() -> None:
    _sessions.clear()
