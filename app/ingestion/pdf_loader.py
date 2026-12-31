# app/ingestion/pdf_loader.py

import json
from typing import Dict, Any, List
import pymupdf
from PIL import Image
import numpy as np
from .ocr import OCRProcessor


class PDFLoader:
    def __init__(self, ocr_processor: OCRProcessor = None):
        """Constructor: Initializes or retrieves the OCRProcessor singleton."""
        self.ocr_processor = ocr_processor or OCRProcessor.get_instance()

    def load_dict(self, file_bytes: bytes) -> Dict[str, Any]:
        """
        Extracts content page-by-page from raw PDF binary data
        and returns a structured dictionary.
        """
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
        pages_data: List[Dict[str, Any]] = []
        full_text_parts: List[str] = []
        has_ocr_pages = False

        for i, page in enumerate(doc):
            native_text = page.get_text().strip()

            if native_text:
                extracted_text = native_text
                method = "digital_pdf_text"
                full_text_parts.append(f"--- Page {i + 1} ---\n{native_text}")
            else:
                # Scanned fallback using 300 DPI render + PaddleOCR
                pix = page.get_pixmap(dpi=300)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                extracted_text = self.ocr_processor.extract_from_image_array(np.array(img))
                method = "paddle_ocr"
                has_ocr_pages = True
                full_text_parts.append(f"--- Page {i + 1} (OCR) ---\n{extracted_text}")

            pages_data.append({
                "page_number": i + 1,
                "text": extracted_text,
                "extraction_method": method,
                "character_count": len(extracted_text),
                "word_count": len(extracted_text.split())
            })

        full_text = "\n\n".join(full_text_parts)
        pdf_metadata = doc.metadata or {}

        response = {
            "metadata": {
                "total_pages": len(doc),
                "has_scanned_pages": has_ocr_pages,
                "total_characters": len(full_text),
                "total_words": len(full_text.split()),
                "title": pdf_metadata.get("title", ""),
                "author": pdf_metadata.get("author", ""),
                "creation_date": pdf_metadata.get("creationDate", "")
            },
            "pages": pages_data,
            "full_text": full_text
        }

        doc.close()
        return response

    def load_json(self, file_bytes: bytes, indent: int = 2) -> str:
        """Serializes the extracted dictionary directly into a formatted JSON string."""
        return json.dumps(self.load_dict(file_bytes), indent=indent, ensure_ascii=False)

    def load(self, file_bytes: bytes) -> str:
        """Backward compatibility: returns the combined plain string with page delimiters."""
        return self.load_dict(file_bytes)["full_text"]