"""Contexto do aluno semeado na sessao a partir do proprio JWT.

Personalizar a saudacao mandando o modelo chamar student_profile custava +2446
tokens por saudacao (medido); ler do JWT custa ~43 e nao gasta round-trip.
"""
import base64
import json
import time

import app.agent.session_registry as sr
from app.tools.token_provider import dados_do_token, token_expirado


def _jwt(sub="2", nome="Tatiana Carvalho Almeida", curso="Engenharia de Software", exp=None):
    if exp is None:
        exp = int(time.time()) + 3600
    payload = {"sub": sub, "nome": nome, "curso": curso, "exp": exp}
    bruto = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"cabecalho.{bruto}.assinatura"


def setup_function():
    sr.clear_sessions()


# --- leitura do token -----------------------------------------------------------

def test_le_nome_e_curso_do_jwt():
    dados = dados_do_token(_jwt())
    assert dados["nome"] == "Tatiana Carvalho Almeida"
    assert dados["curso"] == "Engenharia de Software"


def test_token_malformado_nao_explode():
    for ruim in (None, "", "sem-pontos", "a.nao-e-base64!!.c", "a.eyJhIjog.c"):
        assert dados_do_token(ruim) == {}


def test_detecta_token_expirado():
    assert token_expirado(_jwt(exp=int(time.time()) - 10)) is True
    assert token_expirado(_jwt()) is False


# --- contexto na sessao ---------------------------------------------------------

def test_contexto_do_aluno_entra_nas_mensagens():
    agent = sr.get_agent("s1", token=_jwt())
    texto = " ".join(b["text"] for m in agent.messages for b in m["content"] if "text" in b)
    assert "Tatiana Carvalho Almeida" in texto


def test_contexto_nao_entra_no_system_prompt():
    """No system prompt quebraria o cache compartilhado entre alunos (invariante 3)."""
    agent = sr.get_agent("s1", token=_jwt())
    assert "Tatiana" not in (agent.system_prompt or "")


def test_sessao_sem_token_nao_ganha_contexto():
    agent = sr.get_agent("s2")
    assert agent.messages == []


# --- expiracao do token ---------------------------------------------------------

def test_token_expirado_ainda_permite_saudar_pelo_nome():
    """Decodificar independe da expiracao: da para dizer 'Tatiana, sua sessao expirou'."""
    agent = sr.get_agent("s3", token=_jwt(exp=int(time.time()) - 10))
    texto = " ".join(b["text"] for m in agent.messages for b in m["content"] if "text" in b)
    assert "Tatiana" in texto


def test_relogin_do_mesmo_aluno_preserva_historico():
    velho = _jwt(exp=int(time.time()) - 10)
    agent = sr.get_agent("s4", token=velho)
    agent.messages.append({"role": "user", "content": [{"text": "minhas notas"}]})
    mesmo = sr.get_agent("s4", token=_jwt())  # relogin: mesmo sub, token novo
    assert mesmo is agent
    assert mesmo.state.get("token") != velho


def test_token_de_outro_aluno_reinicia_a_sessao():
    """Aparelho compartilhado: o aluno novo nao pode herdar historico nem nome do anterior."""
    agent = sr.get_agent("s5", token=_jwt(sub="2", nome="Tatiana Carvalho Almeida"))
    agent.messages.append({"role": "user", "content": [{"text": "segredo do aluno 2"}]})

    outro = sr.get_agent("s5", token=_jwt(sub="9", nome="Joao Pedro Souza"))
    texto = " ".join(b["text"] for m in outro.messages for b in m["content"] if "text" in b)
    assert outro is not agent
    assert "segredo do aluno 2" not in texto
    assert "Tatiana" not in texto
    assert "Joao Pedro Souza" in texto
