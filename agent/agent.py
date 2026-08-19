"""
Agente (CLI) que usa a Wallet MCP Server como caixa de ferramentas.

Diferenca chave em relacao ao mcp-server:
  - o mcp-server so SABE FAZER (executa a tool que voce mandar).
  - este agente PENSA: recebe um pedido em linguagem natural, decide QUAIS
    tools chamar, em que ordem, olha o resultado e decide o proximo passo,
    ate ter uma resposta final para o usuario.

Rode com: python agent.py
Requer ANTHROPIC_API_KEY no ambiente.

Para usar pelo frontend Angular, use api.py (mesma logica, exposta via
WebSocket) em vez deste script.
"""

import asyncio
import json
import os
import sys

from anthropic import Anthropic
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from agent_core import mcp_tools_to_claude_format, run_agent_turn


def print_event(event: dict) -> None:
    if event["type"] == "text":
        print(f"\n--- Agente (texto) ---\n{event['content']}")
    elif event["type"] == "tool_call":
        print(f"\n--- Agente decidiu chamar a tool '{event['name']}' com args "
              f"{json.dumps(event['args'], ensure_ascii=False)} ---")
    elif event["type"] == "tool_result":
        print(f"Resultado da tool: {event['result']}")


async def main() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERRO: defina a variavel de ambiente ANTHROPIC_API_KEY antes de rodar.", file=sys.stderr)
        sys.exit(1)

    server_script = os.path.join(os.path.dirname(__file__), "..", "mcp-server", "server.py")
    server_params = StdioServerParameters(command=sys.executable, args=[server_script], env=dict(os.environ))

    client = Anthropic()

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            mcp_tools = (await session.list_tools()).tools
            tools = mcp_tools_to_claude_format(mcp_tools)

            print("Agente pronto. Tools disponiveis via MCP:")
            for t in mcp_tools:
                print(f"  - {t.name}: {t.description}")

            print("\nDigite um pedido (ex: 'cria uma conta para Rafael e deposita 5000 centavos').")
            print("Digite 'sair' para encerrar.\n")

            while True:
                try:
                    user_message = input("voce> ").strip()
                except EOFError:
                    break
                if not user_message:
                    continue
                if user_message.lower() in {"sair", "exit", "quit"}:
                    break
                async for event in run_agent_turn(session, client, tools, user_message):
                    print_event(event)


if __name__ == "__main__":
    asyncio.run(main())
