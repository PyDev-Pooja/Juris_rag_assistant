# tests/test_sprint2.py

from app.preprocessing.cleaner import TextCleaner
from app.preprocessing.chunker import LegalChunker
from app.embeddings.embedding_model import TextEmbedder
from app.vectorstore.qdrant_store import QdrantVectorStore


def test_sprint2_e2e():
    sample_doc = {
        "metadata": {"document_id": "test-uuid-001", "file_name": "test.txt"},
        "pages": [{
            "page_number": 1,
            "text": "Section 302. Whoever commits murder shall be punished with death or imprisonment for life."
        }]
    }

    # 1. Clean
    cleaner = TextCleaner()
    cleaned = cleaner.clean_document_payload(sample_doc)
    assert cleaned["metadata"]["is_cleaned"] is True

    # 2. Chunk
    chunker = LegalChunker(target_chunk_size=50, chunk_overlap=10)
    chunks = chunker.chunk_document_payload(cleaned)
    assert len(chunks) >= 1
    assert "document_id" in chunks[0]
    assert "page_number" in chunks[0]

    # 3. Embed
    embedder = TextEmbedder.get_instance()
    vectors = embedder.embed_texts([c["content"] for c in chunks])
    assert len(vectors) == len(chunks)
    assert len(vectors[0]) == embedder.dimension

    # 4. Store & Search
    store = QdrantVectorStore(collection_name="test_collection")
    store.ensure_collection(vector_dim=embedder.dimension)
    store.upsert_chunks(chunks, vectors)

    query_vec = embedder.embed_query("punishment for murder")
    results = store.search(query_vec, limit=1)
    assert len(results) > 0
    assert "murder" in results[0]["payload"]["content"]
    print("✔ Sprint 2 End-to-End Test Passed Successfully!")


if __name__ == "__main__":
    test_sprint2_e2e()