"""Verificacao end-to-end da Sprint 1 contra o Bedrock real.

Checa as tres alavancas de custo que os testes unitarios nao alcancam:
  1. prompt caching  -> a 2a chamada com o mesmo prefixo deve ler do cache
  2. roteamento      -> consulta factual vai para Haiku, analise vai para Sonnet
  3. sessoes isoladas-> uma sessao nao enxerga o historico da outra

Requer credenciais AWS validas e model access liberado no Bedrock.
Custo: poucas chamadas curtas, fracoes de centavo.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from strands.handlers.callback_handler import null_callback_handler

from app.agent.agent_factory import haiku_model, sonnet_model
from app.agent.model_router import wants_complex_model
from app.agent.session_registry import clear_sessions, get_agent

FACTUAL = "Bom dia! Voce pode me ajudar?"
ANALISE = "Analise meu desempenho e diga onde posso melhorar."


def responder(session_id, mensagem, modelo=None):
    agent = get_agent(session_id)
    agent.model = modelo or (sonnet_model if wants_complex_model(mensagem) else haiku_model)
    agent.callback_handler = null_callback_handler  # nao imprime em streaming
    resultado = agent(mensagem)
    return agent, resultado.metrics.accumulated_usage


def main():
    clear_sessions()

    print("=" * 60)
    print("1. PROMPT CACHING (duas chamadas com prefixo identico, por modelo)")
    print("=" * 60)
    print("  Minimo cacheavel no Bedrock: Sonnet ~1024 tokens, Haiku ~2048.")
    for nome, modelo in (("haiku", haiku_model), ("sonnet", sonnet_model)):
        leituras = []
        for tentativa in (1, 2):
            _, usage = responder(f"cache-{nome}-{tentativa}", FACTUAL, modelo=modelo)
            leitura = usage.get("cacheReadInputTokens", 0)
            escrita = usage.get("cacheWriteInputTokens", 0)
            leituras.append(leitura)
            print(f"  {nome:>6} chamada {tentativa}: input={usage['inputTokens']:>6} "
                  f"cache_read={leitura:>6} cache_write={escrita:>6}")
        veredito = "CACHE ATIVO" if leituras[1] > 0 else "sem cache (prefixo abaixo do minimo)"
        print(f"  -> {nome}: {veredito}")
        print()

    print()
    print("=" * 60)
    print("2. ROTEAMENTO DE MODELOS")
    print("=" * 60)
    for rotulo, mensagem in (("factual", FACTUAL), ("analise", ANALISE)):
        agent, _ = responder(f"router-{rotulo}", mensagem)
        print(f"  {rotulo:>8} -> {agent.model.config['model_id']}")

    print()
    print("=" * 60)
    print("3. ISOLAMENTO DE SESSOES")
    print("=" * 60)
    responder("aluno-A", "Meu nome e Ana, lembre disso.")
    agent_b, _ = responder("aluno-B", "Qual e o meu nome?")
    resposta_b = str(agent_b.messages[-1]).lower()
    if "ana" in resposta_b:
        print("  FALHOU: a sessao B enxergou o historico da sessao A.")
        return 1
    print("  OK: a sessao B nao conhece o historico da sessao A.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
