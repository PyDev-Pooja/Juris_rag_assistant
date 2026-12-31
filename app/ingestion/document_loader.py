# app/ingestion/document_loader.py

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Union, BinaryIO, Dict, Any, Optional, List, Tuple

from .ocr import OCRProcessor
from .docx_loader import DocxLoader
from .pdf_loader import PDFLoader
from .document_formatter import DocumentFormatter


class DocumentLoader:
    SUPPORTED_EXTENSIONS = {
        ".pdf",
        ".docx",
        ".txt",
        ".jpg",
        ".jpeg",
        ".png",
        ".bmp",
        ".tiff"
    }

    def __init__(self):
        self.ocr_processor = OCRProcessor.get_instance()
        self.docx_loader = DocxLoader()
        self.pdf_loader = PDFLoader(ocr_processor=self.ocr_processor)
        self.formatter = DocumentFormatter()

    def _resolve_file_info(
        self,
        file_input: Union[str, Path, bytes, BinaryIO],
        filename: Optional[str] = None
    ) -> Tuple[bytes, str, str, int]:
        """Normalizes input sources into bytes, filename, extension, and file size."""
        if isinstance(file_input, (str, Path)):
            file_path = Path(file_input)
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: '{file_path}'")
            resolved_name = file_path.name
            ext = file_path.suffix.lower()
            with open(file_path, "rb") as f:
                content_bytes = f.read()
            size = len(content_bytes)

        elif isinstance(file_input, (bytes, bytearray)):
            if not filename:
                raise ValueError("Filename with extension must be provided when passing raw bytes.")
            resolved_name = filename
            ext = Path(filename).suffix.lower()
            content_bytes = bytes(file_input)
            size = len(content_bytes)

        elif hasattr(file_input, "read"):
            if not filename:
                raise ValueError("Filename with extension must be provided when passing file streams.")
            resolved_name = filename
            ext = Path(filename).suffix.lower()
            content_bytes = file_input.read()
            size = len(content_bytes)

        else:
            raise TypeError(f"Unsupported input type: {type(file_input)}")

        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file format '{ext}'. Supported types: {sorted(list(self.SUPPORTED_EXTENSIONS))}"
            )

        return content_bytes, resolved_name, ext, size

    def load(
        self,
        file_input: Union[str, Path, bytes, BinaryIO],
        filename: Optional[str] = None
    ) -> str:
        """Extracts plain text from a single file across all supported formats."""
        content_bytes, resolved_name, ext, _ = self._resolve_file_info(file_input, filename)

        if ext == ".txt":
            try:
                return content_bytes.decode("utf-8")
            except UnicodeDecodeError:
                return content_bytes.decode("latin-1", errors="ignore")
        elif ext == ".docx":
            return self.docx_loader.load(content_bytes)
        elif ext == ".pdf":
            return self.pdf_loader.load(content_bytes)
        elif ext in {".jpg", ".jpeg", ".png", ".bmp", ".tiff"}:
            return self.ocr_processor.extract_from_bytes(content_bytes)
        else:
            raise ValueError(f"No loader configured for extension '{ext}'")

    def load_as_json(
        self,
        file_input: Union[str, Path, bytes, BinaryIO],
        filename: Optional[str] = None,
        as_string: bool = False,
        output_path: Optional[Union[str, Path]] = None
    ) -> Union[Dict[str, Any], str]:
        """
        Extracts text and metadata for a single document into structured JSON.
        Optionally saves the formatted JSON to output_path.
        """
        content_bytes, resolved_name, ext, size = self._resolve_file_info(file_input, filename)

        raw_text = self.load(content_bytes, filename=resolved_name)
        clean_ext = ext.replace(".", "")

        doc_dict = self.formatter.to_dict(
            raw_text=raw_text,
            filename=resolved_name,
            file_format=clean_ext,
            file_size_bytes=size
        )

        doc_dict["metadata"]["document_id"] = str(uuid.uuid4())
        doc_dict["metadata"]["uploaded_at"] = datetime.now(timezone.utc).isoformat()

        if output_path:
            save_path = Path(output_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(doc_dict, f, indent=2, ensure_ascii=False)

        if as_string:
            return json.dumps(doc_dict, indent=2, ensure_ascii=False)

        return doc_dict

    def load_batch_as_json(
        self,
        file_inputs: List[Union[str, Path, Tuple[Union[bytes, BinaryIO], str]]],
        as_string: bool = False,
        output_path: Optional[Union[str, Path]] = None
    ) -> Union[Dict[str, Any], str]:
        successful_docs: List[Dict[str, Any]] = []
        failed_docs: List[Dict[str, Any]] = []

        for item in file_inputs:
            if isinstance(item, tuple):
                f_obj, f_name = item
            else:
                f_obj, f_name = item, None

            try:
                doc_json = self.load_as_json(f_obj, filename=f_name, as_string=False)
                successful_docs.append(doc_json)
            except Exception as e:
                failed_docs.append({
                    "file_target": str(f_name or item),
                    "error_type": type(e).__name__,
                    "error_message": str(e)
                })

        batch_result = {
            "batch_summary": {
                "total_submitted": len(file_inputs),
                "successful": len(successful_docs),
                "failed": len(failed_docs),
                "processed_at": datetime.now(timezone.utc).isoformat()
            },
            "documents": successful_docs,
            "errors": failed_docs
        }

        if output_path:
            save_path = Path(output_path)
            save_path.parent.mkdir(parents=True, exist_ok=True)
            with open(save_path, "w", encoding="utf-8") as f:
                json.dump(batch_result, f, indent=2, ensure_ascii=False)

        if as_string:
            return json.dumps(batch_result, indent=2, ensure_ascii=False)

        return batch_result