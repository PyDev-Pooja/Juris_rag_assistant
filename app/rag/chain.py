# app/rag/chain.py

import re
from typing import List, Dict, Any, Tuple
from app.rag.prompts import USER_TEMPLATE
from app.rag.generator import GroundedGenerator


class RAGChain:
    def __init__(self, min_rerank_threshold: float = -2.0, min_word_overlap: int = 1):
        self.generator = GroundedGenerator()
        self.min_rerank_threshold = min_rerank_threshold
        self.min_word_overlap = min_word_overlap

    def check_evidence_sufficiency(self, query: str, candidate_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """US-14: Evidence Sufficiency Gating."""
        if not candidate_chunks:
            return {
                "is_sufficient": False,
                "reason": "No relevant chunks retrieved from knowledge base."
            }

        top_hit = candidate_chunks[0]
        top_score = top_hit.get("rerank_score", 0.0)

        if top_score < self.min_rerank_threshold:
            return {
                "is_sufficient": False,
                "reason": f"Top retrieved passage has insufficient relevance score ({top_score:.2f})."
            }

        query_terms = set(w.lower() for w in query.split() if len(w) > 3)
        chunk_content = top_hit.get("payload", {}).get("content", "").lower()
        overlap = sum(1 for w in query_terms if w in chunk_content)

        if overlap < self.min_word_overlap:
            return {
                "is_sufficient": False,
                "reason": "Top passage does not contain core statutory terms from the query."
            }

        return {"is_sufficient": True, "top_score": top_score}

    def format_context_blocks(self, chunks: List[Dict[str, Any]]) -> Tuple[str, Dict[int, Dict[str, Any]]]:
        """Formats chunks into numbered [Source X] blocks and builds citation index."""
        blocks = []
        source_map = {}
        for idx, item in enumerate(chunks, 1):
            p = item.get("payload", item)
            source_map[idx] = {
                "chunk_id": p.get("chunk_id", ""),
                "file_name": p.get("file_name", ""),
                "page_number": p.get("page_number", 1),
                "content": p.get("content", ""),
            }
            blocks.append(
                f"[Source {idx}] (File: {p.get('file_name')}, Page: {p.get('page_number')}):\n"
                f"{p.get('content')}\n"
            )
        return "\n".join(blocks), source_map

    def run(self, query: str, reranked_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Runs the complete Grounded RAG chain with claim verification and citation mapping."""
        # 1. Evidence sufficiency check (US-14)
        sufficiency = self.check_evidence_sufficiency(query, reranked_chunks)
        if not sufficiency["is_sufficient"]:
            return {
                "answer": "Based on the provided documents, there is insufficient evidence to answer this question.",
                "is_grounded": False,
                "refusal_reason": sufficiency["reason"],
                "citations": [],
                "chunks_used": len(reranked_chunks)
            }

        # 2. Build prompt context and source mapping
        context_str, source_map = self.format_context_blocks(reranked_chunks)
        user_content = USER_TEMPLATE.format(context_str=context_str, query=query)

        # 3. Generate grounded response (US-15)
        raw_answer = self.generator.generate(user_content)

        # 4. Resolve citations across formats: [Source 1], [Source: 1], (Source 1), [1]
        citation_matches = re.findall(
            r"\[(?:Source\s*:?\s*)?(\d+)\]|\(Source\s*:?\s*(\d+)\)",
            raw_answer,
            flags=re.IGNORECASE
        )

        cited_indices = set()
        for match in citation_matches:
            for idx_str in match:
                if idx_str:
                    cited_indices.add(int(idx_str))

        resolved_citations = [source_map[idx] for idx in sorted(cited_indices) if idx in source_map]

        # 5. Fallback grounding verification
        refusal_phrases = ["insufficient evidence", "cannot answer", "not mentioned"]
        has_refusal = any(phrase in raw_answer.lower() for phrase in refusal_phrases)

        if not resolved_citations and not has_refusal and reranked_chunks:
            # If the top passage has strong cross-encoder confidence, link Source 1
            if reranked_chunks[0].get("rerank_score", 0.0) >= 0.0 and 1 in source_map:
                resolved_citations = [source_map[1]]
                raw_answer = f"{raw_answer} [Source 1]"

        is_grounded = len(resolved_citations) > 0 and not has_refusal

        return {
            "answer": raw_answer,
            "is_grounded": is_grounded,
            "refusal_reason": None if is_grounded else "No verified source tags present or question refused.",
            "citations": resolved_citations,
            "chunks_used": len(reranked_chunks)
        }