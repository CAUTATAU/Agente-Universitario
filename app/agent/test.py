from strands import Agent
from strands.models.bedrock import BedrockModel

agent_model = BedrockModel(
    model_id="us.anthropic.claude-sonnet-4-20250514-v1:0",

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
                    (Unifor)."""
)