# estudo-id — Carteira Digital para estudar IA na prática

Projeto de estudo com 4 peças **independentes**, rodando em processos (ou
containers) separados, para você ver exatamente onde cada conceito de IA
vive e testar/debugar cada um isoladamente.

```
wallet-core/   -> Kotlin/Ktor. API REST "burra": contas, saldo, transações. ZERO IA aqui.
mcp-server/    -> Python. Expõe a API acima como "tools" via protocolo MCP.
agent/         -> Python + Claude API. O loop que RACIOCINA e decide quais tools chamar.
frontend/      -> Angular. Tela da carteira + chat visual com o agente (tool calls em tempo real).
```

---

## 1. O conceito central: MCP vs Agente

Essa é a confusão mais comum de quem está começando, então vale fixar antes
de entrar no código:

- **MCP (Model Context Protocol)** é só um **contrato de interface** — um
  "menu" de funções que um processo anuncia para quem quiser usar. O
  `mcp-server/server.py` **não pensa nada**. Ele não tem acesso a nenhum LLM.
  Ele só sabe: "se alguém me pedir para executar `deposit(account_id, amount)`,
  eu chamo a API Kotlin e devolvo o resultado". É burocrata, não estrategista.
- **Agente** é quem tem o **loop de raciocínio** (está em
  `agent/agent_core.py`, função `run_agent_turn`). Ele recebe um pedido em
  linguagem natural, manda pro Claude junto com a lista de tools disponíveis,
  e o Claude **decide** quais tools chamar, em que ordem, olha o resultado de
  cada uma e decide o próximo passo — até ter uma resposta final. **O agente é
  a única peça deste projeto que "pensa".**

### Quando cada um está "em uso" — exemplo passo a passo

Pedido do usuário: **"cria uma conta para o Rafael e deposita 50 reais"**

| Passo | Quem age | O que acontece |
|---|---|---|
| 1 | **Agente** | Recebe a frase, manda pro Claude junto com a lista de tools (`create_account`, `deposit`, ...). Isso é raciocínio: nada foi executado ainda. |
| 2 | **Agente** | Claude responde: "preciso chamar `create_account(owner_name="Rafael")`". Essa decisão É o agente funcionando. |
| 3 | **MCP** | O agente pede pro `mcp-server` executar `create_account`. O mcp-server só faz um `POST /accounts` na wallet-core e devolve o JSON. Nenhuma decisão aqui — só execução. |
| 4 | **wallet-core** | Cria a conta, devolve `{id, ownerName, balanceCents}`. Zero IA. |
| 5 | **Agente** | Recebe o resultado (agora tem o `id` da conta), e decide: "agora chamo `deposit(account_id=<id>, amount_cents=5000)`". De novo, raciocínio. |
| 6 | **MCP** | Executa `deposit` na wallet-core. Só execução. |
| 7 | **Agente** | Recebe o resultado e decide que já pode responder ao usuário: "Conta criada para o Rafael, saldo agora é R$ 50,00." |

Ou seja: **toda vez que alguém "decide o que fazer a seguir", é o Agente.
Toda vez que uma função é efetivamente executada, é o MCP entregando o
resultado.** No frontend (aba "Agente"), cada linha amarela (`tool_call`) é o
passo 2/5 acontecendo, e cada linha verde (`tool_result`) é o passo 3/6.

---

## 2. O que cada peça faz, função por função

### wallet-core (Kotlin/Ktor) — porta 8080

Sem IA. API REST comum, saldo em centavos (`Long`) pra evitar erro de ponto
flutuante com dinheiro.

| Arquivo | Responsabilidade |
|---|---|
| `WalletService.kt` | Regra de negócio: contas em memória, cria/deposita/saca/transfere, valida saldo insuficiente e valor inválido, grava histórico de transações. |
| `Application.kt` | Sobe o servidor Ktor, registra as rotas HTTP, converte exceptions de negócio em respostas HTTP (404/400/422), habilita CORS pro frontend Angular acessar. |
| `Models.kt` | DTOs serializáveis (`Account`, `Transaction`, requests/response). |

Endpoints:

