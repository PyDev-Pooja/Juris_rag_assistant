# app/ingestion/document_formatter.py

import json
import re
from typing import Dict, Any, List, Optional


class DocumentFormatter:
    """
    Transforms extracted plain text and document metadata
    into a unified, structured JSON format for downstream RAG processing.
    """

    @staticmethod
    def to_dict(
        raw_text: str,
        filename: Optional[str] = None,
        file_format: Optional[str] = None,
        file_size_bytes: Optional[int] = None,
        doc_category: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Parses text and splits it into structured pages/sections.
        """
        if not raw_text:
            raw_text = ""

        # Check for page markers like '--- Page 1 ---' or '--- Page 1 (OCR) ---'
        page_pattern = r"--- Page (\d+)(?: \((.*?)\))? ---\n"
        splits = re.split(page_pattern, raw_text)

        pages_data: List[Dict[str, Any]] = []

        if len(splits) > 1:
            idx = 1
            while idx < len(splits):
                page_num = int(splits[idx])
                tag = splits[idx + 1] if splits[idx + 1] else "direct_text"
                content = splits[idx + 2].strip() if (idx + 2) < len(splits) else ""

                pages_data.append({
                    "page_number": page_num,
                    "text": content,
                    "extraction_tag": tag,
                    "character_count": len(content),
                    "word_count": len(content.split())
                })
                idx += 3
        else:
            clean_text = raw_text.strip()
            pages_data.append({
                "page_number": 1,
                "text": clean_text,
                "extraction_tag": "standard",
                "character_count": len(clean_text),
                "word_count": len(clean_text.split())
            })

        clean_full_text = raw_text.strip()
        total_words = sum(p["word_count"] for p in pages_data)
        total_chars = sum(p["character_count"] for p in pages_data)

        return {
            "metadata": {
                "file_name": filename or "unknown",
                "file_format": file_format or "unknown",
                "file_size_bytes": file_size_bytes,
                "document_category": doc_category or "unclassified",
                "total_pages": len(pages_data),
                "total_characters": total_chars,
                "total_words": total_words
            },
            "pages": pages_data,
            "full_text": clean_full_text
        }

    @classmethod
    def to_json(
        cls,
        raw_text: str,
        filename: Optional[str] = None,
        file_format: Optional[str] = None,
        file_size_bytes: Optional[int] = None,
        doc_category: Optional[str] = None,
        indent: int = 2
    ) -> str:
        """
        Serializes the structured dictionary to a JSON string.
        """
        data = cls.to_dict(
            raw_text=raw_text,
            filename=filename,
            file_format=file_format,
            file_size_bytes=file_size_bytes,
            doc_category=doc_category
        )
        return json.dumps(data, indent=indent, ensure_ascii=False)