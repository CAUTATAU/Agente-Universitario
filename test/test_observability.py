"""Integracao com Langfuse.

O ponto central destes testes: observabilidade nunca pode derrubar o agente nem exigir
credenciais. CI e desenvolvimento local rodam sem Langfuse configurado.
"""
import pytest

import app.observability as obs


@pytest.fixture(autouse=True)
def cliente_limpo(monkeypatch):
    """Cada teste comeca sem cliente ativo e sem credenciais vazando do .env."""
    monkeypatch.setattr(obs, "_cliente", None)
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)


# --- deteccao de configuracao ---------------------------------------------------

def test_sem_credenciais_nao_ativa_tracing():
    assert obs.langfuse_configurado() is False
    assert obs.setup_langfuse() is None
    assert obs.cliente() is None


def test_apenas_uma_chave_nao_basta(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-x")
    assert obs.langfuse_configurado() is False


def test_duas_chaves_contam_como_configurado(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-x")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-x")
    assert obs.langfuse_configurado() is True


# --- falhas nao podem derrubar o agente -----------------------------------------

def test_credenciais_recusadas_deixam_tracing_inativo(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-x")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-x")

    class ClienteFalso:
        def auth_check(self):
            return False

    monkeypatch.setattr("langfuse.get_client", lambda: ClienteFalso())
    assert obs.setup_langfuse() is None


def test_erro_na_inicializacao_nao_propaga(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-x")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-x")

    def explode():
        raise RuntimeError("langfuse fora do ar")

    monkeypatch.setattr("langfuse.get_client", explode)
    assert obs.setup_langfuse() is None  # engoliu a excecao


def test_flush_sem_cliente_nao_levanta():
    obs.flush()


def test_flush_com_erro_nao_propaga(monkeypatch):
    class ClienteQuebrado:
        def flush(self):
            raise RuntimeError("falha de rede")

    monkeypatch.setattr(obs, "_cliente", ClienteQuebrado())
    obs.flush()


# --- contexto da conversa -------------------------------------------------------

def test_contexto_sem_cliente_executa_o_corpo():
    executou = []
    with obs.contexto_da_conversa("s1", user_id="2", tags=["haiku"]):
        executou.append(True)
    assert executou == [True]


def test_contexto_propaga_sessao_e_aluno(monkeypatch):
    from contextlib import contextmanager

    recebido = {}

    @contextmanager
    def fake_propagate(**kwargs):
        recebido.update(kwargs)
        yield

    monkeypatch.setattr(obs, "_cliente", object())
    monkeypatch.setattr("langfuse.propagate_attributes", fake_propagate)

    with obs.contexto_da_conversa("sessao-abc", user_id="2", tags=["sonnet"]):
        pass

    assert recebido["session_id"] == "sessao-abc"
    assert recebido["user_id"] == "2"
    assert recebido["tags"] == ["sonnet"]


def test_falha_ao_propagar_nao_impede_a_resposta(monkeypatch):
    def explode(**kwargs):
        raise RuntimeError("propagacao falhou")

    monkeypatch.setattr(obs, "_cliente", object())
    monkeypatch.setattr("langfuse.propagate_attributes", explode)

    executou = []
    with obs.contexto_da_conversa("s1"):
        executou.append(True)
    assert executou == [True]  # o aluno recebe resposta mesmo assim


# --- aplicacao sobe sem langfuse ------------------------------------------------

def test_app_sobe_e_responde_sem_langfuse():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:  # o with dispara o lifespan
        assert c.get("/").json() == {"status": "OK"}


# --- /chat propaga o contexto ---------------------------------------------------

def test_chat_propaga_sessao_aluno_e_modelo(monkeypatch):
    """O /chat deve entregar ao Langfuse a sessao, a matricula e o modelo escolhido."""
    from contextlib import contextmanager

    from fastapi.testclient import TestClient

    import app.main as main

    capturado = {}

    @contextmanager
    def fake_contexto(session_id, user_id=None, tags=None):
        capturado.update(session_id=session_id, user_id=user_id, tags=tags)
        yield

    class ResultadoFalso:
        class metrics:
            accumulated_usage = {"inputTokens": 10, "outputTokens": 2}

        def __str__(self):
            return "resposta"

    class AgenteFalso:
        model = type("m", (), {"config": {"model_id": "x"}})()
        messages = []

        class event_loop_metrics:
            accumulated_usage = {"inputTokens": 0, "outputTokens": 0}

        async def invoke_async(self, msg):
            return ResultadoFalso()

    monkeypatch.setattr(main, "contexto_da_conversa", fake_contexto)
    monkeypatch.setattr(main, "get_agent", lambda s, t: AgenteFalso())
    monkeypatch.setattr(main, "dados_do_token", lambda t: {"sub": "42"})

    with TestClient(main.app) as c:
        r = c.post("/chat", json={"message": "quais sao minhas notas?",
                                  "session_id": "sessao-9", "token": "tok"})

    assert r.status_code == 200
    assert capturado["session_id"] == "sessao-9"
    assert capturado["user_id"] == "42"
    assert capturado["tags"] == ["haiku"]  # pergunta factual vai para o modelo barato


def test_chat_marca_analise_como_sonnet(monkeypatch):
    from contextlib import contextmanager

    from fastapi.testclient import TestClient

    import app.main as main

    capturado = {}

    @contextmanager
    def fake_contexto(session_id, user_id=None, tags=None):
        capturado.update(tags=tags)
        yield

    class ResultadoFalso:
        class metrics:
            accumulated_usage = {"inputTokens": 10, "outputTokens": 2}

        def __str__(self):
            return "resposta"

    class AgenteFalso:
        model = type("m", (), {"config": {"model_id": "x"}})()
        messages = []

        class event_loop_metrics:
            accumulated_usage = {"inputTokens": 0, "outputTokens": 0}

        async def invoke_async(self, msg):
            return ResultadoFalso()

    monkeypatch.setattr(main, "contexto_da_conversa", fake_contexto)
    monkeypatch.setattr(main, "get_agent", lambda s, t: AgenteFalso())
    monkeypatch.setattr(main, "dados_do_token", lambda t: {})

    with TestClient(main.app) as c:
        c.post("/chat", json={"message": "analise meu desempenho no curso",
                              "session_id": "s", "token": "tok"})

    assert capturado["tags"] == ["sonnet"]
