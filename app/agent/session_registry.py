"""Registry em memoria de agentes por sessao (um aluno = uma sessao isolada).

TTL por inatividade + limite de sessoes para nao vazar memoria. Persistencia
entre restarts fica para quando a infra AWS voltar (S3SessionManager).
"""
import os
import time

from strands import Agent

from app.agent.agent_factory import create_agent

SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "1800"))
MAX_SESSIONS = int(os.getenv("MAX_SESSIONS", "500"))

_sessions: dict[str, dict] = {}


def get_agent(session_id: str, token: str | None = None) -> Agent:
    now = time.time()
    _evict_expired(now)
    entry = _sessions.get(session_id)
    if entry is None:
        if len(_sessions) >= MAX_SESSIONS:
            oldest = min(_sessions, key=lambda sid: _sessions[sid]["last_access"])
            del _sessions[oldest]
        entry = {"agent": create_agent(token=token), "last_access": now}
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
