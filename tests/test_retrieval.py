# tests/test_retrieval.py


from app.retrieval.query_rewriter import QueryRewriter
from app.retrieval.bm25_retriever import BM25Retriever
from app.retrieval.hybrid_retriever import HybridRetriever
from app.retrieval.reranker import ContextReranker


def test_query_rewriter():
    rewriter = QueryRewriter()
    
    query = "punishment under sec. 302 ipc"
    expanded = rewriter.rewrite(query)
    
    print("\n--- 1. Testing Query Rewriter ---")
    print(f"Original: {query}")
    print(f"Rewritten: {expanded}")
    
    assert "Section" in expanded
    assert "Indian Penal Code" in expanded
    print("✔ Query Rewriter passed.")


def test_bm25_retriever():
    print("\n--- 2. Testing BM25 Retriever ---")
    sample_chunks = [
        {"chunk_id": "c1", "content": "Section 302 of the Indian Penal Code prescribes punishment for murder."},
        {"chunk_id": "c2", "content": "Section 420 deals with cheating and dishonestly inducing delivery of property."},
        {"chunk_id": "c3", "content": "Article 21 guarantees protection of life and personal liberty."}
    ]

    retriever = BM25Retriever()
    retriever.index_chunks(sample_chunks)

    results = retriever.search("cheating under section 420", top_k=2)
    assert len(results) > 0
    assert results[0]["payload"]["chunk_id"] == "c2"
    print(f"Top BM25 hit: {results[0]['payload']['chunk_id']} (Score: {results[0]['score']:.4f})")
    print("✔ BM25 Retriever passed.")


def test_cross_encoder_reranker():
    print("\n--- 3. Testing Context Reranker ---")
    query = "What is the penalty for committing murder?"
    candidates = [
        {"payload": {"chunk_id": "c_irrelevant", "content": "Company filings must be submitted annually by the secretary."}},
        {"payload": {"chunk_id": "c_relevant", "content": "Whoever commits murder shall be punished with death or imprisonment for life."}}
    ]

    reranker = ContextReranker.get_instance()
    reranked = reranker.rerank(query=query, candidates=candidates, top_k=2)

    assert len(reranked) == 2
    assert reranked[0]["payload"]["chunk_id"] == "c_relevant"
    print(f"Top Reranked chunk: {reranked[0]['payload']['chunk_id']} (Score: {reranked[0]['rerank_score']:.4f})")
    print("✔ Cross-Encoder Reranker passed.")


if __name__ == "__main__":
    test_query_rewriter()
    test_bm25_retriever()
    test_cross_encoder_reranker()
    print("\n" + "=" * 50)
    print("🎉 ALL RETRIEVAL MODULE TESTS PASSED!")
    print("=" * 50)