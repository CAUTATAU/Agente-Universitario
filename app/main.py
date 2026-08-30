import logging

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

from app.agent.agent_factory import haiku_model, sonnet_model
from app.agent.model_router import wants_complex_model
from app.agent.session_registry import get_agent

load_dotenv()  # Carrega as variaveis de ambiente do arquivo .env
logger = logging.getLogger("uvicorn")

app = FastAPI(title="Assistente Virtual Unifor", version="2.0")


class MessageRequest(BaseModel):
    message: str
    session_id: str
    token: str | None = None


@app.post("/chat")
async def chat(request: MessageRequest):
    agent = get_agent(request.session_id, request.token)
    agent.model = sonnet_model if wants_complex_model(request.message) else haiku_model

    # accumulated_usage soma toda a vida do agente (a sessao inteira), entao o custo
    # desta pergunta e a diferenca antes/depois. Logar o acumulado faz uma pergunta
    # barata parecer cara so porque a conversa e longa.
    antes = dict(agent.event_loop_metrics.accumulated_usage)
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
    return {"response": str(result)}


@app.get("/")
async def check():
    return {"status": "OK"}
