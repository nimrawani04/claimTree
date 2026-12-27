from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from ..schemas import EvidenceCoverage, EvidencePassage, ResolvedReference

STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "for", "on", "with", "at", "by", "from", "as",
    "is", "are", "was", "were", "be", "been", "being", "that", "this", "these", "those",
    "and", "or", "but", "it", "its", "their", "our", "we", "they", "which", "who", "into",
    "over", "than", "then", "also", "such", "more", "most", "can", "may", "will", "would",
}


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?%?", text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def _bm25_scores(query_tokens: list[str], docs_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75) -> list[float]:
    if not docs_tokens:
        return []
    n_docs = len(docs_tokens)
    avgdl = sum(len(d) for d in docs_tokens) / max(n_docs, 1)
    df: Counter[str] = Counter()
    for d in docs_tokens:
        for t in set(d):
            df[t] += 1

    scores: list[float] = []
    for d in docs_tokens:
        tf = Counter(d)
        dl = len(d)
        score = 0.0
        for qt in query_tokens:
            if qt not in tf:
                continue
            idf = math.log((n_docs - df[qt] + 0.5) / (df[qt] + 0.5) + 1.0)
            freq = tf[qt]
            score += idf * (freq * (k1 + 1.0)) / (freq + k1 * (1.0 - b + b * dl / max(avgdl, 1.0)))
        scores.append(score)

    max_s = max(scores) if scores else 0.0
    return [round(s / max_s, 4) if max_s > 0 else 0.0 for s in scores]


def _cosine_similarity(query_tokens: list[str], doc_tokens: list[str]) -> float:
    if not query_tokens or not doc_tokens:
        return 0.0
    q_counts = Counter(query_tokens)
    d_counts = Counter(doc_tokens)
    # Include character bigrams for fuzzy scientific term matching (e.g., "parallelization" vs "parallelizable")
    def char_ngrams(tokens: list[str]) -> Counter[str]:
        c: Counter[str] = Counter()
        for t in tokens:
            if len(t) >= 4:
                for i in range(len(t) - 3):
                    c[t[i : i + 4]] += 1
        return c

    q_vec = Counter({**q_counts})
    d_vec = Counter({**d_counts})
    q_ng = char_ngrams(query_tokens)
    d_ng = char_ngrams(doc_tokens)
    for k, v in q_ng.items():
        q_vec[f"#{k}"] += v * 0.35
    for k, v in d_ng.items():
        d_vec[f"#{k}"] += v * 0.35

    dot = sum(q_vec[k] * d_vec.get(k, 0.0) for k in q_vec)
    norm_q = math.sqrt(sum(v * v for v in q_vec.values()))
    norm_d = math.sqrt(sum(v * v for v in d_vec.values()))
    if norm_q == 0 or norm_d == 0:
        return 0.0
    return round(min(1.0, dot / (norm_q * norm_d)), 4)


def build_chunks_for_reference(
    resolved_ref: ResolvedReference,
    extra_sections: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    source_url = resolved_ref.open_access_url or resolved_ref.matched_url

    # Prefer structured full-text sections when available
    for idx, sec in enumerate(extra_sections):
        chunks.append(
            {
                "id": f"ev_{resolved_ref.id}_s{idx+1}",
                "reference_id": resolved_ref.id,
                "section": sec.get("section", "Body"),
                "page": sec.get("page"),
                "paragraph": sec.get("paragraph"),
                "text": sec.get("text", "").strip(),
                "source_type": EvidenceCoverage.FULL_TEXT,
                "source_url": source_url,
            }
        )

    # Also split abstract into sentences/passages for fine-grained retrieval
    if resolved_ref.abstract:
        abstract_sents = re.split(r"(?<=[.!?])\s+", resolved_ref.abstract.strip())
        # Group into overlapping 2-sentence windows or full abstract if short
        if len(abstract_sents) <= 2:
            chunks.append(
                {
                    "id": f"ev_{resolved_ref.id}_abs0",
                    "reference_id": resolved_ref.id,
                    "section": "Abstract",
                    "page": 1,
                    "paragraph": 1,
                    "text": resolved_ref.abstract.strip(),
                    "source_type": EvidenceCoverage.ABSTRACT,
                    "source_url": source_url,
                }
            )
        else:
            for i in range(len(abstract_sents) - 1):
                window = f"{abstract_sents[i]} {abstract_sents[i + 1]}".strip()
                chunks.append(
                    {
                        "id": f"ev_{resolved_ref.id}_abs{i+1}",
                        "reference_id": resolved_ref.id,
                        "section": "Abstract",
                        "page": 1,
                        "paragraph": i + 1,
                        "text": window,
                        "source_type": EvidenceCoverage.ABSTRACT,
                        "source_url": source_url,
                    }
                )
    return chunks


def retrieve_evidence_for_claim(
    claim_text: str,
    resolved_refs: list[ResolvedReference],
    sections_by_ref: dict[str, list[dict[str, Any]]],
    top_k: int = 3,
) -> tuple[list[EvidencePassage], EvidenceCoverage]:
    all_chunks: list[dict[str, Any]] = []
    best_coverage = EvidenceCoverage.NONE

    coverage_rank = {
        EvidenceCoverage.NONE: 0,
        EvidenceCoverage.METADATA_ONLY: 1,
        EvidenceCoverage.ABSTRACT: 2,
        EvidenceCoverage.RESULTS_SECTION: 3,
        EvidenceCoverage.FULL_TEXT: 4,
    }

    for ref in resolved_refs:
        extras = sections_by_ref.get(ref.id, [])
        ref_chunks = build_chunks_for_reference(ref, extras)
        if extras and coverage_rank[EvidenceCoverage.FULL_TEXT] > coverage_rank[best_coverage]:
            best_coverage = EvidenceCoverage.FULL_TEXT
        elif ref.abstract and coverage_rank[EvidenceCoverage.ABSTRACT] > coverage_rank[best_coverage]:
            best_coverage = EvidenceCoverage.ABSTRACT
        elif ref.matched_title and coverage_rank[EvidenceCoverage.METADATA_ONLY] > coverage_rank[best_coverage]:
            best_coverage = EvidenceCoverage.METADATA_ONLY
        all_chunks.extend(ref_chunks)

    if not all_chunks:
        return [], best_coverage

    q_tokens = _tokenize(claim_text)
    d_tokens = [_tokenize(c["text"]) for c in all_chunks]
    bm25 = _bm25_scores(q_tokens, d_tokens)

    scored: list[EvidencePassage] = []
    for chunk, b_score, dt in zip(all_chunks, bm25, d_tokens):
        s_score = _cosine_similarity(q_tokens, dt)
        hybrid = round(0.45 * b_score + 0.55 * s_score, 4)
        scored.append(
            EvidencePassage(
                id=chunk["id"],
                reference_id=chunk["reference_id"],
                section=chunk["section"],
                page=chunk.get("page"),
                paragraph=chunk.get("paragraph"),
                text=chunk["text"],
                source_type=chunk["source_type"],
                source_url=chunk.get("source_url"),
                retrieval_score=hybrid,
                bm25_score=b_score,
                semantic_score=s_score,
            )
        )

    scored.sort(key=lambda p: p.retrieval_score, reverse=True)
    return scored[:top_k], best_coverage
