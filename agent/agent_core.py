"""
Nucleo do agente, compartilhado pela CLI (agent.py) e pela API (api.py).

Contem o loop de raciocinio: pede uma resposta ao Claude, se ele decidir usar
uma tool, executa via MCP e devolve o resultado, repetindo ate o Claude dar
uma resposta final. Cada passo e emitido como um evento (dict) via async
generator, para quem estiver consumindo (terminal ou WebSocket) decidir como
mostrar.
"""

import asyncio
import json

from anthropic import Anthropic
from mcp import ClientSession

SYSTEM_PROMPT = """Voce e um assistente de uma carteira digital. Use as tools
disponiveis para consultar saldos, criar contas, depositar, sacar, transferir
e listar transacoes. Sempre confirme valores antes de executar operacoes que
movimentam dinheiro (deposit, withdraw, transfer). Responda em portugues,
de forma direta."""

MODEL = "claude-sonnet-5"


def mcp_tools_to_claude_format(mcp_tools) -> list:
    return [
        {
            "name": t.name,
            "description": t.description or "",
            "input_schema": t.inputSchema,
        }
        for t in mcp_tools
    ]


def extract_tool_result_text(call_result) -> str:
    parts = []
    for block in call_result.content:
        if hasattr(block, "text"):
            parts.append(block.text)
        else:
            parts.append(str(block))
    return "\n".join(parts) if parts else "(sem conteudo)"


async def run_agent_turn(session: ClientSession, client: Anthropic, tools: list, user_message: str):
    """Async generator. Yields events:
    {"type": "text", "content": str}
    {"type": "tool_call", "name": str, "args": dict}
    {"type": "tool_result", "name": str, "result": str}
    {"type": "done"}
    """
    messages = [{"role": "user", "content": user_message}]

    while True:
        response = await asyncio.to_thread(
            client.messages.create,
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=tools,
            messages=messages,
        )

        text_blocks = [b.text for b in response.content if b.type == "text"]
        if text_blocks:
            yield {"type": "text", "content": "\n".join(text_blocks)}

        tool_use_blocks = [b for b in response.content if b.type == "tool_use"]

        if response.stop_reason != "tool_use":
            yield {"type": "done"}
            break

        messages.append({"role": "assistant", "content": response.content})

        tool_results = []
        for block in tool_use_blocks:
            yield {"type": "tool_call", "name": block.name, "args": block.input}
            result = await session.call_tool(block.name, block.input)
            result_text = extract_tool_result_text(result)
            yield {"type": "tool_result", "name": block.name, "result": result_text}
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_text,
                }
            )

        messages.append({"role": "user", "content": tool_results})
