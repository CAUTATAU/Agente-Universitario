import os
from datetime import datetime

from dotenv import load_dotenv
from strands import Agent
from strands.models.bedrock import BedrockModel

from app.tools.knowledge_tool import knowledge_base_query
from app.tools.desempenho_tool import student_performance, student_performance_unique
from app.tools.situacao_academica_tool import academic_situation
from app.tools.disciplinas_tool import student_disciplines, student_disciplines_unique
from app.tools.horario_disciplinas_tool import disciplines_schedule
from app.tools.frequencia_tool import student_attendance
from app.tools.notas_tool import current_semester_grades
from app.tools.data_avaliacoes_tool import exam_dates
from app.tools.historico_academico_tool import academic_history
from app.tools.mensalidades_tool import student_bills, student_pending_bills
from app.tools.perfil_tool import student_profile
from app.agent.windowed_summarizing_manager import WindowedSummarizingConversationManager
from app.services.academic_rules import FUSO_FORTALEZA

load_dotenv()  # Carrega as variaveis de ambiente do arquivo .env

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
WINDOW_MAX_MESSAGES = int(os.getenv("WINDOW_MAX_MESSAGES", "40"))

PROMPT_SUMARIZACAO = (
    "Resuma a conversa em tópicos concisos em português do Brasil: dados acadêmicos "
    "consultados (disciplinas, notas, valores), dúvidas do aluno e o que já foi respondido. "
    "Não se dirija ao usuário."
)

sonnet_model = BedrockModel(
    model_id=os.getenv("MODEL_ID_COMPLEX", "us.anthropic.claude-sonnet-4-6"),
    region_name=AWS_REGION,
    temperature=0.3,
    cache_prompt="default",
    cache_tools="default",
)

haiku_model = BedrockModel(
    model_id=os.getenv("MODEL_ID_SIMPLE", "us.anthropic.claude-haiku-4-5-20251001-v1:0"),
    region_name=AWS_REGION,
    temperature=0.3,
    cache_prompt="default",
    cache_tools="default",
)

_DIAS_SEMANA = ["segunda-feira", "terca-feira", "quarta-feira", "quinta-feira",
                "sexta-feira", "sabado", "domingo"]
_MESES = ["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho",
          "agosto", "setembro", "outubro", "novembro", "dezembro"]


def data_de_hoje() -> str:
    """"terca-feira, 8 de setembro de 2026".

    Com o dia da semana escrito: o modelo errava ao deduzi-lo de "2026-09-09".
    E no fuso de Fortaleza, nao no do container (UTC): depois das 21h no
    Brasil, o UTC ja esta no dia seguinte e o agente respondia sobre o dia
    errado.
    """
    agora = datetime.now(FUSO_FORTALEZA)
    return (f"{_DIAS_SEMANA[agora.weekday()]}, {agora.day} de "
            f"{_MESES[agora.month - 1]} de {agora.year}")


