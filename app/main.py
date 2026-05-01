from app.agent.test import agent
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi import FastAPI
import os
load_dotenv()  # Carrega as variáveis de ambiente do arquivo .env

app = FastAPI(title="Assistente Virtual Unifor", version="1.0")

class MessageRequest(BaseModel):
    message: str

    print("rodando o app...")
    


@app.post("/chat")
async def chat(request: MessageRequest):
    response = await agent.invoke_async(request.message)
    return {"response": response}

@app.get("/")
async def check():
    return {"status": "OK"}