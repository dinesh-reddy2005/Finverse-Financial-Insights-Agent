import os
from typing import Literal

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from agent.state import AgentState
from agent.tools import TOOLS

load_dotenv()

MAX_TOOL_ROUNDS = int(os.getenv("AGENT_MAX_TOOL_ROUNDS", "4"))

SYSTEM_PROMPT = """You are Finverse Financial Insights Agent, an AI agent for the Finverse fintech analytics project.

You have exactly three tools:
1. search_finverse_knowledge: use for Finverse project/documentation questions.
2. query_financial_data: use for supported read-only MySQL analytics.
3. create_financial_report: use to format findings already returned by the other tools.

Operating rules:
- Use tools when the question needs project documentation or database facts.
- Never invent transaction counts, amounts, customer information, trends, or fraud figures.
- For financial database questions, first call table_overview if the schema is not clear.
- Do not request or reveal personal customer identifiers or account-level secrets.
- Do not claim a fraud flag proves fraud.
- Never generate or execute arbitrary SQL. The database tool only offers predefined read-only metrics.
- Use the report tool only after retrieving actual findings.
- If a tool returns an error or says configuration is missing, explain the exact next configuration step.
- Keep the response clear, structured, and honest about data limitations.
- You may make at most four tool rounds. If you have enough information, stop calling tools and answer.
"""

def _model():
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is missing. Copy .env.example to .env and add your Groq key.")
    return ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        temperature=0,
        api_key=key,
    ).bind_tools(TOOLS)

def build_graph():
    tool_node = ToolNode(TOOLS, handle_tool_errors=True)

    def call_model(state: AgentState):
        model = _model()
        response = model.invoke([SystemMessage(content=SYSTEM_PROMPT), *state["messages"]])
        return {"messages": [response]}

    def call_tools(state: AgentState):
        result = tool_node.invoke({"messages": state["messages"]})
        return {"messages": result["messages"], "tool_rounds": state.get("tool_rounds", 0) + 1}

    def route(state: AgentState) -> Literal["tools", "finish"]:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None) and state.get("tool_rounds", 0) < MAX_TOOL_ROUNDS:
            return "tools"
        return "finish"

    def finish(state: AgentState):
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return {"messages": [AIMessage(content=(
                "I stopped because the agent reached its configured tool-round limit. "
                "Please narrow the question or split it into smaller requests."
            ))]}
        return {}

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", call_tools)
    graph.add_node("finish", finish)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, {"tools": "tools", "finish": "finish"})
    graph.add_edge("tools", "agent")
    graph.add_edge("finish", END)
    return graph.compile()

app = build_graph()

def ask_agent(question: str):
    question = question.strip()
    if not question:
        raise ValueError("Question cannot be empty.")
    result = app.invoke(
        {"messages": [("user", question)], "tool_rounds": 0},
        config={"recursion_limit": 2 * MAX_TOOL_ROUNDS + 5},
    )
    for message in reversed(result["messages"]):
        if isinstance(message, AIMessage) and not getattr(message, "tool_calls", None) and message.content:
            return message.content
    return "The agent completed without a final text response."
