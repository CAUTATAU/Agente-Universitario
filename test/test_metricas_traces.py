"""Calculos de scripts/metricas_traces.py sobre observacoes fictícias do Langfuse."""
import json

from scripts.metricas_traces import (
    checa_isolamento,
    conversas,
    percentil,
    resumo_latencia,
    taxa_acerto,
)


def _raiz(trace, sessao="s1", user="A", latencia=1.0, resposta="ok"):
    return {"traceId": trace, "isRootObservation": True, "type": "AGENT", "sessionId": sessao,
            "userId": user, "latency": latencia, "input": "[]",
            "output": json.dumps({"message": resposta, "finish_reason": "end_turn"})}


def _geracao(trace, nome):
    contexto = f"[contexto da sessão] Aluno: {nome} — Direito."
    return {"traceId": trace, "isRootObservation": False, "type": "GENERATION", "latency": 0.5,
            "input": json.dumps([{"role": "user", "content": json.dumps([{"text": contexto}])}]),
            "output": None}


def _conversa(trace, sessao, user, nome, texto=""):
    return {"trace_id": trace, "session_id": sessao, "user_id": user, "nome": nome,
            "latencia": 1.0, "tem_tool": False, "vazia": False, "texto_saida": texto.lower()}


def test_percentil_nearest_rank():
    valores = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    assert percentil(valores, 0.5) == 5
    assert percentil(valores, 0.95) == 10


def test_conversas_ignora_trace_sem_raiz_e_conta():
    obs = [_raiz("t1"), _geracao("t1", "Ana Souza"), _raiz("t2", user="B"), _geracao("t3", "X")]
    convs, sem_raiz = conversas(obs)
    assert len(convs) == 2
    assert sem_raiz == 1
    assert next(c for c in convs if c["trace_id"] == "t1")["nome"] == "Ana Souza"


def test_conversas_marca_resposta_vazia():
    convs, _ = conversas([_raiz("t1", resposta="  ")])
    assert convs[0]["vazia"] is True


def test_resumo_latencia_ignora_nula_vazia_e_separa_tool():
    obs = [_raiz("t1", latencia=1.0), _raiz("t2", latencia=None), _raiz("t3", latencia=3.0),
           _raiz("t4", latencia=20.0, resposta=""),
           {"traceId": "t3", "isRootObservation": False, "type": "TOOL", "latency": 0.2,
            "input": "{}", "output": "{}"}]
    convs, _ = conversas(obs)
    resumo = resumo_latencia(convs)
    assert resumo["geral"]["n"] == 2
    assert resumo["geral"]["max"] == 3.0
    assert resumo["com tool"]["p50"] == 3.0
    assert resumo["sem tool"]["n"] == 1


def test_isolamento_passa_com_alunos_separados():
    convs = [_conversa("t1", "s1", "A", "Ana Souza", "Olá, Ana"),
             _conversa("t2", "s2", "B", "Bruno Lima", "Olá, Bruno")]
    resultado = checa_isolamento(convs)
    assert resultado["passou"] is True
    assert (resultado["alunos"], resultado["sessoes"], resultado["conversas"]) == (2, 2, 2)


def test_isolamento_detecta_vazamento():
    convs = [_conversa("t1", "s1", "A", "Ana Souza", "notas de Bruno Lima"),
             _conversa("t2", "s2", "B", "Bruno Lima")]
    resultado = checa_isolamento(convs)
    assert resultado["passou"] is False
    assert resultado["vazamentos"] == [("t1", "B")]


def test_isolamento_detecta_sessao_com_dois_alunos():
    convs = [_conversa("t1", "s1", "A", "Ana Souza"), _conversa("t2", "s1", "B", "Bruno Lima")]
    resultado = checa_isolamento(convs)
    assert resultado["passou"] is False
    assert resultado["sessoes_com_mais_de_um_aluno"] == ["s1"]


def test_isolamento_detecta_aluno_com_dois_nomes():
    convs = [_conversa("t1", "s1", "A", "Ana Souza"), _conversa("t2", "s1", "A", "Bruno Lima")]
    assert checa_isolamento(convs)["alunos_com_mais_de_um_nome"] == ["A"]


def test_isolamento_ignora_conversa_sem_nome():
    convs = [_conversa("t1", "s1", "A", None), _conversa("t2", "s2", "B", "Bruno Lima")]
    assert checa_isolamento(convs)["passou"] is True


def test_taxa_exclui_nao_avaliavel_e_conta_parcial_como_erro():
    linhas = [{"veredito": v} for v in ("certo", "parcial", "errado", "nao_avaliavel")]
    resultado = taxa_acerto(linhas)
    assert (resultado["certo"], resultado["avaliaveis"]) == (1, 3)
    assert resultado["taxa"] == 1 / 3


def test_taxa_sem_avaliaveis_e_none():
    assert taxa_acerto([{"veredito": "nao_avaliavel"}])["taxa"] is None
