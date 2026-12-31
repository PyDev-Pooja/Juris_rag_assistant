# app/retrieval/bm25_retriever.py

import re
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi


class BM25Retriever:
    def __init__(self):
        self.bm25: BM25Okapi = None
        self.corpus_chunks: List[Dict[str, Any]] = []

    def _tokenize(self, text: str) -> List[str]:
        """Tokenizes text while preserving alphanumeric legal section codes."""
        return re.findall(r"\b\w+\b", text.lower())

    def index_chunks(self, chunks: List[Dict[str, Any]]):
        """Builds or refreshes the BM25 inverted index."""
        self.corpus_chunks = chunks
        tokenized_corpus = [self._tokenize(chunk.get("content", "")) for chunk in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def search(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """Scores and returns top matching chunks for the query."""
        if not self.bm25 or not self.corpus_chunks:
            return []

        query_tokens = self._tokenize(query)
        scores = self.bm25.get_scores(query_tokens)

        scored = [
            {"score": float(score), "payload": self.corpus_chunks[idx]}
            for idx, score in enumerate(scores)
            if score > 0
        ]
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]