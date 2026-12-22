import os
from typing import TypedDict

from dotenv import load_dotenv
from langgraph.graph import StateGraph
from openai import OpenAI

from rag import generate_answer, search_docs
from tools import create_ticket, trigger_n8n_webhook


GraphState = TypedDict(
    "GraphState",
    {
        "query": str,
        "docs": list,
        "decision": str,
        "response": str,
    },
    total=False,
)


def rag_node(state: GraphState):
    # Retrieve matching documents from the existing RAG function.
    docs = search_docs(state["query"])
    return {"docs": docs}


def supervisor_node(state: GraphState):
    # Ask the LLM supervisor whether to answer or escalate.
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY is missing. Add it to your .env file.")


    client = OpenAI()

    context = "\n\n".join(
        [f'Source: {doc["source"]}\n{doc["content"]}' for doc in state.get("docs", [])]
    )

    prompt = f"""
    You are a customer support supervisor.

Decide one of the following:
- answer → if context is enough
- escalate → if user is angry or frustrated
- out_of_scope → if question is unrelated to customer support

Rules:
- Only escalate if user is clearly angry
- If question is unrelated → out_of_scope
- If relevant and context exists → answer

Reply with ONE word only:
answer OR escalate OR out_of_scope

Query:
{state["query"]}

Context:
{context if context else "No context found"}
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "user", "content": prompt},
        ],
    )

    decision = (response.choices[0].message.content or "").strip().lower()

    # Keep the output safe and predictable for routing.
    if "escalate" in decision:
        decision = "escalate"
    elif "out_of_scope" in decision:
        decision = "out_of_scope"
    else:
        decision = "answer"

    return {"decision": decision}


def answer_node(state: GraphState):
    # Generate the final answer using the existing RAG function.
    response = generate_answer(state["query"], state.get("docs", []))
    return {"response": response}


def escalation_node(state: GraphState):
    # Create a ticket, notify n8n, and return the ticket number.
    ticket_id = create_ticket(state["query"])
    trigger_n8n_webhook(ticket_id, state["query"])
    return {"response": f"تم تحويل طلبك لفريق الدعم 👨‍💼 رقم التذكرة: {ticket_id}"}

def out_of_scope_node(state):
    return {
        "response": "أنا مختص فقط بالأسئلة الخاصة بالدعم (طلبات، شحن، استرجاع). حاول تسأل حاجة متعلقة بالخدمة 🙂"
    }


def route_decision(state: GraphState):
    # Route to the next step based on the supervisor decision.
    return state["decision"]


builder = StateGraph(GraphState)

builder.add_node("rag", rag_node)
builder.add_node("supervisor", supervisor_node)
builder.add_node("answer", answer_node)
builder.add_node("escalation", escalation_node)
builder.add_node("out_of_scope", out_of_scope_node)

builder.set_entry_point("rag")
builder.add_edge("rag", "supervisor")
builder.add_conditional_edges(
    "supervisor",
    route_decision,
    {
        "answer": "answer",
        "escalate": "escalation",
        "out_of_scope": "out_of_scope"
    },
)
builder.set_finish_point("answer")
builder.set_finish_point("escalation")
builder.set_finish_point("out_of_scope")
graph = builder.compile()
