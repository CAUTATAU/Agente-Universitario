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


# --- timeout declarado ----------------------------------------------------------

def test_requisicao_tem_timeout(monkeypatch):
    capturado = {}

    def fake_get(*args, **kwargs):
        capturado.update(kwargs)
        return FakeResponse([DESEMPENHO_ITEM])

    monkeypatch.setattr(da.requests, "get", fake_get)
    da.get_student_performance("tok")
    assert capturado.get("timeout") == 30
