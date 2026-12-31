# app/preprocessing/cleaner.py

import re
from typing import Dict, Any, List
from collections import Counter


class TextCleaner:
    def __init__(self, header_footer_threshold: float = 0.35):
        self.header_footer_threshold = header_footer_threshold

    def clean_text(self, text: str) -> str:
        if not text:
            return ""

        # 1. Remove non-printable / control characters (preserve newlines and tabs)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", text)

        # 2. Fix hyphenated line wraps (e.g. "punish-\nment" -> "punishment")
        text = re.sub(r"(\w+)-\n(\w+)", r"\1\2", text)

        # 3. Clean line whitespace while preserving pipe tables
        lines = []
        for line in text.split("\n"):
            if "|" in line:
                lines.append(line.rstrip())
            else:
                lines.append(re.sub(r"[ \t]+", " ", line).strip())
        text = "\n".join(lines)

        # 4. Remove standalone page number patterns
        text = re.sub(r"(?i)^page\s+\d+(\s+of\s+\d+)?$", "", text, flags=re.MULTILINE)
        text = re.sub(r"^\s*[-—]\s*\d+\s*[-—]\s*$", "", text, flags=re.MULTILINE)

        # 5. Normalize paragraph gaps
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def remove_repeated_headers_footers(self, pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        total_pages = len(pages)
        if total_pages < 3:
            return pages

        leading_lines = []
        trailing_lines = []
        for p in pages:
            lines = [l.strip() for l in p.get("text", "").split("\n") if l.strip()]
            if lines:
                leading_lines.extend(lines[:2])
                trailing_lines.extend(lines[-2:])

        min_occurrences = max(2, int(total_pages * self.header_footer_threshold))
        header_candidates = {l for l, c in Counter(leading_lines).items() if c >= min_occurrences and len(l) > 3}
        footer_candidates = {l for l, c in Counter(trailing_lines).items() if c >= min_occurrences and len(l) > 3}

        for p in pages:
            lines = p.get("text", "").split("\n")
            p["text"] = "\n".join([
                l for l in lines 
                if l.strip() not in header_candidates and l.strip() not in footer_candidates
            ])

        return pages

    def clean_document_payload(self, doc_data: Dict[str, Any]) -> Dict[str, Any]:
        cleaned_doc = doc_data.copy()
        pages = [p.copy() for p in doc_data.get("pages", [])]

        for p in pages:
            p["text"] = self.clean_text(p.get("text", ""))

        pages = self.remove_repeated_headers_footers(pages)

        total_words = 0
        total_chars = 0
        reconstructed_full_text = []

        for p in pages:
            text = p.get("text", "").strip()
            p["text"] = text
            p["word_count"] = len(text.split())
            p["char_count"] = len(text)
            total_words += p["word_count"]
            total_chars += p["char_count"]
            reconstructed_full_text.append(f"--- Page {p.get('page_number')} ---\n{text}")

        cleaned_doc["pages"] = pages
        cleaned_doc["full_text"] = "\n\n".join(reconstructed_full_text)
        cleaned_doc["metadata"] = cleaned_doc.get("metadata", {}).copy()
        cleaned_doc["metadata"]["total_words"] = total_words
        cleaned_doc["metadata"]["total_characters"] = total_chars
        cleaned_doc["metadata"]["is_cleaned"] = True

        return cleaned_doc