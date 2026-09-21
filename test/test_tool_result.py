"""Formato do retorno das tools.

O Strands so respeita os content blocks quando a tool devolve o ToolResult completo
(decorator.py:506); qualquer outro dict vira `str(result)` - o repr do Python, que o
Langfuse mostra como texto corrido e o modelo le pior que JSON.
"""
import json

from app.tools.tool_result import resultado_json

RESPOSTA_ADAPTER = {
    "success": True,
    "message": "Successfully retrieved disciplines' schedules for request",
    "result": [
        {"disciplina": "PROJETO DE TECN INTERCURSOS", "codDisciplina": "T138",
         "dia_semana": "segunda", "hora_inicio": "19:00", "hora_fim": "20:40", "sala": "D82"},
        {"disciplina": "PROJETO FINAL INTEGRADOR II", "codDisciplina": "T336",
         "dia_semana": "segunda", "hora_inicio": "21:00", "hora_fim": "22:40", "sala": "I16"},
    ],
}


def test_devolve_o_formato_completo_do_strands():
    r = resultado_json(RESPOSTA_ADAPTER)
    assert set(r) == {"status", "content"}
    assert r["status"] == "success"


def test_conteudo_vai_como_json_estruturado_nao_texto():
    r = resultado_json(RESPOSTA_ADAPTER)
    bloco = r["content"][0]
    assert "json" in bloco and "text" not in bloco
    # lista preservada como lista - e o que faz o Langfuse indexar por posicao
    assert isinstance(bloco["json"]["result"], list)
    assert bloco["json"]["result"][1]["sala"] == "I16"


def test_e_serializavel_em_json_de_verdade():
    """O repr do Python ('True', aspas simples) nao e JSON; isto tem de ser."""
    bloco = resultado_json(RESPOSTA_ADAPTER)["content"][0]["json"]
    texto = json.dumps(bloco)
    assert "'" not in texto.replace("disciplines'", "")  # sem aspas simples de repr
    assert "True" not in texto and "true" in texto


def test_falha_do_adapter_vira_status_de_erro():
    """success=False precisa chegar ao modelo como erro, nao como dado valido."""
    r = resultado_json({"success": False, "message": "Sessao expirada", "result": []})
    assert r["status"] == "error"


def test_status_pode_ser_forcado():
    assert resultado_json({"success": False}, sucesso=True)["status"] == "success"


def test_dado_sem_campo_success_assume_sucesso():
    assert resultado_json({"nome": "Tatiana"})["status"] == "success"


def test_tools_devolvem_o_formato_novo(monkeypatch):
    """Ponta a ponta: a tool registrada entrega content blocks, nao string."""
    import app.tools.horario_disciplinas_tool as t

    monkeypatch.setattr(t, "get_disciplines_hour", lambda tok: RESPOSTA_ADAPTER)
    monkeypatch.setattr(t, "resolve_token", lambda agent: "tok")

    r = t.disciplines_schedule.__wrapped__()
    assert r["content"][0]["json"]["result"][0]["codDisciplina"] == "T138"
