from app.agent.model_router import wants_complex_model


def test_consulta_factual_vai_para_o_modelo_simples():
    assert wants_complex_model("quais sao minhas notas de estrutura de dados?") is False


def test_pedido_de_analise_vai_para_o_modelo_complexo():
    assert wants_complex_model("analise meu desempenho e diga onde posso melhorar") is True


def test_mensagem_longa_vai_para_o_modelo_complexo():
    assert wants_complex_model("a" * 401) is True


def test_router_desligado_forca_modelo_complexo(monkeypatch):
    monkeypatch.setenv("ROUTER_ENABLED", "false")
    assert wants_complex_model("quais sao minhas notas?") is True
