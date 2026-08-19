"""
MCP Server para a Wallet Core.

Este processo NAO tem nenhuma inteligencia. Ele so anuncia, via protocolo MCP,
quais operacoes (tools) estao disponiveis na wallet-core (API Kotlin/Ktor) e
executa a chamada HTTP correspondente quando um cliente MCP (o agente) pede.

Rode com: python server.py
Ele fala MCP via stdio (stdin/stdout) - por isso todo log de debug vai para
stderr, nunca para stdout (que e reservado ao protocolo).
"""

import os
import sys
import httpx
from mcp.server.fastmcp import FastMCP

WALLET_API_BASE = os.environ.get("WALLET_API_BASE", "http://localhost:8080")

mcp = FastMCP("wallet-mcp-server")


def log(msg: str) -> None:
    print(f"[mcp-server] {msg}", file=sys.stderr, flush=True)


def _client() -> httpx.Client:
    return httpx.Client(base_url=WALLET_API_BASE, timeout=10.0)


@mcp.tool()
def create_account(owner_name: str) -> dict:
    """Cria uma nova conta na carteira digital para o dono informado."""
    log(f"create_account(owner_name={owner_name!r})")
    with _client() as c:
        r = c.post("/accounts", json={"ownerName": owner_name})
        r.raise_for_status()
        return r.json()


@mcp.tool()
def list_accounts() -> list:
    """Lista todas as contas existentes na carteira."""
    log("list_accounts()")
    with _client() as c:
        r = c.get("/accounts")
        r.raise_for_status()
        return r.json()


@mcp.tool()
def get_balance(account_id: str) -> dict:
    """Consulta o saldo (em centavos) de uma conta pelo id."""
    log(f"get_balance(account_id={account_id!r})")
    with _client() as c:
        r = c.get(f"/accounts/{account_id}")
        r.raise_for_status()
        return r.json()


@mcp.tool()
def deposit(account_id: str, amount_cents: int) -> dict:
    """Deposita um valor (em centavos) na conta informada."""
    log(f"deposit(account_id={account_id!r}, amount_cents={amount_cents})")
    with _client() as c:
        r = c.post(f"/accounts/{account_id}/deposit", json={"amountCents": amount_cents})
        r.raise_for_status()
        return r.json()


@mcp.tool()
def withdraw(account_id: str, amount_cents: int) -> dict:
    """Saca um valor (em centavos) da conta informada."""
    log(f"withdraw(account_id={account_id!r}, amount_cents={amount_cents})")
    with _client() as c:
        r = c.post(f"/accounts/{account_id}/withdraw", json={"amountCents": amount_cents})
        r.raise_for_status()
        return r.json()


@mcp.tool()
def transfer(from_account_id: str, to_account_id: str, amount_cents: int) -> dict:
    """Transfere um valor (em centavos) entre duas contas."""
    log(f"transfer(from={from_account_id!r}, to={to_account_id!r}, amount_cents={amount_cents})")
    with _client() as c:
        r = c.post(
            f"/accounts/{from_account_id}/transfer",
            json={"toAccountId": to_account_id, "amountCents": amount_cents},
        )
        r.raise_for_status()
        return r.json()


@mcp.tool()
def list_transactions(account_id: str) -> list:
    """Lista o historico de transacoes de uma conta."""
    log(f"list_transactions(account_id={account_id!r})")
    with _client() as c:
        r = c.get(f"/accounts/{account_id}/transactions")
        r.raise_for_status()
        return r.json()


if __name__ == "__main__":
    log("iniciando servidor MCP (stdio) - aguardando conexao de um cliente MCP...")
    mcp.run(transport="stdio")
