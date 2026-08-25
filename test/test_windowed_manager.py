from app.agent.windowed_summarizing_manager import WindowedSummarizingConversationManager


class FakeAgent:
    def __init__(self, n_mensagens):
        self.messages = [
            {"role": "user", "content": [{"text": str(i)}]} for i in range(n_mensagens)
        ]


def test_dispara_sumarizacao_acima_da_janela(monkeypatch):
    manager = WindowedSummarizingConversationManager(max_messages=10)
    chamadas = []
    monkeypatch.setattr(manager, "reduce_context", lambda agent, **kw: chamadas.append(agent))
    manager.apply_management(FakeAgent(11))
    assert len(chamadas) == 1


def test_nao_dispara_dentro_da_janela(monkeypatch):
    manager = WindowedSummarizingConversationManager(max_messages=10)
    chamadas = []
    monkeypatch.setattr(manager, "reduce_context", lambda agent, **kw: chamadas.append(agent))
    manager.apply_management(FakeAgent(10))
    assert chamadas == []
