"""Regras academicas da Unifor calculadas em codigo (antes viviam no system prompt).

Criterios: frequencia minima 75%; condicao para AV3 e media(AV1,AV2) >= 5.0;
AV3 vale no minimo 4.0; media final = ((AV1+AV2)/2 + AV3) / 2 >= 5.0 aprova.
"""
import math
import re
from datetime import date, datetime, timedelta, timezone

FREQUENCIA_MINIMA = 75.0
MEDIA_APROVACAO = 5.0
NOTA_MINIMA_AV3 = 4.0
MARGEM_ALERTA_FREQUENCIA = 5.0

_DIAS = {"2": "segunda", "3": "terça", "4": "quarta", "5": "quinta", "6": "sexta", "7": "sábado"}
_FAIXAS = {
    ("M", "AB"): "07:30-09:10", ("M", "CD"): "09:10-11:10", ("M", "EF"): "11:20-13:00",
    ("T", "AB"): "13:30-15:10", ("T", "CD"): "15:30-17:10", ("T", "EF"): "17:20-19:00",
    ("N", "AB"): "19:00-20:40", ("N", "CD"): "21:00-22:40",
}


def media_parcial(av1, av2):
    if av1 is None or av2 is None:
        return None
    return round((av1 + av2) / 2, 2)


def media_final(av1, av2, av3):
    mp = media_parcial(av1, av2)
    if mp is None or av3 is None or av3 < NOTA_MINIMA_AV3:
        return None
    return round((mp + av3) / 2, 2)


def nota_necessaria_av3(av1, av2):
    """Nota minima na AV3 para aprovar. None se faltam notas ou ja reprovado por nota."""
    mp = media_parcial(av1, av2)
    if mp is None or mp < MEDIA_APROVACAO:
        return None
    return round(max(2 * MEDIA_APROVACAO - mp, NOTA_MINIMA_AV3), 2)


def nota_necessaria_av2(av1):
    """Nota minima na AV2 para manter chance de aprovacao. None se impossivel/sem AV1."""
    if av1 is None:
        return None
    necessaria = 2 * MEDIA_APROVACAO - av1
    return round(necessaria, 2) if necessaria <= 10 else None


def analisar_disciplina(av1, av2, av3, frequencia):
    """Campos calculados que os adapters anexam a cada disciplina."""
    analise = {
        "media_parcial": media_parcial(av1, av2),
        "media_final": media_final(av1, av2, av3),
    }
    if frequencia is not None:
        if frequencia < FREQUENCIA_MINIMA:
            analise["situacao_calculada"] = "Reprovado por falta"
            analise["alerta"] = "Frequência abaixo do mínimo de 75%."
            return analise
        if frequencia < FREQUENCIA_MINIMA + MARGEM_ALERTA_FREQUENCIA:
            analise["alerta"] = "Frequência próxima do limite mínimo de 75%."

    mp = analise["media_parcial"]
    if mp is not None and mp < MEDIA_APROVACAO:
        analise["situacao_calculada"] = "Reprovado por nota"
    elif mp is not None and av3 is not None:
        if av3 < NOTA_MINIMA_AV3:
            analise["situacao_calculada"] = "Reprovado por nota"
            analise["alerta"] = "AV3 abaixo da nota mínima de 4.0."
        elif analise["media_final"] >= MEDIA_APROVACAO:
            analise["situacao_calculada"] = "Aprovado"
        else:
            analise["situacao_calculada"] = "Reprovado por nota"
    else:
        analise["situacao_calculada"] = "Em andamento"
        if mp is not None:
            necessaria = nota_necessaria_av3(av1, av2)
            if necessaria is not None:
                analise["nota_necessaria_av3"] = necessaria
        elif av1 is not None and av2 is None:
            necessaria = nota_necessaria_av2(av1)
            if necessaria is not None:
                analise["nota_necessaria_av2"] = necessaria
    return analise


def limite_faltas(carga_horaria):
    """Faltas permitidas na disciplina. Faltas vem em horas-aula, na mesma unidade da carga."""
    if not carga_horaria:
        return None
    return math.floor(carga_horaria * (100 - FREQUENCIA_MINIMA) / 100)


def faltas_restantes(carga_horaria, total_faltas):
    """Quantas faltas ainda cabem sem reprovar (75% exatos ainda aprova). Nunca negativo."""
    limite = limite_faltas(carga_horaria)
    if limite is None or total_faltas is None:
        return None
    return max(limite - total_faltas, 0)


# Fortaleza nao tem horario de verao desde 2019, entao o deslocamento fixo e
# exato e nao depende do tzdata da imagem.
FUSO_FORTALEZA = timezone(timedelta(hours=-3))
_DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
                "sexta-feira", "sábado", "domingo"]


def hoje_em_fortaleza() -> date:
    return datetime.now(FUSO_FORTALEZA).date()


def _data(iso):
    try:
        return date.fromisoformat(iso)
    except (TypeError, ValueError):
        return None


def quando(data_iso, hoje):
    """'2026-10-21' visto de 18/10 -> 'em 3 dias (quarta-feira)'.

    O modelo tinha a data certa no prompt e mesmo assim errava "amanha" e "ja venceu"
    (medido nos traces de outubro): diferenca entre datas e conta, e conta fica no codigo.
    """
    alvo = _data(data_iso)
    if alvo is None:
        return None
    dias = (alvo - hoje).days
    rotulo = {0: "hoje", 1: "amanhã", -1: "ontem"}.get(dias)
    if rotulo is None:
        rotulo = f"em {dias} dias" if dias > 0 else f"há {-dias} dias"
    return f"{rotulo} ({_DIAS_SEMANA[alvo.weekday()]})"


def vencida(data_vencimento_iso, status_pagamento, hoje):
    """True so depois do dia do vencimento e se ainda nao foi pago. None sem data."""
    alvo = _data(data_vencimento_iso)
    if alvo is None:
        return None
    return alvo < hoje and (status_pagamento or "").strip().lower() != "pago"


def decodificar_horario(codigo):
    """'M2AB' -> 'segunda 07:30-09:10'. Retorna o codigo original se nao reconhecido."""
    if not codigo or len(codigo) < 4:
        return codigo
    turno, dia, faixa = codigo[0].upper(), codigo[1], codigo[2:4].upper()
    horario = _FAIXAS.get((turno, faixa))
    dia_nome = _DIAS.get(dia)
    if not horario or not dia_nome:
        return codigo
    return f"{dia_nome} {horario}"


def decodificar_horarios(valor):
    """Decodifica um campo de horario que pode conter varios codigos separados."""
    if not valor or not isinstance(valor, str):
        return valor
    partes = re.split(r"[,\s]+", valor.strip())
    return ", ".join(decodificar_horario(p) for p in partes if p)
