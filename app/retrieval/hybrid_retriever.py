# app/retrieval/hybrid_retriever.py

from typing import List, Dict, Any, Optional
from app.embeddings.embedding_model import TextEmbedder
from app.vectorstore.qdrant_store import QdrantVectorStore
from app.retrieval.bm25_retriever import BM25Retriever


class HybridRetriever:
    def __init__(self, rrf_k: int = 60):
        self.rrf_k = rrf_k
        self.embedder = TextEmbedder.get_instance()
        self.vector_store = QdrantVectorStore()
        self.bm25 = BM25Retriever()

    def index_corpus(self, chunks: List[Dict[str, Any]]):
        """Initializes the sparse BM25 index with available chunks."""
        self.bm25.index_chunks(chunks)

    def _reciprocal_rank_fusion(
        self,
        dense_hits: List[Dict[str, Any]],
        sparse_hits: List[Dict[str, Any]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        scores: Dict[str, float] = {}
        payload_map: Dict[str, Dict[str, Any]] = {}

        # Dense scoring
        for rank, item in enumerate(dense_hits, 1):
            chunk_id = item["payload"]["chunk_id"]
            payload_map[chunk_id] = item["payload"]
            scores[chunk_id] = scores.get(chunk_id, 0.0) + (1.0 / (self.rrf_k + rank))

        # Sparse scoring
        for rank, item in enumerate(sparse_hits, 1):
            chunk_id = item["payload"]["chunk_id"]
            payload_map[chunk_id] = item["payload"]
            scores[chunk_id] = scores.get(chunk_id, 0.0) + (1.0 / (self.rrf_k + rank))

        fused = [
            {"chunk_id": cid, "score": score, "payload": payload_map[cid]}
            for cid, score in scores.items()
        ]
        fused.sort(key=lambda x: x["score"], reverse=True)
        return fused[:top_k]

    def retrieve(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        # 1. Dense search
        query_vector = self.embedder.embed_query(query)
        dense_hits = self.vector_store.search(query_vector=query_vector, limit=top_k)

        # 2. Sparse search
        sparse_hits = self.bm25.search(query=query, top_k=top_k)

        # 3. Fuse lists
        return self._reciprocal_rank_fusion(dense_hits, sparse_hits, top_k=top_k)