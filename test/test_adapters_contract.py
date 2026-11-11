"""Testes de contrato dos adapters contra o schema v2 da api-Universidade.

Antes destes testes nao havia cobertura de adapter alguma: mudanca de shape da API
falhava em silencio (campos viravam None e o modelo respondia sem os dados).

As fixtures reproduzem os schemas literais do contrato v2 (app/schemas/schemas.py na
branch feat/contrato-academico-v2 do repo da API).
"""
import requests

import app.adapters.desempenho_adapter as da
import app.adapters.disciplinas_adapter as dis

# DesempenhoOutput: o cadastro da disciplina vem ANINHADO em `disciplina`
DESEMPENHO_ITEM = {
    "disciplina": {
        "codDisciplina": "T182",
        "nome": "Compiladores",
        "professor": "Prof. Fernanda Martins",
        "horario": "T2EF",
        "data_prova_av1": "2026-03-16",
        "data_prova_av2": "2026-05-19",
        "data_prova_av3": "2026-06-22",
        "carga_horaria": 96,
        "tipo_disciplina": "Obrigatória",
        "tipo_avaliacao": "AV1/AV2/AV3",
    },
    "nota_av1": 8.7,
    "nota_av2": 7.6,
    "nota_av3": 9.3,
    "frequencia": 65.18,
    "num_faltas": 25,
    "semestre_letivo": 20261,
    "situacao": "REPROVADO",
    "risco_reprovacao": "Alto",
}

# DisciplinaOutput: em /aluno/disciplinas os campos vem no TOPO
DISCIPLINA_ITEM = {
    "codDisciplina": "T182",
    "nome": "Compiladores",
    "professor": "Prof. Fernanda Martins",
    "horario": "T2EF",
    "data_prova_av1": "2026-03-16",
    "data_prova_av2": "2026-05-19",
    "data_prova_av3": "2026-06-22",
    "carga_horaria": 96,
    "tipo_disciplina": "Obrigatória",
    "tipo_avaliacao": "AV1/AV2/AV3",
}

ERRO_V2 = {
    "erro": {
        "codigo": "DISCIPLINA_NAO_ENCONTRADA",
        "mensagem": "Disciplina T999 nao encontrada para este aluno",
    },
    "detail": "Disciplina T999 nao encontrada para este aluno",
}
ERRO_LEGADO = {"detail": "Token inválido ou expirado"}


class FakeResponse:
    """Resposta minima do requests, com raise_for_status fiel ao real."""

    def __init__(self, json_data, status=200):
        self._json = json_data
        self.status_code = status

    def json(self):
        return self._json

    def raise_for_status(self):
        if self.status_code >= 400:
            erro = requests.exceptions.HTTPError(f"{self.status_code} Client Error")
            erro.response = self
            raise erro


def _responde(modulo, monkeypatch, json_data, status=200):
    monkeypatch.setattr(modulo.requests, "get", lambda *a, **k: FakeResponse(json_data, status))


# --- bug 1: carga_horaria vinha do nivel errado ---------------------------------

def test_carga_horaria_vem_do_objeto_aninhado(monkeypatch):
    _responde(da, monkeypatch, [DESEMPENHO_ITEM])
    r = da.get_student_performance("tok")
    assert r["result"][0]["carga_horaria"] == 96


def test_desempenho_preserva_campos_calculados(monkeypatch):
    _responde(da, monkeypatch, [DESEMPENHO_ITEM])
    info = da.get_student_performance("tok")["result"][0]
    assert info["situacao_calculada"] == "Reprovado por falta"
    assert info["media_parcial"] == 8.15
    assert info["numero_faltas"] == 25


# --- bug 2: /aluno/disciplinas/{codigo} devolve DesempenhoOutput ----------------

def test_disciplina_unica_le_cadastro_aninhado(monkeypatch):
    _responde(dis, monkeypatch, DESEMPENHO_ITEM)
    info = dis.get_disciplines_unique("tok", "T182")["result"]
    assert info["nome"] == "Compiladores"
    assert info["professor"] == "Prof. Fernanda Martins"
    assert info["carga_horaria"] == 96


