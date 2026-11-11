"""Metricas de qualidade a partir dos traces ja gravados no Langfuse (ENT-02).

Le as observacoes de um periodo e calcula:
  1. latencia      -> p50/p95/max por conversa, com e sem tool
  2. isolamento    -> cada sessao tem um aluno, cada aluno um nome, e nenhum trace
                      contem o nome completo de outro aluno
  3. taxa de acerto-> contra um gabarito revisado a mao (CSV fora do git: tem dados
                      de alunos reais); com --enviar-scores grava o acerto em cada trace

Nao roda o agente: serve para quando o servico esta desligado ou para medir o
trafego real. Le pela API v2 porque, na plataforma v4, /api/public/traces
responde 410 e o run_batched_evaluation do SDK usa essa API legada.

    python scripts/metricas_traces.py --de 2026-10-01 --ate 2026-11-01 \\
        --gabarito docs/metrics/gabarito-outubro.csv [--enviar-scores]
"""
import argparse
import csv
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# O contexto da sessao (session_registry._contexto_do_aluno) vem como "Aluno: Nome — Curso."
_NOME = re.compile(r"Aluno: (.+?)(?: — |\.)")
_ESCAPE = re.compile(r"\\+u([0-9a-fA-F]{4})")  # \+ : o JSON vem aninhado em mais de um nivel


def _texto(valor) -> str:
    """Serializa e desfaz os \\uXXXX que sobram do JSON aninhado nos inputs/outputs."""
    bruto = valor if isinstance(valor, str) else json.dumps(valor, ensure_ascii=False)
    return _ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), bruto or "")


def _resposta(raiz: dict) -> str:
    try:
        return (json.loads(raiz.get("output") or "{}").get("message") or "").strip()
    except (ValueError, AttributeError):
        return _texto(raiz.get("output")).strip()


def conversas(observacoes: list[dict]) -> tuple[list[dict], int]:
    """Uma conversa por observacao raiz. Devolve (conversas, traces sem raiz)."""
    por_trace = defaultdict(list)
    for o in observacoes:
        por_trace[o["traceId"]].append(o)

    resultado, sem_raiz = [], 0
    for trace_id, obs in por_trace.items():
        raiz = next((o for o in obs if o.get("isRootObservation")), None)
        if raiz is None:
            sem_raiz += 1  # span raiz perdido (ex.: task interrompida antes do flush)
            continue
        nome = None
        for o in obs:
            m = _NOME.search(_texto(o.get("input")))
            if m:
                nome = m.group(1).strip()
                break
        resultado.append({
            "trace_id": trace_id,
            "session_id": raiz.get("sessionId"),
            "user_id": raiz.get("userId"),
            "ambiente": raiz.get("environment"),
            "nome": nome,
            "latencia": raiz.get("latency"),
            "tem_tool": any(o.get("type") == "TOOL" for o in obs),
            "vazia": not _resposta(raiz),
            "texto_saida": " ".join(_texto(o.get("output")) for o in obs).lower(),
        })
    return resultado, sem_raiz


def percentil(valores: list[float], p: float) -> float:
    """Nearest-rank: sempre um valor observado, sem interpolar."""
    ordenados = sorted(valores)
    return ordenados[max(math.ceil(p * len(ordenados)) - 1, 0)]


def resumo_latencia(convs: list[dict]) -> dict[str, dict]:
    """Resposta vazia fica fora: em outubro foi o servico sendo desligado, nao o agente."""
    validas = [c for c in convs if c["latencia"] is not None and not c["vazia"]]
    grupos = {
        "geral": validas,
        "com tool": [c for c in validas if c["tem_tool"]],
        "sem tool": [c for c in validas if not c["tem_tool"]],
    }
    resumo = {}
    for nome, grupo in grupos.items():
        lat = [c["latencia"] for c in grupo]
        resumo[nome] = {"n": len(lat), "p50": percentil(lat, 0.5) if lat else None,
                        "p95": percentil(lat, 0.95) if lat else None,
                        "max": max(lat) if lat else None}
    return resumo


def checa_isolamento(convs: list[dict]) -> dict:
    alunos_por_sessao, nomes_por_aluno = defaultdict(set), defaultdict(set)
    for c in convs:
        alunos_por_sessao[c["session_id"]].add(c["user_id"])
        if c["nome"]:
            nomes_por_aluno[c["user_id"]].add(c["nome"])

    sessoes_mistas = sorted(s for s, us in alunos_por_sessao.items() if len(us) > 1)
    alunos_dois_nomes = sorted(u for u, ns in nomes_por_aluno.items() if len(ns) > 1)
    vazamentos = [
        (c["trace_id"], outro)
        for c in convs
        for outro, nomes in nomes_por_aluno.items()
        if outro != c["user_id"] and any(n.lower() in c["texto_saida"] for n in nomes)
    ]
    return {
        "alunos": len({c["user_id"] for c in convs}),
        "sessoes": len(alunos_por_sessao),
        "conversas": len(convs),
        "sessoes_com_mais_de_um_aluno": sessoes_mistas,
        "alunos_com_mais_de_um_nome": alunos_dois_nomes,
        "vazamentos": vazamentos,
        "passou": not (sessoes_mistas or alunos_dois_nomes or vazamentos),
    }