| Método | Rota | Função |
|---|---|---|
| POST | `/accounts` | Cria conta (`{ownerName}`) |
| GET | `/accounts` | Lista todas as contas |
| GET | `/accounts/{id}` | Consulta uma conta |
| GET | `/accounts/{id}/transactions` | Histórico de transações da conta |
| POST | `/accounts/{id}/deposit` | Deposita (`{amountCents}`) |
| POST | `/accounts/{id}/withdraw` | Saca (`{amountCents}`) |
| POST | `/accounts/{id}/transfer` | Transfere (`{toAccountId, amountCents}`) |

### mcp-server (Python) — `mcp-server/server.py`

Roda via **stdio** (não escuta HTTP diretamente) — quem inicia esse
processo é o agente. Cada função abaixo é uma **tool MCP**, ou seja, algo
que o modelo de linguagem consegue "ver" e decidir chamar:

| Tool | O que faz | Chamada HTTP equivalente |
|---|---|---|
| `create_account(owner_name)` | Cria conta | `POST /accounts` |
| `list_accounts()` | Lista contas | `GET /accounts` |
| `get_balance(account_id)` | Consulta saldo | `GET /accounts/{id}` |
| `deposit(account_id, amount_cents)` | Deposita | `POST /accounts/{id}/deposit` |
| `withdraw(account_id, amount_cents)` | Saca | `POST /accounts/{id}/withdraw` |
| `transfer(from_account_id, to_account_id, amount_cents)` | Transfere | `POST /accounts/{id}/transfer` |
| `list_transactions(account_id)` | Histórico | `GET /accounts/{id}/transactions` |

Cada função tem uma docstring — é literalmente **essa docstring** que o
Claude lê para decidir se/quando chamar aquela tool. Mude a docstring, mude
o comportamento do agente, sem tocar em nenhuma linha de raciocínio.

### agent (Python + Claude API)

| Arquivo | Responsabilidade |
|---|---|
| `agent_core.py` | **O núcleo.** Função `run_agent_turn(session, client, tools, user_message)`: manda a conversa pro Claude, se ele pedir uma tool executa via MCP (`session.call_tool`) e devolve o resultado pro Claude, repete até a resposta final. É um *async generator* que emite eventos (`text`, `tool_call`, `tool_result`, `done`) — por isso dá pra plugar tanto num terminal quanto num WebSocket. |
| `agent.py` | CLI. Conecta no `mcp-server` via stdio, mostra as tools disponíveis, abre um prompt `voce>` no terminal e imprime cada evento do `run_agent_turn`. |
| `api.py` | Mesma lógica exposta como serviço web (FastAPI). No `lifespan` da aplicação, sobe o `mcp-server` **uma vez só** e mantém a sessão MCP viva durante a vida do processo. Expõe `GET /tools` (lista as tools pro frontend mostrar) e `WS /ws/chat` (o frontend manda uma mensagem, recebe de volta o stream de eventos do agente). |

### frontend (Angular) — porta 4200

| Arquivo | Responsabilidade |
|---|---|
| `core/wallet.service.ts` | Cliente HTTP da wallet-core (Kotlin). Puro CRUD, sem IA. |
| `core/agent.service.ts` | Cliente WebSocket do `agent/api.py`. Expõe um `Observable<AgentEvent>` — cada evento que chega vira uma linha no chat. |
| `features/wallet-dashboard/` | Tela de contas: criar conta, ver saldo, depositar/sacar/transferir, ver histórico. Fala só com a wallet-core. |
| `features/agent-chat/` | Chat com o agente. Mostra as tools disponíveis (via `GET /tools`) e, em tempo real, cada `tool_call`/`tool_result` que o agente emite — é a visualização do raciocínio acontecendo. |

---

## 3. Ainda não incluído (próximos passos combinados)

