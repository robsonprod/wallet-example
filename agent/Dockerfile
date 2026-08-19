# Build context = raiz do repo (ver docker-compose.yml), porque este servico
# inicia o mcp-server/server.py como subprocesso (stdio) e precisa dele na imagem.
FROM python:3.12-slim
WORKDIR /app

COPY mcp-server/requirements.txt mcp-server/requirements.txt
COPY agent/requirements.txt agent/requirements.txt
RUN pip install --no-cache-dir -r mcp-server/requirements.txt -r agent/requirements.txt

COPY mcp-server/ mcp-server/
COPY agent/ agent/

WORKDIR /app/agent
EXPOSE 8000
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
