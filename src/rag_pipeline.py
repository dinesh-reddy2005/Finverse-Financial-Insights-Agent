from src.config import retriever
from src.chains import (
    intent_chain, contextualize_chain, document_answer_chain,
    history_answer_chain, general_chain,
)

FALLBACK_RESPONSE = (
    "I don't have sufficient information in the available Finverse knowledge base "
    "to answer this question."
)

def retrieve_documents(inputs):
    standalone = contextualize_chain.invoke({
        "input": inputs["input"],
        "chat_history": inputs.get("chat_history", []),
    })
    docs = retriever.invoke(standalone)
    context = "\n\n".join(d.page_content for d in docs if d.page_content)
    if not context.strip():
        return FALLBACK_RESPONSE
    return document_answer_chain.invoke({
        "input": standalone,
        "context": context,
        "role": inputs.get("role", "analyst"),
    })

def route_request(inputs):
    question = inputs["input"].strip()
    role = inputs.get("role", "analyst").strip().lower()
    if role not in {"admin", "analyst", "customer"}:
        return "Access denied. Invalid Finverse role."
    if not question:
        return "Please enter a question."
    history = inputs.get("chat_history", [])
    intent = intent_chain.invoke({"input": question, "chat_history": history}).strip().upper()
    if intent == "DOCUMENT":
        return retrieve_documents({**inputs, "chat_history": history})
    if intent == "HISTORY":
        return history_answer_chain.invoke({"input": question, "chat_history": history})
    return general_chain.invoke({"input": question, "chat_history": history})
