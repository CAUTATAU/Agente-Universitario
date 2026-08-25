"""Resolve o token do aluno sem expo-lo no schema das tools.

Provisorio ate a SEG-03 (Sprint 3): sessao (agent.state) com fallback em env.
"""
import os


def resolve_token(agent=None):
    if agent is not None:
        token = agent.state.get("token")
        if token:
            return token
    return os.getenv("STUDENT_TOKEN")