- **Skills**: pacotes de instruções/procedimento (ex: "skill de reconciliação
  de transações") que o agente carrega sob demanda, em vez de tools de ação.
- **Multi-agente + A2A/ACP**: um agente orquestrador delegando para um
  "agente de fraude" e um "agente de atendimento" especializados, cada um seu
  próprio processo, trocando mensagens via protocolo.
- **Prompt engineering**: variar `SYSTEM_PROMPT` em `agent/agent_core.py`
  (few-shot, chain-of-thought, structured output) e comparar o comportamento
  nos mesmos pedidos.

---

## 4. Como rodar

Duas formas: **Docker** (recomendado se você só quer ver funcionando, em
qualquer máquina, sem instalar Java/Python/Node) ou **local** (recomendado se
você quer debugar cada peça no seu editor).

### 4.1) Com Docker (mais simples)

Pré-requisitos: [Docker Desktop](https://www.docker.com/products/docker-desktop/)
instalado e rodando (Windows, Mac ou Linux).

```bash
git clone <este-repositorio>
cd estudo-id
cp .env.example .env
# edite .env e coloque sua ANTHROPIC_API_KEY (https://console.anthropic.com/)

docker compose up --build
```

Isso sobe os 3 serviços (wallet-core, agent-api, frontend) já conectados
entre si na rede interna do Docker. Abra `http://localhost:4200`.

Para parar: `Ctrl+C` ou `docker compose down` (em outro terminal).

> O `mcp-server` não aparece como serviço separado no `docker-compose.yml`
> de propósito: ele é iniciado *dentro* do container do `agent-api`, como
> subprocesso via stdio — exatamente como acontece rodando local. O
> Dockerfile do `agent` (`agent/Dockerfile`) usa a **raiz do repo** como
> contexto de build só para conseguir copiar `mcp-server/` pra dentro da
> imagem.

### 4.2) Local, sem Docker (para debugar cada peça)

Pré-requisitos:

- **Java 17+** (para o Gradle wrapper da wallet-core)
- **Python 3.10+** — real, não o atalho da Microsoft Store (veja nota abaixo)
- **Node.js 20+** (para o Angular)
- Uma chave de API em https://console.anthropic.com/

Abra 4 terminais:

**Terminal 1 — wallet-core (porta 8080)**
```bash
cd wallet-core
./gradlew run          # Linux/Mac
.\gradlew.bat run      # Windows
```

**Terminal 2 — mcp-server:** não precisa rodar sozinho — o `agent/api.py`
(ou `agent/agent.py`) inicia esse processo automaticamente via stdio. Só
instale as dependências:
```bash
cd mcp-server
python -m venv .venv
source .venv/bin/activate      # Linux/Mac
.venv\Scripts\activate         # Windows
pip install -r requirements.txt
```
Se quiser ver o mcp-server respondendo isoladamente, sem nenhum LLM
envolvido, use o Inspector web:
```bash
pip install "mcp[cli]"
mcp dev server.py
```

**Terminal 3 — agent-api (porta 8000)**
```bash
cd agent
python -m venv .venv
source .venv/bin/activate      # Linux/Mac
.venv\Scripts\activate         # Windows
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sua-chave-aqui   # Linux/Mac
$env:ANTHROPIC_API_KEY = "sua-chave-aqui" # Windows PowerShell
uvicorn api:app --reload --port 8000
```
(Alternativa sem frontend: `python agent.py` roda a mesma lógica como CLI.)

**Terminal 4 — frontend (porta 4200)**
```bash
cd frontend
npm install
npx ng serve
```

Abra `http://localhost:4200`.

### Testando cada peça isolada

```bash
# wallet-core sozinha
curl -X POST http://localhost:8080/accounts -H "Content-Type: application/json" -d '{"ownerName":"Rafael"}'

# mcp-server isolado (Inspector web, sem LLM)
cd mcp-server && mcp dev server.py

# agente via CLI, sem frontend
cd agent && python agent.py
```

---

## 5. Nota sobre Python no seu ambiente

Ao montar o projeto neste computador, detectei que só existe um stub
incompleto do Python instalado (`Python313` sem `python.exe`, e o
`python3.exe` da Microsoft Store é só um atalho pra instalar). Se você está
rodando local (não-Docker) e ver esse mesmo problema, instale o Python "de
verdade" em https://www.python.org/downloads/ (marque "Add python.exe to
PATH" no instalador). Rodando via Docker isso não importa — a imagem já traz
o Python certo.
