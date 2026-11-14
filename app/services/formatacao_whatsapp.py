"""Converte o Markdown do modelo para a formatação do WhatsApp.

O prompt já pede o formato do WhatsApp, mas o modelo escorrega: lá `**x**` aparece com
asteriscos visíveis e tabela vira linhas cheias de `|`. Isto é a garantia na saída.
"""
import re

# 2+ asteriscos: ***x*** (negrito + itálico) também precisa virar *x*
_NEGRITO = re.compile(r"\*{2,}(.+?)\*{2,}")
# o # final só fecha o título se vier depois de espaço, senão "C#" perde o #
_TITULO = re.compile(r"^#{1,6}\s+(.+?)(?:\s+#+)?\s*$")
_CELULA_SEPARADORA = re.compile(r"^:?-+:?$")
_PIPE = re.compile(r"(?<!\\)\|")


def _celulas(linha: str) -> list[str]:
    linha = linha.strip()
    linha = linha[1:] if linha.startswith("|") else linha
    linha = linha[:-1] if linha.endswith("|") and not linha.endswith("\\|") else linha
    return [c.strip().replace("\\|", "|") for c in _PIPE.split(linha)]


def _eh_separador(linha: str, colunas: int) -> bool:
    # exige | e o mesmo número de colunas do cabeçalho: um "---" solto é divisória, não tabela
    if "|" not in linha:
        return False
    celulas = _celulas(linha)
    return len(celulas) == colunas and all(_CELULA_SEPARADORA.match(c) for c in celulas)


def _sem_marcacao(texto: str) -> str:
    texto = texto.replace("**", "").strip()
    # só tira o * que envolve a célula inteira; "4,5*" é nota de rodapé e fica
    if len(texto) > 2 and texto.startswith("*") and texto.endswith("*"):
        texto = texto[1:-1].strip()
    return texto


def _tabela_em_lista(cabecalho: list[str], linhas: list[str]) -> list[str]:
    cabecalho = [_sem_marcacao(c) for c in cabecalho]
    itens = []
    for linha in linhas:
        celulas = [_sem_marcacao(c) for c in _celulas(linha)]
        if len(celulas) > len(cabecalho):  # célula a mais vai para a última coluna, não some
            ultima = len(cabecalho) - 1
            celulas[ultima:] = [" · ".join(c for c in celulas[ultima:] if c)]
        if not any(celulas):
            continue
        detalhes = " · ".join(
            f"{nome}: {valor}" if nome else valor
            for nome, valor in zip(cabecalho[1:], celulas[1:]) if valor
        )
        nome = f"*{celulas[0]}*" if celulas[0] else ""
        itens.append("- " + " — ".join(p for p in (nome, detalhes) if p))
    return itens


def para_whatsapp(texto: str) -> str:
    linhas = texto.split("\n")

    def inicia_tabela(k: int) -> bool:
        return ("|" in linhas[k] and k + 1 < len(linhas)
                and _eh_separador(linhas[k + 1], len(_celulas(linhas[k]))))

    saida = []
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        if inicia_tabela(i):
            j = i + 2
            # linha de dados começa com |; outra tabela colada começa um bloco novo
            while j < len(linhas) and linhas[j].lstrip().startswith("|") and not inicia_tabela(j):
                j += 1
            saida.extend(_tabela_em_lista(_celulas(linha), linhas[i + 2:j]))
            i = j
            continue
        titulo = _TITULO.match(linha)
        if titulo:
            linha = f"*{_sem_marcacao(titulo.group(1))}*"
        saida.append(_NEGRITO.sub(r"*\1*", linha))
        i += 1
    return "\n".join(saida)