def test_disciplina_unica_decodifica_horario(monkeypatch):
    _responde(dis, monkeypatch, DESEMPENHO_ITEM)
    info = dis.get_disciplines_unique("tok", "T182")["result"]
    assert info["horario"] == "segunda 17:20-19:00"


def test_lista_de_disciplinas_le_campos_no_topo(monkeypatch):
    _responde(dis, monkeypatch, [DISCIPLINA_ITEM])
    info = dis.get_disciplines("tok")["result"][0]
    assert info["nome"] == "Compiladores"
    assert info["codDisciplina"] == "T182"
    assert info["horario"] == "segunda 17:20-19:00"


# --- 404 e resposta vazia, nao falha -------------------------------------------

def test_404_em_desempenho_unique_vira_resposta_vazia(monkeypatch):
    _responde(da, monkeypatch, ERRO_V2, 404)
    r = da.get_student_performance_unique("tok", "T999")
    assert r["success"] is True
    assert r["result"] == []


def test_404_em_disciplina_unique_vira_resposta_vazia(monkeypatch):
    _responde(dis, monkeypatch, ERRO_V2, 404)
    r = dis.get_disciplines_unique("tok", "T999")
    assert r["success"] is True
    assert r["result"] == {}


def test_mensagem_de_404_traz_codigo_da_api(monkeypatch):
    _responde(da, monkeypatch, ERRO_V2, 404)
    r = da.get_student_performance_unique("tok", "T999")
    assert "DISCIPLINA_NAO_ENCONTRADA" in r["message"]


# --- compatibilidade com o formato de erro antigo (producao hoje) ---------------

def test_erro_legado_sem_envelope_usa_detail(monkeypatch):
    _responde(da, monkeypatch, ERRO_LEGADO, 404)
    r = da.get_student_performance_unique("tok", "T182")
    assert "Token inválido" in r["message"]


# --- mapa de excecoes conhecidas ------------------------------------------------
# Cada falha precisa orientar uma resposta diferente: sessao expirada nao pode virar
# "tente de novo em instantes", senao o aluno repete algo que nunca vai funcionar.

def _levanta(modulo, monkeypatch, exc):
    def fake_get(*args, **kwargs):
        raise exc

    monkeypatch.setattr(modulo.requests, "get", fake_get)


def test_timeout_tem_mensagem_propria(monkeypatch):
    _levanta(da, monkeypatch, requests.exceptions.Timeout("timed out"))
    assert "TEMPO_EXCEDIDO" in da.get_student_performance("tok")["message"]


def test_conexao_recusada_tem_mensagem_propria(monkeypatch):
    _levanta(da, monkeypatch, requests.exceptions.ConnectionError("refused"))
    assert "API_INDISPONIVEL" in da.get_student_performance("tok")["message"]


def test_401_orienta_login_novamente(monkeypatch):
    _responde(da, monkeypatch, ERRO_LEGADO, 401)
    mensagem = da.get_student_performance("tok")["message"]
    assert "TOKEN_INVALIDO" in mensagem
    assert "login novamente" in mensagem


def test_403_sem_autenticacao(monkeypatch):
    _responde(da, monkeypatch, {"detail": "Not authenticated"}, 403)
    assert "NAO_AUTENTICADO" in da.get_student_performance("tok")["message"]


def test_500_orienta_tentar_mais_tarde(monkeypatch):
    _responde(da, monkeypatch, {"detail": "boom"}, 500)
    assert "ERRO_INTERNO" in da.get_student_performance("tok")["message"]


def test_falhas_diferentes_geram_mensagens_diferentes(monkeypatch):
    """O ponto do mapa: cada falha conhecida diz algo distinto ao modelo."""
    mensagens = set()
    for exc in (requests.exceptions.Timeout("t"), requests.exceptions.ConnectionError("c")):
        _levanta(da, monkeypatch, exc)
        mensagens.add(da.get_student_performance("tok")["message"])
    for corpo, status in ((ERRO_LEGADO, 401), ({"detail": "x"}, 403), ({"detail": "x"}, 500)):
        _responde(da, monkeypatch, corpo, status)
        mensagens.add(da.get_student_performance("tok")["message"])
    assert len(mensagens) == 5


# --- envelopes e shapes defensivos ----------------------------------------------

