"""
Mesma logica de agent.py, exposta como servico HTTP/WebSocket para o
frontend Angular consumir.

Mantem UMA sessao MCP viva durante toda a vida do processo (o servidor MCP e
iniciado uma vez, no startup, e reaproveitado por todas as conversas) - isso
deixa claro que o "processo MCP" e uma coisa e "cada requisicao do usuario" e
outra.

Rode com: uvicorn api:app --reload --port 8000
Requer ANTHROPIC_API_KEY no ambiente.
"""

import os
import sys
from contextlib import AsyncExitStack, asynccontextmanager

from anthropic import Anthropic
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent_core import mcp_tools_to_claude_format, run_agent_turn

state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise RuntimeError("Defina a variavel de ambiente ANTHROPIC_API_KEY antes de rodar.")

    server_script = os.path.join(os.path.dirname(__file__), "..", "mcp-server", "server.py")
    server_params = StdioServerParameters(command=sys.executable, args=[server_script], env=dict(os.environ))

    async with AsyncExitStack() as stack:
        read, write = await stack.enter_async_context(stdio_client(server_params))
        session = await stack.enter_async_context(ClientSession(read, write))
        await session.initialize()
        mcp_tools = (await session.list_tools()).tools

        state["session"] = session
        state["tools"] = mcp_tools_to_claude_format(mcp_tools)
        state["tool_descriptions"] = [{"name": t.name, "description": t.description} for t in mcp_tools]
        state["client"] = Anthropic()

        yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/tools")
def list_tools():
    """Lista as tools MCP disponiveis - util pro frontend mostrar o que o agente pode fazer."""
    return state["tool_descriptions"]


@app.websocket("/ws/chat")
async def chat(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            payload = await websocket.receive_json()
            user_message = payload.get("message", "").strip()
            if not user_message:
                continue
            async for event in run_agent_turn(state["session"], state["client"], state["tools"], user_message):
                await websocket.send_json(event)
    except WebSocketDisconnect:
        pass
