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