def test_situacao_academica_erro_devolve_dict(monkeypatch):
    import app.adapters.situacao_academica_adapter as sa

    _responde(sa, monkeypatch, {"detail": "x"}, 500)
    r = sa.get_student_academic_situation("tok")
    assert r["success"] is False
    assert r["result"] == {}  # sucesso devolve dict; erro tem de devolver o mesmo tipo


def test_historico_com_disciplina_nula_nao_explode(monkeypatch):
    import app.adapters.historico_academico_adapter as ha

    semestre = {"semestre_letivo": 20251, "disciplinas": [{"disciplina": None, "nota_av1": 7.0}]}
    _responde(ha, monkeypatch, [semestre])
    r = ha.get_student_history("tok")
    assert r["success"] is True


# --- financeiro v2 --------------------------------------------------------------

MENSALIDADE = {  # FinanceiroOutput literal
    "id": 42,
    "fk_matricula_aluno": 4,
    "mes_referencia": "2026-08",
    "valor_integral": 1500.0,
    "valor_desconto": 300.0,
    "valor_final": 1200.0,
    "status_pagamento": "Em aberto",
    "data_vencimento": "2026-09-10",
}
RESUMO = {  # ResumoFinanceiroOutput literal
    "total_pago": 6000.0,
    "total_aberto": 1200.0,
    "total_atrasado": 0.0,
    "qtd_mensalidades": 6,
    "mensalidades": [MENSALIDADE],
}


def test_resumo_expoe_totais_pre_calculados(monkeypatch):
    import app.adapters.mensalidades_adapter as ma

    _responde(ma, monkeypatch, RESUMO)
    r = ma.get_bills("tok")["result"]
    assert r["total_pago"] == 6000.0
    assert r["total_aberto"] == 1200.0
    assert r["qtd_mensalidades"] == 6


def test_mensalidade_traz_vencimento_e_esconde_ids(monkeypatch):
    import app.adapters.mensalidades_adapter as ma

    _responde(ma, monkeypatch, RESUMO)
    m = ma.get_bills("tok")["result"]["mensalidades"][0]
    assert m["data_vencimento"] == "2026-09-10"
    assert "id" not in m and "fk_matricula_aluno" not in m


def test_pendentes_trazem_vencimento(monkeypatch):
    import app.adapters.mensalidades_adapter as ma

    _responde(ma, monkeypatch, [MENSALIDADE])
    m = ma.get_pending_bills("tok")["result"][0]
    assert m["data_vencimento"] == "2026-09-10"
    assert m["status_pagamento"] == "Em aberto"


def test_resumo_com_erro_devolve_dict(monkeypatch):
    import app.adapters.mensalidades_adapter as ma

    _responde(ma, monkeypatch, {"detail": "x"}, 500)
    r = ma.get_bills("tok")
    assert r["success"] is False and r["result"] == {}


# --- perfil do aluno ------------------------------------------------------------

PERFIL = {  # AlunoOutput literal
    "matricula": 4,
    "nome": "Rafaela Ribeiro Lima",
    "CPF": "123.456.789-00",
    "curso": "Ciência da Computação",
    "semestre_atual": "8",
    "status_aluno": "Ativo",
}


def test_perfil_traz_dados_academicos(monkeypatch):
    import app.adapters.perfil_adapter as pa

    _responde(pa, monkeypatch, PERFIL)
    info = pa.get_student_profile("tok")["result"]
    assert info["nome"] == "Rafaela Ribeiro Lima"
    assert info["curso"] == "Ciência da Computação"
    assert info["status_aluno"] == "Ativo"


def test_perfil_nao_expoe_cpf_nem_matricula(monkeypatch):
    """O modelo não precisa desses dados; o que não entra no contexto não vaza na resposta."""
    import app.adapters.perfil_adapter as pa

    _responde(pa, monkeypatch, PERFIL)
    info = pa.get_student_profile("tok")["result"]
    assert "CPF" not in info
    assert "matricula" not in info


# --- timeout declarado ----------------------------------------------------------

def test_requisicao_tem_timeout(monkeypatch):
    capturado = {}

    def fake_get(*args, **kwargs):
        capturado.update(kwargs)
        return FakeResponse([DESEMPENHO_ITEM])

    monkeypatch.setattr(da.requests, "get", fake_get)
    da.get_student_performance("tok")
    assert capturado.get("timeout") == 30


