# scripts/run_sprint2_pipeline.py

import json
from pathlib import Path

from app.preprocessing.cleaner import TextCleaner
from app.preprocessing.chunker import LegalChunker
from app.embeddings.embedding_model import TextEmbedder
from app.vectorstore.qdrant_store import QdrantVectorStore


def print_chunks_to_console(chunks, max_display: int = 5):
    """Prints chunk metadata and text cleanly to the console."""
    total = len(chunks)
    limit = min(total, max_display) if max_display else total

    print(f"\n--- DISPLAYING {limit} OF {total} CHUNKS ---")
    for i in range(limit):
        chunk = chunks[i]
        print(f"\n[Chunk #{chunk.get('chunk_index', i + 1)}]")
        print(f"  • Chunk ID:    {chunk.get('chunk_id')}")
        print(f"  • Document ID: {chunk.get('document_id')}")
        print(f"  • File Name:   {chunk.get('file_name')}")
        print(f"  • Page Number: {chunk.get('page_number')}")
        print(f"  • Word Count:  {chunk.get('word_count')} | Char Count: {chunk.get('char_count')}")
        print("  • Content Preview:")
        preview = chunk.get('content', '')
        # Truncate content preview for clean viewing
        if len(preview) > 250:
            print(f"    \"{preview[:250]}...\"")
        else:
            print(f"    \"{preview}\"")
        print("  " + "-" * 50)


def process_all_extracted_files(output_dir: str = "output", max_chunks_to_print: int = 5):
    """
    :param output_dir: Directory containing extracted JSON files.
    :param max_chunks_to_print: Number of chunks to print per document (set to None to print all).
    """
    out_path = Path(output_dir)
    json_files = list(out_path.glob("*_extracted.json"))

    if not json_files:
        print(f"No '*_extracted.json' files found in '{out_path.resolve()}'. Run extraction first.")
        return

    print(f"Found {len(json_files)} extracted file(s) to process: {[f.name for f in json_files]}")

    cleaner = TextCleaner()
    chunker = LegalChunker(target_chunk_size=350, chunk_overlap=50)
    embedder = TextEmbedder.get_instance()
    store = QdrantVectorStore()
    store.ensure_collection(vector_dim=embedder.dimension)

    for json_file in json_files:
        print("\n" + "=" * 65)
        print(f"--> Processing: {json_file.name}")
        print("=" * 65)

        with open(json_file, "r", encoding="utf-8") as f:
            raw_doc = json.load(f)

        # 1. Clean & Normalize (US-06)
        print("1. Running Preprocessing & Normalization (US-06)...")
        cleaned_doc = cleaner.clean_document_payload(raw_doc)
        cleaned_file = out_path / f"{json_file.stem}_cleaned.json"
        with open(cleaned_file, "w", encoding="utf-8") as f:
            json.dump(cleaned_doc, f, indent=2, ensure_ascii=False)
        print(f"   Cleaned JSON saved: {cleaned_file.name}")

        # 2. Legal Chunking (US-07)
        print("2. Generating Structure-Aware Chunks (US-07)...")
        chunks = chunker.chunk_document_payload(cleaned_doc)
        print(f"   Generated {len(chunks)} chunks.")

        chunks_file = out_path / f"{json_file.stem}_chunks.json"
        with open(chunks_file, "w", encoding="utf-8") as f:
            json.dump(chunks, f, indent=2, ensure_ascii=False)
        print(f"   Chunks JSON saved: {chunks_file.name}")

        # Print the chunks and their metadata directly to console
        print_chunks_to_console(chunks, max_display=max_chunks_to_print)

        if not chunks:
            print("   No chunks generated for this document. Skipping embeddings.")
            continue

        # 3. Dense Embeddings (US-08)
        print("3. Generating Vector Embeddings (US-08)...")
        texts_to_embed = [c["content"] for c in chunks]
        embeddings = embedder.embed_texts(texts_to_embed, batch_size=32)
        print(f"   Embedded {len(embeddings)} chunks ({embedder.dimension}-dim vectors).")

        # 4. Upsert to Qdrant (US-09)
        print("4. Upserting Chunks into Qdrant Vector Store (US-09)...")
        store.upsert_chunks(chunks=chunks, embeddings=embeddings)
        print("   Indexed successfully into Qdrant!")

    # 5. Verification Query
    print("\n" + "=" * 65)
    print("5. VERIFYING RETRIEVAL FROM QDRANT")
    print("=" * 65)
    sample_query = "What is the punishment for murder under section 302?"
    print(f"Query: '{sample_query}'")
    query_vec = embedder.embed_query(sample_query)
    results = store.search(query_vector=query_vec, limit=2)

    for idx, hit in enumerate(results, 1):
        payload = hit["payload"]
        print(f"\n[Hit {idx}] Score: {hit['score']:.4f} | File: {payload['file_name']} | Page: {payload['page_number']}")
        print(f"Chunk ID: {payload['chunk_id']}")
        print(f"Text Snippet: {payload['content'][:180]}...")


if __name__ == "__main__":
    # Change max_chunks_to_print=None if you want every single chunk printed
    process_all_extracted_files(max_chunks_to_print=3)