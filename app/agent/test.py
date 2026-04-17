from strands import Agent
from strands.models.bedrock import BedrockModel
import boto3
import os
from dotenv import load_dotenv

from app.tools.knowledge_tool import knowledge_base_query
load_dotenv()  # Carrega as variáveis de ambiente do arquivo .env

session = boto3.Session(
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

agent_model = BedrockModel(
    model_id="us.anthropic.claude-sonnet-4-20250514-v1:0",
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    temperature=0.3,
)

agent = Agent(
    name="Assistente Virtual Unifor",
    model=agent_model,
    description="""Sou um assistente virtual projetado para ajudar os alunos da
                 Universidade de Fortaleza (Unifor) a obter informações sobre cursos, 
                 horários, eventos e outras atividades acadêmicas. Estou aqui para facilitar 
                 o acesso às informações e tornar a experiência universitária mais agradável 
                 e eficiente.""",
    system_prompt="""Você é um assistente virtual para os alunos da Universidade de Fortaleza 
                    (Unifor).""",
    tools=[knowledge_base_query]
)