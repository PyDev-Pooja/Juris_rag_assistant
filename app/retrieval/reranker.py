# app/retrieval/reranker.py

from typing import List, Dict, Any
from sentence_transformers import CrossEncoder


class ContextReranker:
    _instance = None

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model = CrossEncoder(model_name)

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def rerank(self, query: str, candidates: List[Dict[str, Any]], top_k: int = 3) -> List[Dict[str, Any]]:
        if not candidates:
            return []

        pairs = [[query, c["payload"]["content"]] for c in candidates]
        scores = self.model.predict(pairs)

        reranked = []
        for idx, score in enumerate(scores):
            reranked.append({
                "rerank_score": float(score),
                "payload": candidates[idx]["payload"]
            })

        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)
        return reranked[:top_k]