def taxa_acerto(linhas: list[dict]) -> dict:
    """parcial conta como erro (nao infla o numero); nao_avaliavel sai do denominador."""
    avaliaveis = [r for r in linhas if r["veredito"] != "nao_avaliavel"]
    certo = sum(r["veredito"] == "certo" for r in avaliaveis)
    return {"certo": certo, "avaliaveis": len(avaliaveis),
            "taxa": certo / len(avaliaveis) if avaliaveis else None}


# --- I/O ------------------------------------------------------------------------

def _credenciais() -> tuple[str, str, str]:
    from dotenv import load_dotenv

    load_dotenv()
    base = os.getenv("LANGFUSE_BASE_URL", "https://us.cloud.langfuse.com").rstrip("/")
    return base, os.environ["LANGFUSE_PUBLIC_KEY"], os.environ["LANGFUSE_SECRET_KEY"]


def baixa_observacoes(de: str, ate: str) -> list[dict]:
    import requests

    base, pk, sk = _credenciais()
    params = {"limit": 1000, "fromStartTime": f"{de}T00:00:00Z", "toStartTime": f"{ate}T00:00:00Z",
              "fields": "core,basic,io"}
    observacoes = []
    while True:
        r = requests.get(f"{base}/api/public/v2/observations", auth=(pk, sk), params=params, timeout=60)
        r.raise_for_status()
        corpo = r.json()
        observacoes += corpo.get("data", [])
        cursor = (corpo.get("meta") or {}).get("cursor")
        if not cursor:
            return observacoes
        params["cursor"] = cursor


def le_gabarito(caminho: str) -> list[dict]:
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def envia_scores(linhas: list[dict], convs: list[dict]) -> int:
    """Um score booleano por trace avaliavel. score_id fixo: rodar de novo sobrescreve."""
    from langfuse import Langfuse

    ambiente = {c["trace_id"]: c["ambiente"] for c in convs}
    cliente, enviados = Langfuse(), 0
    for r in linhas:
        if r["veredito"] == "nao_avaliavel":
            continue
        if r["trace_id"] not in ambiente:
            print(f"aviso: trace {r['trace_id']} do gabarito nao esta no periodo, sem score")
            continue
        cliente.create_score(
            name="acerto_gabarito", value=1.0 if r["veredito"] == "certo" else 0.0,
            data_type="BOOLEAN", trace_id=r["trace_id"], score_id=f"acerto-{r['trace_id']}",
            comment=r.get("motivo") or None, environment=ambiente[r["trace_id"]],
        )
        enviados += 1
    cliente.flush()
    return enviados


def _s(valor):
    return "—" if valor is None else f"{valor:.1f} s".replace(".", ",")


def _pct(t):
    return "—" if t["taxa"] is None else f"{100 * t['taxa']:.1f}%".replace(".", ",")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--de", required=True, help="AAAA-MM-DD, inclusivo")
    parser.add_argument("--ate", required=True, help="AAAA-MM-DD, exclusivo")
    parser.add_argument("--gabarito", help="CSV com ; (colunas n;trace_id;...;veredito;motivo)")
    parser.add_argument("--enviar-scores", action="store_true")
    args = parser.parse_args()

    convs, sem_raiz = conversas(baixa_observacoes(args.de, args.ate))
    vazias = sum(c["vazia"] for c in convs)
    print(f"{len(convs)} conversas de {args.de} a {args.ate} ({sem_raiz} traces sem raiz, "
          f"{vazias} respostas vazias fora da latencia)\n")

    print("| Latência | n | p50 | p95 | máx. |\n|---|---|---|---|---|")
    for nome, r in resumo_latencia(convs).items():
        print(f"| {nome} | {r['n']} | {_s(r['p50'])} | {_s(r['p95'])} | {_s(r['max'])} |")

    iso = checa_isolamento(convs)
    print(f"\n| Isolamento | |\n|---|---|\n| alunos / sessões / conversas | "
          f"{iso['alunos']} / {iso['sessoes']} / {iso['conversas']} |")
    print(f"| sessões com mais de um aluno | {len(iso['sessoes_com_mais_de_um_aluno'])} |")
    print(f"| alunos com mais de um nome | {len(iso['alunos_com_mais_de_um_nome'])} |")
    print(f"| traces com nome de outro aluno | {len(iso['vazamentos'])} |")
    print(f"| resultado | {'PASSOU' if iso['passou'] else 'FALHOU'} |")

    if args.gabarito:
        linhas = le_gabarito(args.gabarito)
        grupos = {"geral": linhas, "sem mensagens sociais": [r for r in linhas if r["categoria"] != "social"]}
        for cat in sorted({r["categoria"] for r in linhas}):
            grupos[cat] = [r for r in linhas if r["categoria"] == cat]
        print("\n| Acerto | certas / avaliáveis | taxa |\n|---|---|---|")
        for nome, grupo in grupos.items():
            t = taxa_acerto(grupo)
            print(f"| {nome} | {t['certo']} / {t['avaliaveis']} | {_pct(t)} |")
        if args.enviar_scores:
            print(f"\n{envia_scores(linhas, convs)} scores acerto_gabarito enviados ao Langfuse")

    return 0 if iso["passou"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
