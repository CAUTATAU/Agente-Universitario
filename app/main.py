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
    result = await agent.invoke_async(request.message)
    logger.info(
        "session=%s model=%s usage=%s",
        request.session_id,
        agent.model.config["model_id"],
        result.metrics.accumulated_usage,
    )
    return {"response": str(result)}


@app.get("/")
async def check():
    return {"status": "OK"}
