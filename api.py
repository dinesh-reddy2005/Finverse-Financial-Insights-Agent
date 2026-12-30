from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from agent.graph import ask_agent

app = FastAPI(
    title="Finverse Financial Insights Agent",
    description="LangGraph agent with Finverse RAG, read-only MySQL analytics, and report generation.",
    version="0.5.0",
)

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)

@app.get("/")
def health():
    return {"status": "ok", "service": "Finverse Financial Insights Agent", "version": "0.5.0"}

@app.post("/chat")
def chat(request: ChatRequest):
    try:
        return {"answer": ask_agent(request.question)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent request failed: {type(exc).__name__}: {exc}")
