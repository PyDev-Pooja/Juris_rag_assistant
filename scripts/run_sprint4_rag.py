# scripts/run_sprint4_rag.py

import json
from pathlib import Path

from app.embeddings.embedding_model import TextEmbedder
from app.vectorstore.qdrant_store import QdrantVectorStore
from app.retrieval.bm25_retriever import BM25Retriever
from app.retrieval.hybrid_retriever import HybridRetriever
from app.retrieval.reranker import ContextReranker
from app.retrieval.query_rewriter import QueryRewriter
from app.rag.chain import RAGChain


def test_grounded_rag(query: str):
    print("\n" + "=" * 80)
    print(f"TEST QUERY: \"{query}\"")
    print("=" * 80)

    # 1. Query Normalization
    rewriter = QueryRewriter()
    expanded_query = rewriter.rewrite(query)

    # 2. Hybrid Retrieval
    chunks = []
    for cf in Path("output").glob("*_chunks.json"):
        with open(cf, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                chunks.extend(data)

    store = QdrantVectorStore()
    embedder = TextEmbedder.get_instance()
    query_vec = embedder.embed_query(expanded_query)
    dense_hits = store.search(query_vector=query_vec, limit=5)

    bm25 = BM25Retriever()
    bm25.index_chunks(chunks)
    sparse_hits = bm25.search(query=expanded_query, top_k=5)

    retriever = HybridRetriever(rrf_k=60)
    fused = retriever._reciprocal_rank_fusion(dense_hits, sparse_hits, top_k=5)

    reranker = ContextReranker.get_instance()
    top_chunks = reranker.rerank(query=expanded_query, candidates=fused, top_k=3)

    # 3. Grounded Chain
    chain = RAGChain()
    result = chain.run(query=expanded_query, reranked_chunks=top_chunks)

    print("\n[GROUNDED ANSWER]")
    print(result["answer"])

    print("\n[CITATIONS / TRACEABILITY]")
    if result["citations"]:
        for c in result["citations"]:
            print(f"  • Source: {c['file_name']} (Page {c['page_number']}) -> Chunk ID: {c['chunk_id']}")
    else:
        print(f"  • Status: Safely Refused / No Citations ({result.get('refusal_reason', 'Ungrounded')})")


if __name__ == "__main__":
    # Test 1: Grounded answer from IPC (Should return exact answer + Page 72 citation)
    test_grounded_rag("What is the punishment for murder under sec. 302 ipc?")

    # Test 2: Out of domain question (Should trigger evidence gatekeeper refusal)
    test_grounded_rag("What are the corporate tax regulations in Tokyo?")