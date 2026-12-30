# Finverse Financial Insights Agent 

A Finverse-specific agent inspired by the *architecture pattern* of the public Pharma-AI-Agent project: a typed state, modular workflow nodes, structured database retrieval, LLM synthesis, and a small API surface. This is an independent fintech implementation and does not copy pharmaceutical datasets or medical logic.

## What it does

The LangGraph agent has three tools:

1. **Finverse RAG search** — reuses the existing `src.config.retriever` from the Finverse repository (Supabase `documents` table, `match_documents` RPC, all-MiniLM-L6-v2 embeddings).
2. **MySQL analytics** — read-only predefined metrics against the allow-listed `customers`, `transactions`, `merchants`, and `branches` tables. It introspects actual columns before using optional fields. It does not accept arbitrary SQL.
3. **Financial report generator** — formats retrieved findings; it does not make up numbers.

The agent has a maximum tool-round limit (`AGENT_MAX_TOOL_ROUNDS`, default 4), tool error handling, and a final stop message if it reaches the limit.

## Important integration note

This bundle includes the agent plus a compatible `src/` RAG integration. It can run as a separate project folder once you add your real Groq, Supabase, and MySQL credentials. It expects your Supabase `documents` table and `match_documents` RPC to already contain the Finverse PDF embeddings; ingestion is not repeated.

MySQL table names are allow-listed, but your exact column names may differ. The tool detects common amount, fraud, and merchant column names. Start with `table_overview` to inspect the real schema. No table or column values are fabricated.

## Setup (Windows PowerShell)

Run these commands from the extracted `finverse_agent_v05` folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-agent-v05.txt
```

If PowerShell blocks activation, use:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-agent-v05.txt
```

Copy `.env.example` to `.env`, then add your real credentials:
```powershell
Copy-Item .env.example .env
```

Fill in:
- `GROQ_API_KEY`
- `SUPABASE_URL` and `SUPABASE_KEY` (same values as your current Finverse RAG `.env`)
- MySQL host, port, username, password, and database name

Never commit `.env`.

## Run the CLI

```powershell
python main.py
```

Try:
- `Explain the Finverse project architecture using the knowledge base.`
- `Show me the available database tables and columns.`
- `How many transactions are in the database?`
- `What is the total transaction amount?`
- `Count transactions with a positive fraud flag.`
- `Create a report about the transaction count and total amount.`

## Run the API

```powershell
uvicorn api:app --reload
```
Open `http://127.0.0.1:8000/docs` and POST `/chat`:
```json
{"question":"Explain the Finverse RAG architecture."}
```

## Test

```powershell
pytest -q
```

The unit tests validate report formatting and input validation without requiring external credentials. Live RAG/MySQL integration must be tested with your own configured services.

## Tool contract and limitations

- `search_finverse_knowledge(question)` uses your existing Supabase retriever. It fails gracefully if credentials, the RPC, or the vector table are unavailable.
- `query_financial_data(metric, table)` only exposes predefined SELECT-only metrics. It does not expose raw SQL execution, updates, deletes, or inserts.
- `create_financial_report(title, findings)` only formats findings supplied by the agent.
- A fraud flag is not proof of fraud.
- The agent is an analytics assistant, not an investment advisor and not a source of personalized financial recommendations.
- Do not expose customer-level data in public demos. Keep access control and database least-privilege credentials in place before deployment.

## Architecture

```text
User
  |
  v
LangGraph Agent (Groq / openai/gpt-oss-20b)
  |-- Tool 1: Supabase Finverse RAG search
  |-- Tool 2: MySQL read-only analytics
  |-- Tool 3: Financial report formatter
  |
  v
Grounded response / tool error / step-limit response
```

## Reference inspiration

The public Pharma-AI-Agent repository demonstrates a useful pattern of separating agent state, workflow, domain nodes, database access, and the application entry point. This project applies that general architecture to Finverse's existing fintech knowledge base and database.

- Reference: https://github.com/bhaskarjyotisaha1/Pharma-AI-Agent
- Finverse base: https://github.com/dinesh-reddy2005/FinVerse-RAG-Chatbot
