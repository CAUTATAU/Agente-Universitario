"""Integracao com Langfuse (OpenTelemetry).

O Strands instrumenta o event loop com spans gen_ai.*; o Langfuse registra um span
processor no TracerProvider GLOBAL e os exporta. Por isso NAO chamamos StrandsTelemetry:
dois providers concorrentes brigariam pelo mesmo global e um deles seria ignorado.

ORDEM IMPORTA: strands/telemetry/tracer.py mantem `_tracer_instance` como singleton
preguicoso, e Tracer.__init__ captura trace_api.get_tracer_provider() na construcao.
Esse singleton nasce no primeiro Agent(). Se o Langfuse subir depois do primeiro agente,
os traces se perdem em silencio - sem erro nenhum. Por isso setup_langfuse() roda no
startup da aplicacao, antes de qualquer requisicao.

Ambientes: LANGFUSE_TRACING_ENVIRONMENT separa as interacoes locais ("dev") das que
passam pelo ALB ("prod"). Eles nao sao criados na interface do Langfuse - passam a
existir quando o primeiro trace chega com aquele valor.
"""
import logging
import os
from contextlib import contextmanager

logger = logging.getLogger("uvicorn")

_cliente = None


def langfuse_configurado() -> bool:
    """True se as duas chaves estao no ambiente."""
    return bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


def setup_langfuse():
    """Inicializa o Langfuse. Sem credenciais, a aplicacao segue normalmente sem tracing."""
    global _cliente
    _cliente = None

    if not langfuse_configurado():
        logger.info("langfuse: sem credenciais, tracing desativado")
        return None

    try:
        from langfuse import get_client

        cliente = get_client()
        if cliente.auth_check():
            _cliente = cliente
            logger.info(
                "langfuse: tracing ativo | host=%s ambiente=%s",
                os.getenv("LANGFUSE_BASE_URL", "(padrao)"),
                os.getenv("LANGFUSE_TRACING_ENVIRONMENT", "default"),
            )
        else:
            logger.warning("langfuse: credenciais recusadas, tracing inativo")
    except Exception:
        # Observabilidade nunca pode derrubar o agente.
        logger.exception("langfuse: falha ao inicializar, seguindo sem tracing")

    return _cliente


def cliente():
    """Cliente ativo, ou None se o tracing esta desligado."""
    return _cliente


@contextmanager
def contexto_da_conversa(session_id, user_id=None, tags=None):
    """Agrupa os spans desta pergunta por sessao e por aluno no Langfuse.

    Sem cliente ativo vira um no-op: o corpo roda igual, sem custo.
    """
    if _cliente is None:
        yield
        return
    try:
        from langfuse import propagate_attributes

        with propagate_attributes(session_id=session_id, user_id=user_id, tags=tags or []):
            yield
    except Exception:
        logger.exception("langfuse: falha ao propagar atributos da conversa")
        yield


def flush():
    """Esvazia o buffer de spans.

    Chamado no shutdown: em Fargate Spot a task pode ser interrompida com 2 minutos de
    aviso, e o que estiver no BatchSpanProcessor se perderia.
    """
    if _cliente is None:
        return
    try:
        _cliente.flush()
        logger.info("langfuse: buffer de spans esvaziado")
    except Exception:
        logger.exception("langfuse: falha no flush")
