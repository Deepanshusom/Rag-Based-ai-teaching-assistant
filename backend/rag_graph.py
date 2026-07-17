"""
backend/rag_graph.py
LangGraph-powered RAG pipeline:

  [START]
     │
     ▼
 rewrite_query        ← LangChain LLM rewrites vague queries
     │
     ▼
 retrieve_chunks      ← Hybrid retrieval from ChromaDB
     │
     ▼
 grade_relevance      ← Filter out irrelevant chunks
     │
     ▼
 generate_answer      ← LLM generates answer with citations
     │
     ▼
  [END]
"""

import json
from typing import TypedDict, List, Dict, Any

from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, SystemMessage

from backend.config import settings
from backend.vectorstore import hybrid_retrieve


# ── LLM factory ──────────────────────────────────────────────────────────────

def get_llm():
    if settings.llm_provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.google_api_key,
            temperature=0.3,
        )
    elif settings.llm_provider == "mistral":
        from langchain_mistralai import ChatMistralAI
        return ChatMistralAI(
            model=settings.mistral_model,
            api_key=settings.mistral_api_key,
            temperature=0.3,
        )
    elif settings.llm_provider == "ollama":
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0.3,
        )
    else:
        raise ValueError(f"Unknown LLM provider: {settings.llm_provider}")


# ── Graph State ───────────────────────────────────────────────────────────────

class RAGState(TypedDict):
    original_query:  str
    rewritten_query: str
    chunks:          List[Dict[str, Any]]
    answer:          str
    sources:         List[Dict[str, Any]]


# ── Graph Nodes ───────────────────────────────────────────────────────────────

def rewrite_query(state: RAGState) -> RAGState:
    """Rewrite the user query to be more search-friendly."""
    llm   = get_llm()
    query = state["original_query"]

    system = (
        "You are a query rewriting assistant. Rewrite the user's question "
        "to be clearer and more specific for searching lecture transcripts. "
        "Return ONLY the rewritten query, nothing else."
    )
    response = llm.invoke([
        SystemMessage(content=system),
        HumanMessage(content=f"Original query: {query}"),
    ])
    rewritten = response.content.strip()
    return {**state, "rewritten_query": rewritten}


def retrieve_chunks(state: RAGState) -> RAGState:
    """Run hybrid retrieval using the rewritten query."""
    query  = state.get("rewritten_query") or state["original_query"]
    chunks = hybrid_retrieve(query, top_k=settings.top_k)
    return {**state, "chunks": chunks}


def grade_relevance(state: RAGState) -> RAGState:
    """Filter chunks that are not relevant to the query."""
    llm    = get_llm()
    query  = state["original_query"]
    chunks = state["chunks"]

    if not chunks:
        return state

    graded = []
    system = (
        "You are a relevance grader. Given a question and a text excerpt, "
        "respond with only 'yes' if the excerpt is relevant to the question, "
        "or 'no' if it is not."
    )
    for chunk in chunks:
        resp = llm.invoke([
            SystemMessage(content=system),
            HumanMessage(content=f"Question: {query}\n\nExcerpt: {chunk['text'][:400]}"),
        ])
        if "yes" in resp.content.strip().lower():
            graded.append(chunk)

    # Fall back to original chunks if everything was filtered
    return {**state, "chunks": graded if graded else chunks}


def generate_answer(state: RAGState) -> RAGState:
    """Generate a grounded answer with source citations."""
    llm    = get_llm()
    query  = state["original_query"]
    chunks = state["chunks"]

    if not chunks:
        return {
            **state,
            "answer":  "I could not find relevant information in the lecture materials to answer your question.",
            "sources": [],
        }

    context_parts = []
    for i, c in enumerate(chunks, 1):
        meta = c.get("metadata", {})
        src  = meta.get("source_file", "unknown")
        ts   = f"{meta.get('start_sec', 0):.0f}s–{meta.get('end_sec', 0):.0f}s"
        context_parts.append(f"[Source {i} | {src} | {ts}]\n{c['text']}")

    context = "\n\n---\n\n".join(context_parts)

    system = """You are an expert AI Teaching Assistant. Answer the student's \
question based ONLY on the provided lecture excerpts.

Rules:
- Be clear, educational, and concise.
- Reference sources by their [Source N] label.
- If the answer isn't in the excerpts, say so honestly.
- Use examples or analogies where helpful."""

    user_msg = f"Lecture excerpts:\n\n{context}\n\n---\n\nStudent question: {query}"

    response = llm.invoke([
        SystemMessage(content=system),
        HumanMessage(content=user_msg),
    ])

    sources = [
        {
            "source_file": c.get("metadata", {}).get("source_file", "unknown"),
            "start_sec":   c.get("metadata", {}).get("start_sec", 0),
            "end_sec":     c.get("metadata", {}).get("end_sec", 0),
            "score":       c.get("score", 0),
            "text":        c["text"][:300],
        }
        for c in chunks
    ]

    return {**state, "answer": response.content, "sources": sources}


# ── Build LangGraph ───────────────────────────────────────────────────────────

def build_rag_graph():
    graph = StateGraph(RAGState)

    graph.add_node("rewrite_query",   rewrite_query)
    graph.add_node("retrieve_chunks", retrieve_chunks)
    graph.add_node("grade_relevance", grade_relevance)
    graph.add_node("generate_answer", generate_answer)

    graph.set_entry_point("rewrite_query")
    graph.add_edge("rewrite_query",   "retrieve_chunks")
    graph.add_edge("retrieve_chunks", "grade_relevance")
    graph.add_edge("grade_relevance", "generate_answer")
    graph.add_edge("generate_answer", END)

    return graph.compile()


# Singleton compiled graph
rag_graph = build_rag_graph()


def run_rag(query: str) -> Dict[str, Any]:
    """Public interface — run the full RAG pipeline for a query."""
    result = rag_graph.invoke({
        "original_query":  query,
        "rewritten_query": "",
        "chunks":          [],
        "answer":          "",
        "sources":         [],
    })
    return {
        "answer":          result["answer"],
        "sources":         result["sources"],
        "rewritten_query": result["rewritten_query"],
    }
