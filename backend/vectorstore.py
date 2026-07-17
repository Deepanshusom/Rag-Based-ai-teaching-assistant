"""backend/vectorstore.py — ChromaDB vector store with hybrid retrieval"""

from pathlib import Path
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_community.embeddings import HuggingFaceEmbeddings
from backend.config import settings

COLLECTION_NAME = "lecture_chunks"


def get_embedding_function():
    return HuggingFaceEmbeddings(
        model_name=settings.embedding_model,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def get_chroma_client() -> chromadb.PersistentClient:
    path = Path(settings.chroma_path).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(
        path=str(path),
        settings=ChromaSettings(anonymized_telemetry=False),
    )


def get_collection(client: chromadb.PersistentClient = None):
    if client is None:
        client = get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def add_chunks(chunks: List[str], metadatas: List[Dict], ids: List[str]):
    """Embed and store chunks into ChromaDB."""
    ef      = get_embedding_function()
    client  = get_chroma_client()
    col     = get_collection(client)
    embeddings = ef.embed_documents(chunks)
    col.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return len(chunks)


def hybrid_retrieve(query: str, top_k: int = None) -> List[Dict[str, Any]]:
    """
    Hybrid retrieval:
      1. Dense (semantic) search via ChromaDB cosine similarity
      2. Sparse (keyword) re-rank using BM25-style term overlap score
      3. Combine scores and return top_k results
    """
    if top_k is None:
        top_k = settings.top_k

    ef     = get_embedding_function()
    client = get_chroma_client()
    col    = get_collection(client)

    # ── Dense retrieval (fetch 3× to allow re-ranking) ────────────────────────
    q_embedding = ef.embed_query(query)
    n_fetch     = min(top_k * 3, col.count() or 1)

    results = col.query(
        query_embeddings=[q_embedding],
        n_results=n_fetch,
        include=["documents", "metadatas", "distances"],
    )

    docs      = results["documents"][0]
    metas     = results["metadatas"][0]
    distances = results["distances"][0]

    if not docs:
        return []

    # ── Sparse re-rank (term overlap) ─────────────────────────────────────────
    query_terms = set(query.lower().split())

    def keyword_score(text: str) -> float:
        terms = set(text.lower().split())
        if not terms:
            return 0.0
        return len(query_terms & terms) / len(query_terms | terms)

    combined = []
    for doc, meta, dist in zip(docs, metas, distances):
        dense_score   = 1 - dist                    # cosine sim (higher = better)
        sparse_score  = keyword_score(doc)
        hybrid_score  = 0.7 * dense_score + 0.3 * sparse_score
        combined.append({
            "text":         doc,
            "metadata":     meta,
            "dense_score":  round(dense_score, 4),
            "sparse_score": round(sparse_score, 4),
            "score":        round(hybrid_score, 4),
        })

    combined.sort(key=lambda x: x["score"], reverse=True)
    return combined[:top_k]


def collection_count() -> int:
    try:
        return get_collection().count()
    except Exception:
        return 0
