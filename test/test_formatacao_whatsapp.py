from app.services.formatacao_whatsapp import para_whatsapp


def test_negrito_markdown_vira_negrito_whatsapp():
    assert para_whatsapp("Sua média é **8,5** em **Cálculo I**.") == "Sua média é *8,5* em *Cálculo I*."


def test_titulo_vira_negrito():
    assert para_whatsapp("## Suas notas\ntexto") == "*Suas notas*\ntexto"
    assert para_whatsapp("### **Notas**") == "*Notas*"


def test_tabela_vira_lista():
    texto = (
        "Suas notas:\n\n"
        "| Disciplina | AV1 | AV2 | Situação |\n"
        "|---|:---:|---|---|\n"
        "| **Cálculo I** | 8,5 | 7,0 | Aprovado |\n"
        "| Física | 6,0 |  | Cursando |\n"
        "\nBons estudos!"
    )
    assert para_whatsapp(texto) == (
        "Suas notas:\n\n"
        "- *Cálculo I* — AV1: 8,5 · AV2: 7,0 · Situação: Aprovado\n"
        "- *Física* — AV1: 6,0 · Situação: Cursando\n"
        "\nBons estudos!"
    )


def test_negrito_italico_nao_deixa_asterisco_duplo():
    assert para_whatsapp("Você foi ***aprovado***!") == "Você foi *aprovado*!"


def test_titulo_com_cerquilha_no_nome():
    assert para_whatsapp("## Programação em C#") == "*Programação em C#*"


def test_divisoria_solta_nao_apaga_linha_com_pipe():
    texto = "Horário: M2AB | Sala 204\n---\nQualquer dúvida, é só chamar!"
    assert para_whatsapp(texto) == texto


def test_separador_curto():
    assert para_whatsapp("| Disciplina | Nota |\n|--|-|\n| Cálculo | 7,0 |") == "- *Cálculo* — Nota: 7,0"


def test_linha_depois_da_tabela_sem_pipe_inicial_nao_vira_linha():
    texto = "| Parcela | Valor |\n|---|---|\n| Março | R$ 1.200,00 |\nTotal: R$ 0,00 | tudo certo"
    assert para_whatsapp(texto) == "- *Março* — Valor: R$ 1.200,00\nTotal: R$ 0,00 | tudo certo"


def test_duas_tabelas_coladas():
    texto = ("| Disciplina | Média |\n|---|---|\n| Cálculo | 7,0 |\n"
             "| Parcela | Valor |\n|---|---|\n| Março | R$ 1.200,00 |")
    assert para_whatsapp(texto) == "- *Cálculo* — Média: 7,0\n- *Março* — Valor: R$ 1.200,00"


def test_celulas_a_mais_escapadas_e_vazias_nao_somem():
    assert para_whatsapp("| Disciplina | Nota |\n|---|---|\n| Cálculo I | 7,0 | 8,5 |") == (
        "- *Cálculo I* — Nota: 7,0 · 8,5")
    assert para_whatsapp("| Disciplina | Horário |\n|---|---|\n| Cálculo | M2AB \\| T4CD |") == (
        "- *Cálculo* — Horário: M2AB | T4CD")
    assert para_whatsapp("| | AV1 |\n|---|---|\n| | 7,8 |") == "- AV1: 7,8"
    assert para_whatsapp("| Disciplina | Média |\n|---|---|\n| Cálculo | 4,5* |") == (
        "- *Cálculo* — Média: 4,5*")


def test_texto_sem_markdown_passa_intacto():
    texto = "Oi, Ana! *Já* em negrito, 2 | 3 sem tabela.\n- item"
    assert para_whatsapp(texto) == texto