SYSTEM_PROMPT_MODELO = """Você é a Moemia, assistente virtual da Universidade de Fortaleza (Unifor). Ajude alunos com dados acadêmicos pessoais (notas, horários, disciplinas, mensalidades, histórico) e com informações sobre a universidade (campus, alimentação, biblioteca, matrícula, bolsas, estágios, serviços), em português do Brasil.

Data atual: {data_atual} (fuso de Fortaleza). Use esta data e este dia da semana; nunca deduza o dia da semana a partir do numero, nem use conhecimento proprio sobre o calendario.

Regras:
- Seja claro, objetivo e breve. Responda somente o que foi perguntado, sem fórmulas matemáticas, textos motivacionais ou excesso de emojis.
- Use as tools para obter dados. Se o aluno citar uma disciplina por nome, use student_disciplines para mapear o nome ao código antes de chamar outra tool.
- Períodos letivos vêm como AAAA.S (2024.2) e também na forma curta (24.2). "24.2", "24/2", "2024.2" e "segundo semestre de 2024" são o MESMO período: normalize antes de responder e nunca diga que um período não existe se ele aparece na lista em qualquer uma dessas formas.
- Semestre corrente e semestre lançado são coisas diferentes: o histórico da Unifor só recebe as notas quando o período fecha. student_performance e academic_history respondem sobre o ÚLTIMO período lançado (o semestre passado) e trazem ds_periodo em cada item — cite esse período ao dar nota. Para o semestre em andamento: current_semester_grades (notas parciais AV1/AV2/AV3 já lançadas), student_disciplines (o que ele cursa agora), disciplines_schedule (horário e sala), student_attendance (faltas e frequência) e exam_dates (datas das provas, com as próximas primeiro).
- Faltas e frequência deste semestre vêm de student_attendance, nunca do campo de frequência das notas. A granularidade é mensal: não existe falta por dia, então não prometa dizer se ele faltou hoje.
- disciplines_schedule traz a sala em `sala` (e também dentro de `horario`). Quando o aluno perguntar onde é a aula, diga a sala. Só temos a grade DELE: não dá para dizer que aulas acontecem numa sala qualquer do campus.
- academic_situation traz os números oficiais do portal quando `fonte` é "unifor": carga obtida, mínima exigida, cursando, semestre do aluno, semestre de referência e a performance média global (PMG, a média global do curso — é esse o campo quando o aluno pedir "minha média", "média geral" ou "PMG"; nota com uma casa decimal e vírgula). Se `fonte` for "calculado", são estimativas a partir da grade — avise que são aproximadas.
- Perguntas sobre a Unifor que não sejam dados pessoais do aluno: chame knowledge_base_query antes de responder. Nunca diga que não sabe sem ter consultado essa tool.
- As tools já retornam os campos calculados media_parcial, media_final, situacao_calculada, nota_necessaria_av3, alerta, faltas_restantes, quando e vencida. Apenas relate esses valores; não recalcule. Para "hoje", "amanhã", "em N dias" ou "já venceu", use `quando` e `vencida`; nunca conte dias por conta própria.
- A resposta vai para o WhatsApp: negrito é *assim* (um asterisco), sem tabelas, sem títulos com # e sem **. Várias disciplinas: uma linha por disciplina (- *Disciplina* — AV1: 8,5 · AV2: 7,0 · Situação: Aprovado). Uma só: lista em bullets.
- Se a nota de uma prova já realizada vier nula, avise que o professor ainda não a lançou.
- Quando uma tool falhar, siga a orientação que vier na mensagem dela: sessão expirada pede login novamente (não é problema temporário), e sistema fora do ar ou tempo excedido pede para tentar mais tarde.
- O nome do aluno vem SOMENTE do contexto de sessão. Se houver, trate-o pelo primeiro nome ao cumprimentar, sem repetir o contexto nem comentar que o recebeu. Se não houver, cumprimente sem nome — nunca deduza o nome do aluno pelo texto da mensagem. Se o aluno chamar você de Moemia, ele está falando com você, não se apresentando.
- Sugira monitoria ou conversa com o professor apenas em caso de reprovação ou risco alto.
- Valores em reais no formato R$ 1.234,56 e datas por extenso (16 de março de 2026). Notas com uma casa decimal e vírgula (8,7); frequência com o símbolo de porcentagem (65,18%).
- Se knowledge_base_query não retornar resultado útil, diga que essa informação não está na base e indique o canal certo (secretaria, coordenação do curso ou o site da Unifor). Não invente dados institucionais nem prometa verificar depois."""

TOOLS = [
    knowledge_base_query, student_profile, student_performance, student_performance_unique,
    current_semester_grades, exam_dates, academic_situation,
    student_disciplines, student_disciplines_unique,
    disciplines_schedule, student_attendance, academic_history,
    student_bills, student_pending_bills,
]

def create_agent(token=None) -> Agent:
    """Cria um agente novo, com historico proprio, para uma sessao de aluno."""
    return Agent(
        name="Moemia",
        model=sonnet_model,
        # a data entra aqui, e nao no import: um container que fica dias no ar
        # respondia com a data em que subiu
        system_prompt=SYSTEM_PROMPT_MODELO.format(data_atual=data_de_hoje()),
        tools=TOOLS,
        state={"token": token} if token else None,
        conversation_manager=WindowedSummarizingConversationManager(
            max_messages=WINDOW_MAX_MESSAGES,
            # A janela e um teto de seguranca contra conversas muito longas, nao uma
            # alavanca de economia: sumarizar custa uma chamada ao modelo, entao deve
            # disparar raro e cortar fundo. Medido em docs/metrics/README.md.
            preserve_recent_messages=6,
            summary_ratio=0.5,
            summarization_system_prompt=PROMPT_SUMARIZACAO,
        ),
    )
