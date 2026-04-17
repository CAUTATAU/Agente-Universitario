import boto3
import os
from dotenv import load_dotenv
load_dotenv()  # Carrega as variáveis de ambiente do arquivo .env

KNOWLEDGE_BASE_ID = os.getenv("KNOWLEDGE_BASE_ID")
AWS_REGION = os.getenv("AWS_REGION")

client = boto3.client("bedrock-agent-runtime", region_name=AWS_REGION)

def query_knowledge_base(query):
    try:
        print(f"DEBUG: Iniciando chamada para KB: {KNOWLEDGE_BASE_ID}") # Print de entrada
        response = client.retrieve(
            knowledgeBaseId=KNOWLEDGE_BASE_ID,
            retrievalQuery={"text": query}
        )
        results = response.get("retrievalResults", [])
        
        print(f"DEBUG: Buscando por '{query}'")
        print(f"DEBUG: Resultados encontrados: {len(results)}")
        
        contents = [r["content"]["text"] for r in results]
        return "\n\n\n".join(contents) if contents else "A base de conhecimento não retornou resultados para esta busca."
        
    except Exception as e:
        print(f"ERRO CRÍTICO NA TOOL: {str(e)}") # Isso vai imprimir o erro real (Ex: Credenciais, Timeout, ID inexistente)
        return f"Erro ao acessar a base de conhecimento: {str(e)}"