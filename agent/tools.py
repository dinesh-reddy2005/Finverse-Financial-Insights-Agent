import json
import os
import re
from typing import Optional

from langchain_core.tools import tool


@tool
def search_finverse_knowledge(question: str) -> str:
    """Search the existing Finverse project PDF knowledge base in Supabase.

    Use for questions about Finverse architecture, roles, project documentation,
    security policies, RAG design, and documented project concepts.
    """
    question = question.strip()
    if not question:
        return "Please provide a question to search."
    try:
        # Reuse the project's existing Supabase vector-store configuration.
        from src.config import retriever
        docs = retriever.invoke(question)
        if not docs:
            return "No relevant Finverse documentation was retrieved."
        chunks = []
        for i, doc in enumerate(docs[:4], 1):
            body = (doc.page_content or "").strip()
            if body:
                chunks.append(f"[Retrieved passage {i}]\n{body[:3500]}")
        return "\n\n".join(chunks) if chunks else "Retrieved documents contained no text."
    except Exception as exc:
        return (
            "RAG search is unavailable. Check SUPABASE_URL, SUPABASE_KEY, "
            "the documents table, match_documents RPC, and embedding configuration. "
            f"Technical detail: {type(exc).__name__}: {exc}"
        )


@tool
def query_financial_data(metric: str, table: Optional[str] = None) -> str:
    """Run a predefined read-only financial analytics query against MySQL.

    Supported metrics: transaction_count, total_amount, fraud_flag_count,
    customer_count, merchant_breakdown, table_overview.
    Optional table must be one of customers, transactions, merchants, branches.
    This tool never accepts arbitrary SQL and never modifies data.
    """
    metric = metric.strip().lower()
    allowed_tables = {"customers", "transactions", "merchants", "branches"}
    if table:
        table = table.strip().lower()
        if table not in allowed_tables:
            return f"Table not allowed. Choose from: {', '.join(sorted(allowed_tables))}."
    if metric not in {
        "transaction_count", "total_amount", "fraud_flag_count",
        "customer_count", "merchant_breakdown", "table_overview"
    }:
        return "Unsupported metric. Supported metrics: transaction_count, total_amount, fraud_flag_count, customer_count, merchant_breakdown, table_overview."

    required = ["MYSQL_HOST", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DATABASE"]
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        return "MySQL is not configured. Add " + ", ".join(missing) + " to the project .env file."

    try:
        import mysql.connector
        conn = mysql.connector.connect(
            host=os.environ["MYSQL_HOST"],
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.environ["MYSQL_USER"],
            password=os.environ["MYSQL_PASSWORD"],
            database=os.environ["MYSQL_DATABASE"],
            connection_timeout=8,
        )
        cur = conn.cursor(dictionary=True)
        cur.execute("SET SESSION TRANSACTION READ ONLY")
        cur.execute("START TRANSACTION READ ONLY")
        cur.execute(
            "SELECT TABLE_NAME, COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = %s AND TABLE_NAME IN "
            "('customers','transactions','merchants','branches') "
            "ORDER BY TABLE_NAME, ORDINAL_POSITION",
            (os.environ["MYSQL_DATABASE"],),
        )
        schema_rows = cur.fetchall()
        schema = {}
        for row in schema_rows:
            schema.setdefault(row["TABLE_NAME"], []).append(row["COLUMN_NAME"])

        if metric == "table_overview":
            result = {name: cols for name, cols in schema.items()}
            cur.close()
            conn.close()
            return "Available allow-listed schema (table and columns):\n" + json.dumps(result, indent=2)

        def pick(table_name, candidates):
            cols = schema.get(table_name, [])
            low = {c.lower(): c for c in cols}
            return next((low[c.lower()] for c in candidates if c.lower() in low), None)

        if metric == "customer_count":
            t = "customers"
            if t not in schema:
                answer = "The allow-listed customers table was not found."
            else:
                cur.execute("SELECT COUNT(*) AS value FROM `customers`")
                answer = f"Customer row count: {cur.fetchone()['value']}"

        elif metric in {"transaction_count", "total_amount", "fraud_flag_count"}:
            t = "transactions"
            if t not in schema:
                answer = "The allow-listed transactions table was not found."
            elif metric == "transaction_count":
                cur.execute("SELECT COUNT(*) AS value FROM `transactions`")
                answer = f"Transaction row count: {cur.fetchone()['value']}"
            elif metric == "total_amount":
                amount_col = pick(t, ["amount", "transaction_amount", "txn_amount", "total_amount"])
                if not amount_col:
                    answer = "Could not identify an amount column. Available columns: " + ", ".join(schema[t])
                else:
                    cur.execute(f"SELECT COALESCE(SUM(`{amount_col}`),0) AS value FROM `transactions`")
                    answer = f"Sum of `{amount_col}` across transactions: {cur.fetchone()['value']}"
            else:
                fraud_col = pick(t, ["is_fraud", "fraud_flag", "is_fraudulent", "fraud"])
                if not fraud_col:
                    answer = "Could not identify a fraud flag column. Available columns: " + ", ".join(schema[t])
                else:
                    cur.execute(
                        f"SELECT COUNT(*) AS value FROM `transactions` "
                        f"WHERE LOWER(CAST(`{fraud_col}` AS CHAR)) IN "
                        "('1','true','yes','fraud','flagged')"
                    )
                    answer = f"Rows with a positive fraud flag in `{fraud_col}`: {cur.fetchone()['value']} (a flag is not proof of fraud)."

        elif metric == "merchant_breakdown":
            t = "transactions"
            merchant_col = pick(t, ["merchant_id", "merchant", "merchant_name", "merchant_category", "category"])
            if t not in schema or not merchant_col:
                answer = "Could not identify a merchant field in transactions. Run table_overview to inspect available columns."
            else:
                cur.execute(
                    f"SELECT `{merchant_col}` AS merchant_group, COUNT(*) AS transaction_count "
                    f"FROM `transactions` GROUP BY `{merchant_col}` "
                    "ORDER BY transaction_count DESC LIMIT 15"
                )
                answer = "Merchant/category transaction counts:\n" + json.dumps(cur.fetchall(), default=str, indent=2)

        cur.close()
        conn.close()
        return answer
    except Exception as exc:
        return f"MySQL analytics failed: {type(exc).__name__}: {exc}. Verify connectivity, credentials, database name, and schema."


@tool
def create_financial_report(title: str, findings: str) -> str:
    """Format already-retrieved Finverse findings into a concise Markdown report.

    Pass actual tool outputs in findings. Do not invent numbers or conclusions.
    """
    title = title.strip() or "Finverse Financial Insights"
    findings = findings.strip()
    if not findings:
        return "Report not created: provide findings from the RAG or MySQL tools."
    return (
        f"# {title}\n\n"
        f"**Generated by:** Finverse Financial Insights Agent\n\n"
        f"## Findings\n\n{findings}\n\n"
        "## Data and interpretation note\n\n"
        "- Figures reflect only the data returned by the connected source at query time.\n"
        "- A fraud flag is an indicator for review, not a confirmed fraud determination.\n"
        "- This report is analytical support, not investment advice.\n"
    )


TOOLS = [search_finverse_knowledge, query_financial_data, create_financial_report]
