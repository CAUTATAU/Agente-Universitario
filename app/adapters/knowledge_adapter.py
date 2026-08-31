import logging
import os

import boto3
from dotenv import load_dotenv

load_dotenv()  # Carrega as variáveis de ambiente do arquivo .env

logger = logging.getLogger(__name__)

KNOWLEDGE_BASE_ID = os.getenv("KNOWLEDGE_BASE_ID")
AWS_REGION = os.getenv("AWS_REGION")

client = boto3.client("bedrock-agent-runtime", region_name=AWS_REGION)

SEM_RESULTADO = "A base de conhecimento não retornou resultados para esta busca."


def query_knowledge_base(query):
    """Consulta a Knowledge Base do Bedrock. Devolve texto (não o envelope dos demais adapters)."""
    try:
        response = client.retrieve(
            knowledgeBaseId=KNOWLEDGE_BASE_ID,
            retrievalQuery={"text": query},
        )
        results = response.get("retrievalResults", [])
        logger.debug("KB %s: '%s' -> %d resultados", KNOWLEDGE_BASE_ID, query, len(results))

        contents = [r["content"]["text"] for r in results]
        return "\n\n\n".join(contents) if contents else SEM_RESULTADO

    except Exception as e:
        logger.error("Falha ao consultar a base de conhecimento: %s", e)
        return f"Erro ao acessar a base de conhecimento: {e}"
