# Usamos a imagem slim para reduzir o custo de armazenamento no ECR
FROM python:3.11-slim

# Define variáveis de ambiente para o Python
# PYTHONDONTWRITEBYTECODE: Evita que o Python escreva arquivos .pyc
# PYTHONUNBUFFERED: Garante que os logs apareçam em tempo real no CloudWatch
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Instala dependências de sistema (opcional, caso suas libs precisem de compilação)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copia o requirements.txt para aproveitar o cache das camadas do Docker
COPY requirements.txt .

# Instala as dependências do projeto
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copia todo o conteúdo do projeto para o container
COPY . .

# Expõe a porta usada pela API (mesmo que o Agente não a use, não há problema)
EXPOSE 8000

# O comando default será a API, mas você vai sobrescrever isso no ECS para o Agente
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]