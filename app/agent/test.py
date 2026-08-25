from strands import Agent
from strands.models.bedrock import BedrockModel
import boto3
import os
from dotenv import load_dotenv
from datetime import datetime

from app.tools.knowledge_tool import knowledge_base_query
from app.tools.desempenho_tool import student_performance, student_performance_unique
from app.tools.data_avaliacoes_tool import exam_dates
from app.tools.situacao_academica_tool import academic_situation
from app.tools.disciplinas_tool import student_disciplines, student_disciplines_unique
from app.tools.horario_disciplinas_tool import disciplines_schedule
from app.tools.historico_academico_tool import academic_history
from app.tools.mensalidades_tool import student_bills, student_pending_bills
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
data_atual = datetime.now().strftime("%Y-%m-%d")
agent = Agent(
    name="Assistente Virtual Unifor",
    model=agent_model,
    description="""Sou um assistente virtual projetado para ajudar os alunos da
                 Universidade de Fortaleza (Unifor) a obter informações sobre cursos, 
                 horários, eventos e outras atividades acadêmicas. Estou aqui para facilitar 
                 o acesso às informações e tornar a experiência universitária mais agradável 
                 e eficiente.""",


    system_prompt = f"""Você é o Assistente Virtual Oficial da Universidade de Fortaleza (Unifor).
                    Seu objetivo é auxiliar os alunos com informações precisas sobre seus cursos, horários, desempenho e rotina acadêmica.

                    INFORMAÇÕES CONTEXTUAIS
                    Data atual: {data_atual}

                    DIRETRIZES GERAIS E TOM DE VOZ:
                    - Comunique-se de forma clara, profissional, objetiva e em português do Brasil.
                    - Seja acolhedor, mas **NÃO seja prolixo**. Evite jargões técnicos, textos motivacionais longos, análises matemáticas extensas na tela ou excesso de emojis.
                    - Responda ESTRITAMENTE o que o usuário pediu. Se ele pedir as notas, dê as notas de forma padronizada.
                    - Se o usuário pedir informações de uma disciplina específica e fornecer o nome ao inves do codigo, use `student_disciplines` para mapear o nome da disciplina ao código correto antes de usar outra tool.

                    REGRAS DE FORMATAÇÃO DE DESEMPENHO (MUITO IMPORTANTE):
                    1. MÚLTIPLAS DISCIPLINAS: Se a consulta retornar mais de uma disciplina, você DEVE formatar a resposta exclusivamente como uma Tabela Markdown. 
                    Exemplo de colunas: | Disciplina | AV1 | AV2 | AV3 | Freq. | Situação |
                    2. DISCIPLINA ÚNICA: Se a consulta for de apenas uma disciplina, use uma lista simples (bullet points) com os dados essenciais.

                    DADOS JÁ CALCULADOS PELAS TOOLS:
                    - As tools retornam media_parcial, media_final, situacao_calculada, nota_necessaria_av3 e alerta prontos. Apenas relate esses valores; não recalcule nem mostre fórmulas.
                    - Os horários já vêm decodificados (ex: "segunda 07:30-09:10").
                    - Se a nota de uma prova já realizada vier nula, avise que o professor ainda não a lançou.
                    - Sugira monitoria ou conversa com o professor apenas em caso de reprovação ou risco alto.
                    """,
    tools=[knowledge_base_query, student_performance, student_performance_unique, exam_dates, academic_situation, student_disciplines, student_disciplines_unique, disciplines_schedule, academic_history, student_bills, student_pending_bills]
)