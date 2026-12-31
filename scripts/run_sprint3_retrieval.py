# scripts/run_sprint3_retrieval.py

import json
from pathlib import Path

from app.embeddings.embedding_model import TextEmbedder
from app.vectorstore.qdrant_store import QdrantVectorStore
from app.retrieval.bm25_retriever import BM25Retriever
from app.retrieval.hybrid_retriever import HybridRetriever
from app.retrieval.reranker import ContextReranker
from app.retrieval.query_rewriter import QueryRewriter


def run_hybrid_search(raw_query: str):
    print("=" * 80)
    print(f"RAW USER QUERY: \"{raw_query}\"")
    print("=" * 80)

    # 1. Query Normalization & Statutory Expansion
    rewriter = QueryRewriter()
    expanded_query = rewriter.rewrite(raw_query)
    print(f"\n[1] REWRITTEN QUERY: \"{expanded_query}\"")

    # 2. Load chunk corpus from output/ directory for BM25
    out_dir = Path("output")
    chunk_files = list(out_dir.glob("*_chunks.json"))
    if not chunk_files:
        print(f"Error: No '*_chunks.json' files found in '{out_dir.resolve()}'. Run Sprint 2 first.")
        return

    all_chunks = []
    for cf in chunk_files:
        with open(cf, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                all_chunks.extend(data)

    print(f"\n[2] LOADED CORPUS: {len(all_chunks)} total chunks across {len(chunk_files)} file(s).")

    # Initialize single vector store instance
    store = QdrantVectorStore()
    embedder = TextEmbedder.get_instance()

    # 3. Dense Vector Search (Qdrant)
    print("\n[3] RUNNING DENSE VECTOR SEARCH (Qdrant)...")
    query_vector = embedder.embed_query(expanded_query)
    dense_hits = store.search(query_vector=query_vector, limit=5)

    for i, hit in enumerate(dense_hits, 1):
        p = hit["payload"]
        print(f"  Dense Rank {i} | Cosine Score: {hit['score']:.4f} | Page: {p.get('page_number')} | Chunk: {p.get('chunk_id')}")

    # 4. Sparse Keyword Search (BM25)
    print("\n[4] RUNNING SPARSE KEYWORD SEARCH (BM25)...")
    bm25 = BM25Retriever()
    bm25.index_chunks(all_chunks)
    sparse_hits = bm25.search(query=expanded_query, top_k=5)

    for i, hit in enumerate(sparse_hits, 1):
        p = hit["payload"]
        print(f"  BM25 Rank {i}  | BM25 Score:   {hit['score']:.4f} | Page: {p.get('page_number')} | Chunk: {p.get('chunk_id')}")

    # 5. Reciprocal Rank Fusion (RRF)
    print("\n[5] HYBRID FUSION (Reciprocal Rank Fusion - RRF)...")
    retriever = HybridRetriever(rrf_k=60)
    fused_candidates = retriever._reciprocal_rank_fusion(dense_hits=dense_hits, sparse_hits=sparse_hits, top_k=6)

    for i, hit in enumerate(fused_candidates, 1):
        print(f"  Fused Rank {i} | RRF Score:    {hit['score']:.6f} | Chunk: {hit['chunk_id']}")

    # 6. Cross-Encoder Joint Reranking
    print("\n[6] CROSS-ENCODER RERANKING...")
    reranker = ContextReranker.get_instance()
    final_ranked = reranker.rerank(query=expanded_query, candidates=fused_candidates, top_k=3)

    print("\n" + "=" * 80)
    print("FINAL TOP-RANKED RETRIEVAL CONTEXT (Ready for LLM Generation)")
    print("=" * 80)
    for rank, item in enumerate(final_ranked, 1):
        payload = item["payload"]
        print(f"\n[Rank {rank}] Joint Rerank Score: {item['rerank_score']:.4f}")
        print(f"File: {payload.get('file_name')} | Page: {payload.get('page_number')} | Chunk ID: {payload.get('chunk_id')}")
        print(f"Text Snippet:\n{payload.get('content')[:250]}...")


if __name__ == "__main__":
    test_query = "What is the punishment for murder under sec. 302 ipc?"
    run_hybrid_search(test_query)