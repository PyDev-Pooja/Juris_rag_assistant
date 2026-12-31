# app/preprocessing/chunker.py

import re
import uuid
from typing import Dict, Any, List


class LegalChunker:
    LEGAL_DELIMITERS = re.compile(
        r"(?=(?:^|\n)(?:(?:SECTION|SEC\.|ARTICLE|ART\.|CHAPTER|CLAUSE|ORDER)\s+[0-9IVXLCDM]+|[0-9]+\.\s+[A-Z]))",
        re.IGNORECASE
    )

    def __init__(self, target_chunk_size: int = 400, chunk_overlap: int = 60):
        self.target_chunk_size = target_chunk_size
        self.chunk_overlap = chunk_overlap

    def _split_into_blocks(self, text: str) -> List[str]:
        parts = self.LEGAL_DELIMITERS.split(text)
        blocks = []
        for part in parts:
            clean_part = part.strip()
            if not clean_part:
                continue
            for paragraph in clean_part.split("\n\n"):
                p_clean = paragraph.strip()
                if p_clean:
                    blocks.append(p_clean)
        return blocks

    def chunk_document_payload(self, doc_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        metadata = doc_data.get("metadata", {})
        doc_id = metadata.get("document_id", str(uuid.uuid4()))
        filename = metadata.get("file_name", "unknown")
        pages = doc_data.get("pages", [])

        chunks: List[Dict[str, Any]] = []
        seq = 1

        for page in pages:
            page_num = page.get("page_number", 1)
            page_text = page.get("text", "").strip()
            if not page_text:
                continue

            blocks = self._split_into_blocks(page_text)
            current_words: List[str] = []

            for block in blocks:
                block_words = block.split()
                if len(current_words) + len(block_words) <= self.target_chunk_size:
                    current_words.extend(block_words)
                else:
                    if current_words:
                        chunk_text = " ".join(current_words)
                        chunks.append({
                            "chunk_id": f"{doc_id}_c{seq}",
                            "chunk_index": seq,
                            "document_id": doc_id,
                            "file_name": filename,
                            "page_number": page_num,
                            "content": chunk_text,
                            "word_count": len(current_words),
                            "char_count": len(chunk_text)
                        })
                        seq += 1
                        overlap = current_words[-self.chunk_overlap:] if self.chunk_overlap > 0 else []
                        current_words = overlap + block_words
                    else:
                        current_words = block_words

            if current_words:
                chunk_text = " ".join(current_words)
                chunks.append({
                    "chunk_id": f"{doc_id}_c{seq}",
                    "chunk_index": seq,
                    "document_id": doc_id,
                    "file_name": filename,
                    "page_number": page_num,
                    "content": chunk_text,
                    "word_count": len(current_words),
                    "char_count": len(chunk_text)
                })
                seq += 1

        return chunks