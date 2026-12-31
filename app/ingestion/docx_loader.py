# app/ingestion/docx_loader.py

import io
import json
from typing import Dict, Any, List
import docx  # Standard Python package used to open, read, and manipulate Microsoft Word files.


class DocxLoader:
    """
    Processes raw binary data of a Microsoft Word (.docx) file,
    extracts text from paragraphs and tables, and provides
    both structured JSON and plain-string representations.
    """

    @staticmethod
    def load_dict(file_bytes: bytes) -> Dict[str, Any]:
        """
        Parses DOCX binary data into a structured dictionary containing
        metadata, separated paragraphs, parsed tables, and consolidated text.
        """
        # Load binary data into an in-memory stream and parse as a Word Document
        doc = docx.Document(io.BytesIO(file_bytes))

        # Extract non-empty paragraphs
        paragraphs: List[str] = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

        # Extract table rows and pipe-separated rows
        tables_structured: List[List[List[str]]] = []
        table_lines: List[str] = []

        for table in doc.tables:
            table_rows = []
            for row in table.rows:
                row_cells = [c.text.strip() for c in row.cells if c.text.strip()]
                if row_cells:
                    table_rows.append(row_cells)
                    table_lines.append(" | ".join(row_cells))
            if table_rows:
                tables_structured.append(table_rows)

        # Full consolidated text
        all_content = paragraphs + table_lines
        full_text = "\n".join(all_content)

        # Core properties metadata (if available in the docx file)
        core_props = doc.core_properties
        title = core_props.title or ""
        author = core_props.author or ""
        created = str(core_props.created) if core_props.created else ""

        # Structured dictionary output
        response = {
            "metadata": {
                "total_paragraphs": len(paragraphs),
                "total_tables": len(tables_structured),
                "total_characters": len(full_text),
                "total_words": len(full_text.split()),
                "title": title,
                "author": author,
                "created_at": created
            },
            "content": {
                "paragraphs": paragraphs,
                "tables": tables_structured
            },
            "pages": [
                {
                    "page_number": 1,
                    "text": full_text,
                    "extraction_method": "docx_xml_parser",
                    "character_count": len(full_text),
                    "word_count": len(full_text.split())
                }
            ],
            "full_text": full_text
        }

        return response

    @classmethod
    def load_json(cls, file_bytes: bytes, indent: int = 2) -> str:
        """
        Serializes the structured extraction dictionary directly into a formatted JSON string.
        """
        return json.dumps(cls.load_dict(file_bytes), indent=indent, ensure_ascii=False)

    @classmethod
    def load(cls, file_bytes: bytes) -> str:
        """
        Maintains backward compatibility: returns the combined plain text string.
        """
        return cls.load_dict(file_bytes)["full_text"]