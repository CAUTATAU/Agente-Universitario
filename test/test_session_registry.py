import time

import app.agent.session_registry as sr


def setup_function():
    sr.clear_sessions()


def test_sessoes_diferentes_tem_agentes_e_historicos_isolados():
    a1 = sr.get_agent("aluno-1")
    a2 = sr.get_agent("aluno-2")
    assert a1 is not a2
    a1.messages.append({"role": "user", "content": [{"text": "oi"}]})
    assert a2.messages == []


def test_mesma_sessao_reusa_o_agente_e_o_historico():
    a1 = sr.get_agent("aluno-1")
    a1.messages.append({"role": "user", "content": [{"text": "oi"}]})
    assert sr.get_agent("aluno-1") is a1


def test_sessao_expira_por_inatividade(monkeypatch):
    a1 = sr.get_agent("aluno-1")
    depois = time.time() + sr.SESSION_TTL_SECONDS + 1
    monkeypatch.setattr(sr.time, "time", lambda: depois)
    assert sr.get_agent("aluno-1") is not a1


def test_token_fica_no_state_da_sessao():
    a = sr.get_agent("aluno-3", token="tok-abc")
    assert a.state.get("token") == "tok-abc"
