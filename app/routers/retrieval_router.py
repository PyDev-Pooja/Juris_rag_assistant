# app/routers/retrieval_router.py

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from pathlib import Path
import json

from app.retrieval.query_rewriter import QueryRewriter
from app.embeddings.embedding_model import TextEmbedder
from app.vectorstore.qdrant_store import QdrantVectorStore
from app.retrieval.bm25_retriever import BM25Retriever
from app.retrieval.hybrid_retriever import HybridRetriever
from app.retrieval.reranker import ContextReranker

router = APIRouter(prefix="/retrieval", tags=["Retrieval"])


class QueryRequest(BaseModel):
    query: str = Field(..., example="What is the punishment for murder under sec. 302 ipc?")
    top_k: int = Field(default=3, ge=1, le=10)


class ChunkPayload(BaseModel):
    chunk_id: str
    file_name: str
    page_number: int
    content: str
    rerank_score: float


class RetrievalResponse(BaseModel):
    original_query: str
    rewritten_query: str
    total_candidates_found: int
    results: List[ChunkPayload]


# In-memory corpus cache for BM25
_cached_chunks: Optional[List[Dict[str, Any]]] = None


def get_all_chunks() -> List[Dict[str, Any]]:
    global _cached_chunks
    if _cached_chunks is not None:
        return _cached_chunks

    chunks = []
    out_dir = Path("output")
    for chunk_file in out_dir.glob("*_chunks.json"):
        with open(chunk_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                chunks.extend(data)

    _cached_chunks = chunks
    return chunks


@router.post("/search", response_model=RetrievalResponse)
async def hybrid_search_endpoint(request: QueryRequest):
    corpus = get_all_chunks()
    if not corpus:
        raise HTTPException(status_code=404, detail="No indexed chunks found. Ingest documents first.")

    # 1. Rewrite
    rewriter = QueryRewriter()
    expanded_query = rewriter.rewrite(request.query)

    # 2. Dense Vector Search
    embedder = TextEmbedder.get_instance()
    store = QdrantVectorStore()
    query_vector = embedder.embed_query(expanded_query)
    dense_hits = store.search(query_vector=query_vector, limit=request.top_k * 2)

    # 3. Sparse BM25 Search
    bm25 = BM25Retriever()
    bm25.index_chunks(corpus)
    sparse_hits = bm25.search(query=expanded_query, top_k=request.top_k * 2)

    # 4. RRF Fusion
    fusion = HybridRetriever(rrf_k=60)
    fused_candidates = fusion._reciprocal_rank_fusion(
        dense_hits=dense_hits,
        sparse_hits=sparse_hits,
        top_k=request.top_k * 2
    )

    # 5. Reranking
    reranker = ContextReranker.get_instance()
    reranked = reranker.rerank(query=expanded_query, candidates=fused_candidates, top_k=request.top_k)

    results = []
    for item in reranked:
        p = item["payload"]
        results.append(
            ChunkPayload(
                chunk_id=p.get("chunk_id", ""),
                file_name=p.get("file_name", ""),
                page_number=p.get("page_number", 1),
                content=p.get("content", ""),
                rerank_score=round(item["rerank_score"], 4)
            )
        )

    return RetrievalResponse(
        original_query=request.query,
        rewritten_query=expanded_query,
        total_candidates_found=len(fused_candidates),
        results=results
    )