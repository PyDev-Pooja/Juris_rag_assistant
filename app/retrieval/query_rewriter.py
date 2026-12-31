# app/retrieval/query_rewriter.py

import re


class QueryRewriter:
    LEGAL_ABBREVIATIONS = {
        r"\bsec\.?\b": "Section",
        r"\bart\.?\b": "Article",
        r"\bcl\.?\b": "Clause",
        r"\bipc\b": "Indian Penal Code",
        r"\bcrpc\b": "Code of Criminal Procedure",
    }

    def rewrite(self, query: str) -> str:
        cleaned = query.strip()
        for pattern, replacement in self.LEGAL_ABBREVIATIONS.items():
            cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
        return cleaned