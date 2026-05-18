from app.agent.test import agent
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi import FastAPI
import os
load_dotenv()  # Carrega as variáveis de ambiente do arquivo .env

app = FastAPI(title="Assistente Virtual Unifor", version="1.0")

class MessageRequest(BaseModel):
    message: str
    phone:str
    token: str

    print("rodando o app...")
    


@app.post("/chat")
async def chat(request: MessageRequest):
    # 1. Criamos um "envelope" com o contexto do sistema e a mensagem real do usuário.
    # O LLM lerá o token aqui e saberá o que enviar para as tools.
    print(f"Recebida mensagem: {request.message} com token: {request.token}")
    contextualized_message = (
        f"[INSTRUÇÃO INTERNA: O token de autenticação do usuário atual é '{request.token}'. "
        f"Use este valor exato no parâmetro 'token' ao chamar qualquer ferramenta.]\n\n"
        f"Mensagem do usuário: {request.message}"
    )
    
    # 2. Invocamos o agente passando a mensagem enriquecida
    response = await agent.invoke_async(contextualized_message)
    
    return {"response": response}

@app.get("/")
async def check():
    return {"status": "OK"}