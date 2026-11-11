from app.services.academic_rules import (
    media_parcial,
    media_final,
    nota_necessaria_av3,
    analisar_disciplina,
    decodificar_horarios,
)


def test_media_parcial():
    assert media_parcial(8, 6) == 7.0


def test_media_parcial_com_nota_faltando():
    assert media_parcial(None, 6) is None


def test_media_final_com_av3_valida():
    assert media_final(8, 6, 4) == 5.5


def test_media_final_av3_abaixo_do_minimo_invalida():
    assert media_final(8, 6, 3.9) is None


def test_nota_necessaria_av3_respeita_minimo_de_4():
    assert nota_necessaria_av3(8, 6) == 4.0  # 10 - 7 = 3.0, mas minimo da AV3 e 4.0


def test_nota_necessaria_av3_exata():
    assert nota_necessaria_av3(5, 5) == 5.0


def test_nota_necessaria_av3_ja_reprovado_por_nota():
    assert nota_necessaria_av3(4, 5) is None  # media parcial 4.5 < 5.0


def test_analise_reprovado_por_falta_ignora_notas():
    a = analisar_disciplina(9, 9, 9, 70.0)
    assert a["situacao_calculada"] == "Reprovado por falta"


def test_analise_aprovado():
    a = analisar_disciplina(8, 6, 5, 90.0)
    assert a["situacao_calculada"] == "Aprovado"
    assert a["media_final"] == 6.0


def test_analise_em_andamento_com_nota_necessaria():
    a = analisar_disciplina(8, 6, None, 90.0)
    assert a["situacao_calculada"] == "Em andamento"
    assert a["nota_necessaria_av3"] == 4.0


def test_analise_alerta_frequencia_proxima_do_limite():
    a = analisar_disciplina(8, 6, None, 76.0)
    assert "alerta" in a


def test_decodificar_horario_simples():
    assert decodificar_horarios("M2AB") == "segunda 07:30-09:10"


def test_decodificar_horarios_multiplos():
    assert decodificar_horarios("T3CD N5AB") == "terça 15:30-17:10, quinta 19:00-20:40"


def test_decodificar_horario_desconhecido_retorna_original():
    assert decodificar_horarios("X9ZZ") == "X9ZZ"


# --- faltas e datas relativas: contas que o modelo errava em producao (outubro) ----

from datetime import date

from app.services.academic_rules import faltas_restantes, limite_faltas, quando, vencida

SEGUNDA_19_OUT = date(2026, 10, 19)
DOMINGO_18_OUT = date(2026, 10, 18)


def test_limite_de_faltas_e_25_por_cento_da_carga():
    """Faltas vem em horas-aula: 6 faltas em 72h dao 92% no portal, entao o limite e 18."""
    assert limite_faltas(72) == 18
    assert limite_faltas(36) == 9
    assert limite_faltas(None) is None


def test_faltas_restantes():
    assert faltas_restantes(72, 6) == 12
    assert faltas_restantes(72, 18) == 0  # exatamente 75% ainda aprova
    assert faltas_restantes(72, 20) == 0  # ja passou do limite: nao devolve negativo
    assert faltas_restantes(None, 6) is None
    assert faltas_restantes(72, None) is None


def test_quando_amanha_no_domingo_e_segunda():
    """O agente disse que a quarta (21) era 'amanha' num domingo (18)."""
    assert quando("2026-10-19", DOMINGO_18_OUT) == "amanhã (segunda-feira)"
    assert quando("2026-10-21", DOMINGO_18_OUT) == "em 3 dias (quarta-feira)"


def test_quando_hoje_ontem_e_passado():
    assert quando("2026-10-19", SEGUNDA_19_OUT) == "hoje (segunda-feira)"
    assert quando("2026-10-18", SEGUNDA_19_OUT) == "ontem (domingo)"
    assert quando("2026-10-16", SEGUNDA_19_OUT) == "há 3 dias (sexta-feira)"


def test_quando_sem_data_ou_invalida():
    assert quando(None, SEGUNDA_19_OUT) is None
    assert quando("sem data", SEGUNDA_19_OUT) is None


def test_vencida_so_depois_do_vencimento_e_se_nao_pago():
    """Em 19/10 o agente disse que a mensalidade com vencimento em 10/11 'ja venceu'."""
    assert vencida("2026-11-10", "Em aberto", SEGUNDA_19_OUT) is False
    assert vencida("2026-10-19", "Em aberto", SEGUNDA_19_OUT) is False  # vence hoje
    assert vencida("2026-10-10", "Em aberto", SEGUNDA_19_OUT) is True
    assert vencida("2026-10-10", "Pago", SEGUNDA_19_OUT) is False
    assert vencida(None, "Em aberto", SEGUNDA_19_OUT) is None
