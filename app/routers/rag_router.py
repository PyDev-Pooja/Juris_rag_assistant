# app/routers/rag_router.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from pathlib import Path
import json

from app.embeddings.embedding_model import TextEmbedder
from app.vectorstore.qdrant_store import QdrantVectorStore
from app.retrieval.bm25_retriever import BM25Retriever
from app.retrieval.hybrid_retriever import HybridRetriever
from app.retrieval.reranker import ContextReranker
from app.retrieval.query_rewriter import QueryRewriter
from app.rag.chain import RAGChain
from app.rag.conversation_store import ConversationStore

router = APIRouter(prefix="/rag", tags=["RAG Assistant"])


class RAGQueryRequest(BaseModel):
    query: str = Field(..., example="What is the punishment for murder under sec. 302 ipc?")
    top_k: int = Field(default=3, ge=1, le=5)
    session_id: Optional[str] = None


class CitationItem(BaseModel):
    file_name: str
    page_number: int
    chunk_id: str
    content: str


class RAGQueryResponse(BaseModel):
    session_id: str
    query: str
    standalone_query: str
    answer: str
    is_grounded: bool
    refusal_reason: Optional[str] = None
    citations: List[CitationItem]


_cached_chunks = None


def get_cached_chunks():
    global _cached_chunks
    if _cached_chunks is not None:
        return _cached_chunks

    corpus = []
    for chunk_file in Path("output").glob("*_chunks.json"):
        with open(chunk_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                corpus.extend(data)
    _cached_chunks = corpus
    return corpus


@router.get("/sessions/{session_id}/history")
async def get_chat_history(session_id: str):
    """Returns chat message history for the requested session."""
    store = ConversationStore()
    return {"session_id": session_id, "messages": store.get_history(session_id)}


@router.post("/ask", response_model=RAGQueryResponse)
async def ask_rag_endpoint(request: RAGQueryRequest):
    corpus = get_cached_chunks()
    if not corpus:
        raise HTTPException(status_code=404, detail="No chunks indexed in knowledge base.")

    # 1. Manage Conversation Session
    conv_store = ConversationStore()
    session_id = request.session_id or conv_store.create_session()
    history = conv_store.get_history(session_id)

    # 2. Multi-turn reference resolution
    standalone_query = conv_store.condense_query_with_history(request.query, history)

    # 3. Query expansion
    rewriter = QueryRewriter()
    expanded_query = rewriter.rewrite(standalone_query)

    # 4. Dense + Sparse Hybrid Search
    store = QdrantVectorStore()
    embedder = TextEmbedder.get_instance()
    query_vec = embedder.embed_query(expanded_query)
    dense_hits = store.search(query_vector=query_vec, limit=request.top_k * 2)

    bm25 = BM25Retriever()
    bm25.index_chunks(corpus)
    sparse_hits = bm25.search(query=expanded_query, top_k=request.top_k * 2)

    # 5. RRF Fusion & Cross-Encoder Reranking
    retriever = HybridRetriever(rrf_k=60)
    fused = retriever._reciprocal_rank_fusion(dense_hits, sparse_hits, top_k=request.top_k * 2)

    reranker = ContextReranker.get_instance()
    top_candidates = reranker.rerank(query=expanded_query, candidates=fused, top_k=request.top_k)

    # 6. Grounded RAG Chain
    rag_chain = RAGChain()
    result = rag_chain.run(query=expanded_query, reranked_chunks=top_candidates)

    formatted_citations = [
        CitationItem(
            file_name=c.get("file_name", ""),
            page_number=c.get("page_number", 1),
            chunk_id=c.get("chunk_id", ""),
            content=c.get("content", "")
        )
        for c in result.get("citations", [])
    ]

    # 7. Record Turn to History
    conv_store.add_turn(session_id, role="user", content=request.query)
    conv_store.add_turn(
        session_id,
        role="assistant",
        content=result["answer"],
        citations=[c.dict() for c in formatted_citations]
    )

    return RAGQueryResponse(
        session_id=session_id,
        query=request.query,
        standalone_query=expanded_query,
        answer=result["answer"],
        is_grounded=result["is_grounded"],
        refusal_reason=result.get("refusal_reason"),
        citations=formatted_citations
    )