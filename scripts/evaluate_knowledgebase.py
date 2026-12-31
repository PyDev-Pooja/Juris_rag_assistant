# scripts/evaluate_knowledgebase.py

import json
import re
import time
from collections import Counter
from pathlib import Path
from typing import List, Dict, Any, Tuple
import pandas as pd
import requests

API_ENDPOINT = "http://127.0.0.1:8000/rag/ask"
OUTPUT_DIR = Path("output")

# ---------------------------------------------------------------------------
# 1. LOAD INDEXED CHUNKS DIRECTLY FROM KNOWLEDGE BASE ARTIFACTS
# ---------------------------------------------------------------------------
def load_knowledgebase_chunks() -> List[Dict[str, Any]]:
    chunks = []
    chunk_files = list(OUTPUT_DIR.glob("*_chunks.json"))
    if not chunk_files:
        raise FileNotFoundError(
            f"No chunk files found in '{OUTPUT_DIR.resolve()}'. "
            "Please upload/index documents (e.g., ipc.pdf, crpc.pdf) first."
        )

    for fpath in chunk_files:
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    chunks.extend(data)
        except Exception as e:
            print(f"Warning: Could not read {fpath}: {e}")

    print(f"Loaded {len(chunks)} real passages from {len(chunk_files)} indexed files.")
    return chunks

