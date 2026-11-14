import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

from app.agent.agent_factory import haiku_model, sonnet_model
from app.agent.model_router import wants_complex_model
from app.agent.session_registry import get_agent
from app.observability import contexto_da_conversa, flush, setup_langfuse
from app.services.formatacao_whatsapp import para_whatsapp
from app.tools.token_provider import dados_do_token, resolve_token

load_dotenv()  # Carrega as variaveis de ambiente do arquivo .env
logger = logging.getLogger("uvicorn")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Antes da primeira requisicao - e, portanto, antes do primeiro Agent, que congela
    # o TracerProvider global num singleton do Strands. Inverter essa ordem faz os
    # traces sumirem sem erro nenhum.
    setup_langfuse()
    yield
    flush()  # spans pendentes saem antes da task morrer (Spot interrompe com 2 min)


app = FastAPI(title="Assistente Virtual Unifor", version="2.0", lifespan=lifespan)


class MessageRequest(BaseModel):
    message: str
    session_id: str
    token: str | None = None


@app.post("/chat")
async def chat(request: MessageRequest):
    agent = get_agent(request.session_id, request.token)
    modelo_complexo = wants_complex_model(request.message)
    agent.model = sonnet_model if modelo_complexo else haiku_model

    # user_id e a matricula (sub do JWT), nao o nome: serve de chave de agrupamento
    # no Langfuse sem repetir dado identificavel que ja vai no conteudo do trace.
    aluno = dados_do_token(request.token or resolve_token(agent))
    tags = ["sonnet" if modelo_complexo else "haiku"]

    # accumulated_usage soma toda a vida do agente (a sessao inteira), entao o custo
    # desta pergunta e a diferenca antes/depois. Logar o acumulado faz uma pergunta
    # barata parecer cara so porque a conversa e longa.
    antes = dict(agent.event_loop_metrics.accumulated_usage)
    with contexto_da_conversa(request.session_id, user_id=aluno.get("sub"), tags=tags):
        result = await agent.invoke_async(request.message)
    depois = result.metrics.accumulated_usage

    def delta(campo):
        return depois.get(campo, 0) - antes.get(campo, 0)

    logger.info(
        "session=%s model=%s msgs=%d in=%d out=%d cache_read=%d | sessao_total_in=%d",
        request.session_id,
        agent.model.config["model_id"],
        len(agent.messages),
        delta("inputTokens"),
        delta("outputTokens"),
        delta("cacheReadInputTokens"),
        depois.get("inputTokens", 0),
    )
    return {"response": para_whatsapp(str(result))}


@app.get("/")
async def check():
    return {"status": "OK"}
