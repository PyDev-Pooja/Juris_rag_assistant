# app/routers/document_router.py

import json
import shutil
import uuid
from pathlib import Path
from typing import Dict, Any

from fastapi import APIRouter, UploadFile, File, HTTPException, status
from pydantic import BaseModel

from app.ingestion.document_loader import DocumentLoader
from app.preprocessing.cleaner import TextCleaner
from app.preprocessing.chunker import LegalChunker
from app.embeddings.embedding_model import TextEmbedder
from app.vectorstore.qdrant_store import QdrantVectorStore

router = APIRouter(prefix="/documents", tags=["Document Ingestion"])

UPLOAD_DIR = Path("uploads")
OUTPUT_DIR = Path("output")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


class UploadResponse(BaseModel):
    document_id: str
    file_name: str
    file_format: str
    file_size_bytes: int
    total_pages: int
    total_words: int
    total_chunks: int
    preview_snippet: str
    status: str


@router.post("/upload", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...)):
    loader = DocumentLoader()

    # 1. Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in loader.SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format '{file_ext}'. Supported: {sorted(list(loader.SUPPORTED_EXTENSIONS))}"
        )

    # 2. Save uploaded file to disk
    file_id = str(uuid.uuid4())
    saved_file_path = UPLOAD_DIR / f"{file_id}_{file.filename}"

    with open(saved_file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # 3. Extract text and metadata using load_as_json
        extracted_json_path = OUTPUT_DIR / f"{Path(file.filename).stem}_extracted.json"
        extracted_doc = loader.load_as_json(
            file_input=saved_file_path,
            filename=file.filename,
            as_string=False,
            output_path=extracted_json_path
        )

        # 4. Clean Document Text
        cleaner = TextCleaner()
        cleaned_doc = cleaner.clean_document_payload(extracted_doc)

        # 5. Chunk Document Text
        chunker = LegalChunker(target_chunk_size=500, chunk_overlap=80)
        chunks = chunker.chunk_document_payload(cleaned_doc)

        # Save chunks to output directory
        chunks_json_path = OUTPUT_DIR / f"{Path(file.filename).stem}_chunks.json"
        with open(chunks_json_path, "w", encoding="utf-8") as f:
            json.dump(chunks, f, indent=2, ensure_ascii=False)

        # 6. Embed and Index Chunks in Qdrant
        if chunks:
            embedder = TextEmbedder.get_instance()
            vectors = embedder.embed_texts([c["content"] for c in chunks])

            store = QdrantVectorStore()
            store.ensure_collection(vector_dim=embedder.dimension)
            store.upsert_chunks(chunks, vectors)

        metadata = extracted_doc.get("metadata", {})
        pages = extracted_doc.get("pages", [])
        snippet = pages[0].get("text", "")[:300] if pages else ""

        return UploadResponse(
            document_id=metadata.get("document_id", file_id),
            file_name=file.filename,
            file_format=metadata.get("file_format", file_ext.replace(".", "")),
            file_size_bytes=saved_file_path.stat().st_size,
            total_pages=metadata.get("total_pages", len(pages)),
            total_words=metadata.get("total_words", 0),
            total_chunks=len(chunks),
            preview_snippet=snippet,
            status="Processed and indexed successfully"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")