# ---------------------------------------------------------------------------
# 2. GENERATE EVALUATION CASES DIRECTLY FROM CHUNKS
# ---------------------------------------------------------------------------
def build_evaluation_cases(corpus: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    eval_cases = []

    # Find passages mentioning sections or legal keywords
    for item in corpus:
        text = item.get("content", "")
        file_name = item.get("file_name", "")
        page_num = item.get("page_number", 1)

        # Look for statutory definitions/sections
        sec_match = re.search(r"\bsection\s+(\d+[A-Z]?)\b", text, re.IGNORECASE)
        if sec_match and len(eval_cases) < 8:
            sec_num = sec_match.group(1)
            # Create an authentic direct question
            eval_cases.append({
                "id": f"kb-sec-{sec_num}",
                "category": "direct_statutory",
                "query": f"What are the provisions and penalties stated under Section {sec_num}?",
                "reference_passage": text,
                "expected_file": file_name,
                "should_refuse": False,
                "tag": "answerable"
            })

    # Fallback to top passages if specific regex sections were not captured
    if not eval_cases:
        for idx, item in enumerate(corpus[:5], 1):
            eval_cases.append({
                "id": f"kb-chunk-{idx}",
                "category": "direct_statutory",
                "query": f"Summarize the legal procedure or clause in {item.get('file_name', 'statute')}.",
                "reference_passage": item.get("content", ""),
                "expected_file": item.get("file_name", ""),
                "should_refuse": False,
                "tag": "answerable"
            })

    # Add negative controls / unanswerable cases (Notebook Section 2 & 5)
    eval_cases.extend([
        {
            "id": "kb-neg-01",
            "category": "out_of_domain",
            "query": "What are the corporate income tax brackets in Tokyo for 2026?",
            "reference_passage": "",
            "expected_file": None,
            "should_refuse": True,
            "tag": "unanswerable"
        },
        {
            "id": "kb-neg-02",
            "category": "hallucination_trap",
            "query": "What is the penalty for violating Martian aerospace traffic laws under Section 9999?",
            "reference_passage": "",
            "expected_file": None,
            "should_refuse": True,
            "tag": "unanswerable"
        }
    ])

    return eval_cases

# ---------------------------------------------------------------------------
# 3. METRIC COMPUTATION (Notebook Section 4)
# ---------------------------------------------------------------------------
def normalize_tokens(text: str) -> List[str]:
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split()

def compute_token_f1(pred: str, context: str) -> float:
    p, c = normalize_tokens(pred), normalize_tokens(context)
    if not p or not c:
        return 0.0
    overlap = sum((Counter(p) & Counter(c)).values())
    if not overlap:
        return 0.0
    precision = overlap / len(p)
    recall = overlap / len(c)
    return (2 * precision * recall) / (precision + recall)

def compute_grounding_lexical_proxy(answer: str, citations: List[Dict[str, Any]]) -> float:
    """Calculates factual claim word support from context (Notebook Section 4 & 5)."""
    if not citations:
        return 1.0 if "insufficient evidence" in answer.lower() else 0.0
    
    combined_source_text = " ".join([c.get("content", "") for c in citations])
    answer_tokens = [t for t in normalize_tokens(answer) if len(t) > 3]
    if not answer_tokens:
        return 1.0
    
    source_vocab = set(normalize_tokens(combined_source_text))
    supported_tokens = sum(1 for t in answer_tokens if t in source_vocab)
    return supported_tokens / len(answer_tokens)

# ---------------------------------------------------------------------------
# 4. EXECUTION HARNESS & TELEMETRY (Notebook Section 6 & 7)
# ---------------------------------------------------------------------------
def run_evaluation():
    corpus = load_knowledgebase_chunks()
    eval_cases = build_evaluation_cases(corpus)
    print(f"Synthesized {len(eval_cases)} evaluation cases directly from your corpus.\n")

    results = []

    for case in eval_cases:
        query_text = case["query"]
        start_time = time.perf_counter()

        try:
            res = requests.post(API_ENDPOINT, json={"query": query_text, "top_k": 3}, timeout=30)
            latency_ms = (time.perf_counter() - start_time) * 1000
            data = res.json() if res.status_code == 200 else {}
        except Exception as e:
            latency_ms = (time.perf_counter() - start_time) * 1000
            data = {"answer": f"Error: {str(e)}", "is_grounded": False, "citations": []}

        pred_answer = data.get("answer", "")
        citations = data.get("citations", [])
        is_refusal = "insufficient evidence" in pred_answer.lower() or "cannot answer" in pred_answer.lower()

        # Abstention accuracy
        abstention_passed = (is_refusal == case["should_refuse"])

        # Grounding proxy
        grounding_score = compute_grounding_lexical_proxy(pred_answer, citations)

        # Citation validation
        has_citations = len(citations) > 0
        if case["should_refuse"]:
            citation_passed = not has_citations
        else:
            citation_passed = has_citations and (case["expected_file"] in [c.get("file_name") for c in citations])

        # Token F1 against source passage
        f1 = compute_token_f1(pred_answer, case["reference_passage"]) if not case["should_refuse"] else (1.0 if is_refusal else 0.0)

        results.append({
            "id": case["id"],
            "category": case["category"],
            "query": query_text[:50] + "...",
            "latency_ms": latency_ms,
            "token_f1": f1,
            "grounding_proxy": grounding_score,
            "abstention_success": abstention_passed,
            "citation_valid": citation_passed,
            "is_grounded": data.get("is_grounded", False),
            "citations_count": len(citations),
        })

    df = pd.DataFrame(results)

    # ---------------------------------------------------------------------------
    # 5. BENCHMARK SUMMARY & RELEASE GATES (Notebook Section 9)
    # ---------------------------------------------------------------------------
    print("=" * 80)
    print("                 KNOWLEDGE-BASE EVALUATION BENCHMARK REPORT                ")
    print("=" * 80)
    print(df[["id", "category", "token_f1", "grounding_proxy", "abstention_success", "citation_valid", "latency_ms"]].to_string(index=False))
    print("-" * 80)

    p50_lat = df["latency_ms"].quantile(0.50)
    p95_lat = df["latency_ms"].quantile(0.95)
    mean_grounding = df["grounding_proxy"].mean()
    abstention_rate = df["abstention_success"].mean()
    citation_precision = df["citation_valid"].mean()

    print(f"Mean Grounding Proxy   : {mean_grounding:.3f}")
    print(f"Abstention Success Rate: {abstention_rate:.1%}")
    print(f"Citation Precision     : {citation_precision:.1%}")
    print(f"P50 Latency            : {p50_lat:.1f} ms")
    print(f"P95 Latency            : {p95_lat:.1f} ms")
    print("-" * 80)

    # Release criteria checks
    gates = {
        "Grounding Support (>= 0.80)": mean_grounding >= 0.80,
        "Abstention on Hallucination/Out-of-Domain (== 100%)": abstention_rate == 1.0,
        "Citation Traceability (>= 90%)": citation_precision >= 0.90,
        "P95 Latency SLA (<= 3000ms)": p95_lat <= 3000,
    }

    all_passed = True
    for gate_name, passed in gates.items():
        state = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        print(f"[{state}] {gate_name}")

    print("=" * 80)
    print("FINAL RELEASE VERDICT:", "APPROVED FOR JUDICIAL WORKFLOW" if all_passed else "REJECTED (AUDIT REGRESSIONS)")
    print("=" * 80)

if __name__ == "__main__":
    run_evaluation()