# --- campos calculados de faltas e datas (contas que o modelo errava) --------------

from datetime import date

import app.services.academic_rules as regras

FREQUENCIA_ITEM = {  # /aluno/frequencia literal
    "nm_disciplina": "GER DA IMPLANTAÇÃO DE SISTEMAS",
    "cd_disciplina": "T338",
    "nr_faltas": 6,
    "nr_presencas": 28,
    "pc_frequencia": 92,
    "meses": [{"nr_mes": 9, "nr_faltas": 2, "nr_presencas": 16, "mes_disponivel": True}],
}
DISCIPLINA_LISTA_ITEM = {  # /aluno/disciplinas: codDisciplina + nome no topo
    "codDisciplina": "T338", "nome": "GER DA IMPLANTAÇÃO DE SISTEMAS", "professor": None,
    "horario": "T3EF", "carga_horaria": 72, "tipo_disciplina": "Obrigatoria", "tipo_avaliacao": None,
}
PROVA_ITEM = {  # /aluno/calendario-avaliacoes literal
    "nm_disciplina": "O HOMEM E A SOCIEDADE", "cd_disciplina": "J003", "tipo_prova": "AV2",
    "nr_sequencia": 1, "data_prova": "2026-10-21", "futura": True, "situacao": None,
}


def _hoje(monkeypatch, dia):
    monkeypatch.setattr(regras, "hoje_em_fortaleza", lambda: dia)


def test_frequencia_traz_limite_e_faltas_restantes(monkeypatch):
    import app.adapters.frequencia_adapter as fa

    def fake_get(url, *a, **k):
        return FakeResponse([DISCIPLINA_LISTA_ITEM] if url.endswith("aluno/disciplinas") else [FREQUENCIA_ITEM])

    monkeypatch.setattr(fa.requests, "get", fake_get)
    monkeypatch.setattr("app.adapters.disciplinas_adapter.requests.get", fake_get)
    d = fa.get_student_attendance("tok")["result"][0]
    assert d["carga_horaria"] == 72
    assert d["limite_faltas"] == 18
    assert d["faltas_restantes"] == 12


def test_frequencia_sem_carga_horaria_segue_sem_os_campos(monkeypatch):
    """Falha na lista de disciplinas nao pode derrubar a consulta de faltas."""
    import app.adapters.frequencia_adapter as fa

    def fake_get(url, *a, **k):
        if url.endswith("aluno/disciplinas"):
            return FakeResponse({"detail": "x"}, 500)
        return FakeResponse([FREQUENCIA_ITEM])

    monkeypatch.setattr(fa.requests, "get", fake_get)
    monkeypatch.setattr("app.adapters.disciplinas_adapter.requests.get", fake_get)
    r = fa.get_student_attendance("tok")
    assert r["success"] is True
    assert r["result"][0]["total_faltas"] == 6
    assert r["result"][0]["faltas_restantes"] is None


def test_prova_traz_quando_relativo_a_hoje(monkeypatch):
    import app.adapters.data_avaliacoes_adapter as dav

    _hoje(monkeypatch, date(2026, 10, 18))  # domingo
    _responde(dav, monkeypatch, [PROVA_ITEM, {**PROVA_ITEM, "data_prova": None, "futura": False}])
    provas = dav.get_exams_date("tok")["result"]
    assert provas[0]["data"] == "21 de outubro de 2026"
    assert provas[0]["quando"] == "em 3 dias (quarta-feira)"
    assert provas[1]["quando"] is None


def test_mensalidade_traz_quando_e_vencida(monkeypatch):
    import app.adapters.mensalidades_adapter as ma

    _hoje(monkeypatch, date(2026, 10, 19))
    _responde(ma, monkeypatch, [{**MENSALIDADE, "data_vencimento": "2026-11-10"}])
    m = ma.get_pending_bills("tok")["result"][0]
    assert m["vencida"] is False
    assert m["quando"] == "em 22 dias (terça-feira)"

    _responde(ma, monkeypatch, RESUMO)  # vencimento 10/09
    m = ma.get_bills("tok")["result"]["mensalidades"][0]
    assert m["vencida"] is True
