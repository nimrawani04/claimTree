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
RESULT_SECTION_RE = re.compile(
    r"\b(results?|experiments?|evaluation|evaluations|findings?|ablation|"
    r"quantitative results?|empirical results?|empirical analysis|error analysis|performance evaluation)\b",
    re.IGNORECASE,
)
MIN_RETRIEVAL_SCORE = 0.08
MIN_QUERY_OVERLAP_TERMS = 2
MIN_QUERY_COVERAGE = 0.25
BM25_SCORE_SCALE = 2.0
NEAR_DUPLICATE_THRESHOLD = 0.92


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?%?", text.lower())
    return [token for token in tokens if token not in STOPWORDS and len(token) > 1]


def _split_sentences(text: str) -> list[str]:
    """Split passages without breaking decimal values or common academic abbreviations."""
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []

    # Protect common abbreviations before sentence segmentation.
    protected = normalized
    abbreviations = ("et al.", "e.g.", "i.e.", "fig.", "vs.", "approx.")
    replacements: dict[str, str] = {}
    for index, abbreviation in enumerate(abbreviations):
        marker = f"__ABBR{index}__"
        if abbreviation in protected.lower():
            pattern = re.compile(re.escape(abbreviation), re.IGNORECASE)
            protected = pattern.sub(marker, protected)
            replacements[marker] = abbreviation

    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])", protected)
    sentences = []
    for part in parts:
        restored = part
        for marker, abbreviation in replacements.items():
            restored = re.sub(marker, abbreviation, restored, flags=re.IGNORECASE)
        if restored.strip():
            sentences.append(restored.strip())
    return sentences or [normalized]


def _sentence_windows(text: str, window_size: int = 2) -> list[str]:
    """Build overlapping short windows to retain local evidence context."""
    sentences = _split_sentences(text)
    if not sentences:
        return []
    if len(sentences) <= window_size:
        return [" ".join(sentences)]
    return [
        " ".join(sentences[index : index + window_size])
        for index in range(len(sentences) - window_size + 1)
    ]


def _source_type(section: str, is_abstract: bool = False) -> EvidenceCoverage:
    if is_abstract:
        return EvidenceCoverage.ABSTRACT
    if RESULT_SECTION_RE.search(section or ""):
        return EvidenceCoverage.RESULTS_SECTION
    return EvidenceCoverage.FULL_TEXT


def _bm25_scores(
    query_tokens: list[str],
    docs_tokens: list[list[str]],
    k1: float = 1.5,
    b: float = 0.75,
) -> list[float]:
    if not docs_tokens:
        return []
    n_docs = len(docs_tokens)
    avgdl = sum(len(doc) for doc in docs_tokens) / max(n_docs, 1)
    document_frequency: Counter[str] = Counter()
    for document in docs_tokens:
        document_frequency.update(set(document))

    scores: list[float] = []
    for document in docs_tokens:
        term_frequency = Counter(document)
        document_length = len(document)
        score = 0.0
        for query_term in query_tokens:
            frequency = term_frequency.get(query_term, 0)
            if not frequency:
                continue
            idf = math.log(
                (n_docs - document_frequency[query_term] + 0.5)
                / (document_frequency[query_term] + 0.5)
                + 1.0
            )
            denominator = frequency + k1 * (
                1.0 - b + b * document_length / max(avgdl, 1.0)
            )
            score += idf * (frequency * (k1 + 1.0)) / denominator
        scores.append(score)

    # Use a bounded absolute transform instead of max-normalizing within this
    # candidate set. Max-normalization makes the strongest candidate score 1.0
    # even when every passage is a poor match.
    return [
        round(score / (score + BM25_SCORE_SCALE), 4) if score > 0 else 0.0
        for score in scores
    ]


def _cosine_similarity(query_tokens: list[str], doc_tokens: list[str]) -> float:
    if not query_tokens or not doc_tokens:
        return 0.0

    query_counts = Counter(query_tokens)
    document_counts = Counter(doc_tokens)

    # Character n-grams tolerate small morphological differences in research terms.
    def character_ngrams(tokens: list[str]) -> Counter[str]:
        counts: Counter[str] = Counter()
        for token in tokens:
            if len(token) >= 4:
                for index in range(len(token) - 3):
                    counts[token[index : index + 4]] += 1
        return counts

    query_vector = Counter(query_counts)
    document_vector = Counter(document_counts)
    for gram, count in character_ngrams(query_tokens).items():
        query_vector[f"#{gram}"] += count * 0.35
    for gram, count in character_ngrams(doc_tokens).items():
        document_vector[f"#{gram}"] += count * 0.35

    dot_product = sum(
        query_vector[token] * document_vector.get(token, 0.0)
        for token in query_vector
    )
    query_norm = math.sqrt(sum(value * value for value in query_vector.values()))
    document_norm = math.sqrt(sum(value * value for value in document_vector.values()))
    if query_norm == 0 or document_norm == 0:
        return 0.0
    return round(min(1.0, dot_product / (query_norm * document_norm)), 4)


def _query_coverage(query_tokens: list[str], document_tokens: list[str]) -> float:
    """Fraction of distinct query terms represented in a candidate passage."""
    query_terms = set(query_tokens)
    if not query_terms:
        return 0.0
    return round(len(query_terms & set(document_tokens)) / len(query_terms), 4)


def _jaccard_similarity(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / max(len(left | right), 1)


def _chunk_provenance_rank(chunk: dict[str, Any]) -> tuple[int, int]:
    """Rank duplicate chunks by evidential section quality and source completeness."""
    source_type = chunk.get("source_type")
    section = str(chunk.get("section") or "")
    if source_type == EvidenceCoverage.RESULTS_SECTION or RESULT_SECTION_RE.search(section):
        rank = 3
    elif source_type == EvidenceCoverage.ABSTRACT or section.lower() == "abstract":
        rank = 1
    elif source_type == EvidenceCoverage.FULL_TEXT:
        rank = 2
    else:
        rank = 0

    location_completeness = sum(
        value is not None for value in (chunk.get("page"), chunk.get("paragraph"), chunk.get("source_url"))
    )
    return rank, location_completeness


def _deduplicate_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove near duplicates within a paper, retaining the strongest provenance."""
    unique: list[dict[str, Any]] = []
    token_sets_by_reference: dict[str, list[tuple[int, set[str]]]] = {}
    for chunk in chunks:
        text = str(chunk.get("text") or "").strip()
        tokens = set(_tokenize(text))
        if not text or not tokens:
            continue

        reference_id = str(chunk.get("reference_id") or "")
        previous_chunks = token_sets_by_reference.setdefault(reference_id, [])
        duplicate_index: int | None = None
        for position, (_, previous_tokens) in enumerate(previous_chunks):
            if _jaccard_similarity(tokens, previous_tokens) >= NEAR_DUPLICATE_THRESHOLD:
                duplicate_index = position
                break

        item = dict(chunk)
        item["text"] = text
        if duplicate_index is None:
            unique_index = len(unique)
            unique.append(item)
            previous_chunks.append((unique_index, tokens))
            continue

        existing_index, existing_tokens = previous_chunks[duplicate_index]
        if _chunk_provenance_rank(item) > _chunk_provenance_rank(unique[existing_index]):
            unique[existing_index] = item
            previous_chunks[duplicate_index] = (existing_index, tokens)

    return unique


def build_chunks_for_reference(
    resolved_ref: ResolvedReference,
    extra_sections: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Create short, source-located chunks from accessible full text and abstracts."""
    chunks: list[dict[str, Any]] = []
    source_url = resolved_ref.open_access_url or resolved_ref.matched_url

    for section_index, section_data in enumerate(extra_sections):
        section_name = str(section_data.get("section") or "Full text")
        text = str(section_data.get("text") or "").strip()
        if not text:
            continue
        source_type = _source_type(section_name)
        windows = _sentence_windows(text, window_size=2)
        for window_index, window in enumerate(windows):
            chunks.append(
                {
                    "id": f"ev_{resolved_ref.id}_s{section_index + 1}_p{window_index + 1}",
                    "reference_id": resolved_ref.id,
                    "section": section_name,
                    "page": section_data.get("page"),
                    "paragraph": section_data.get("paragraph"),
                    "text": window,
                    "source_type": source_type,
                    "source_url": section_data.get("source_url") or source_url,
                }
            )

    if resolved_ref.abstract:
        for index, window in enumerate(_sentence_windows(resolved_ref.abstract, window_size=2)):
            chunks.append(
                {
                    "id": f"ev_{resolved_ref.id}_abs{index + 1}",
                    "reference_id": resolved_ref.id,
                    "section": "Abstract",
                    "page": 1,
                    "paragraph": index + 1,
                    "text": window,
                    "source_type": EvidenceCoverage.ABSTRACT,
                    "source_url": source_url,
                }
            )

    return _deduplicate_chunks(chunks)


def _select_diverse(
    passages: list[EvidencePassage],
    token_sets: dict[str, set[str]],
    top_k: int,
) -> list[EvidencePassage]:
    """Greedy relevance selection with a redundancy penalty."""
    remaining = list(passages)
    selected: list[EvidencePassage] = []
    while remaining and len(selected) < top_k:
        best_index = 0
        best_adjusted_score = float("-inf")
        for index, passage in enumerate(remaining):
            candidate_tokens = token_sets.get(passage.id, set())
            redundancy = max(
                (
                    _jaccard_similarity(candidate_tokens, token_sets.get(chosen.id, set()))
                    for chosen in selected
                ),
                default=0.0,
            )
            adjusted_score = passage.retrieval_score - 0.12 * redundancy
            if adjusted_score > best_adjusted_score:
                best_adjusted_score = adjusted_score
                best_index = index
        selected.append(remaining.pop(best_index))
    return selected


def retrieve_evidence_for_claim(
    claim_text: str,
    resolved_refs: list[ResolvedReference],
    sections_by_ref: dict[str, list[dict[str, Any]]],
    top_k: int = 3,
) -> tuple[list[EvidencePassage], EvidenceCoverage]:
    if top_k <= 0:
        return [], EvidenceCoverage.NONE

    all_chunks: list[dict[str, Any]] = []
    for reference in resolved_refs:
        all_chunks.extend(
            build_chunks_for_reference(
                reference,
                sections_by_ref.get(reference.id, []),
            )
        )

    all_chunks = _deduplicate_chunks(all_chunks)
    query_tokens = _tokenize(claim_text)
    if not all_chunks:
        # Preserve the distinction between a resolved bibliographic record and
        # a paper for which no abstract/full-text evidence could be retrieved.
        has_metadata = any(
            reference.matched_title or reference.matched_doi or reference.matched_url
            for reference in resolved_refs
        )
        return [], EvidenceCoverage.METADATA_ONLY if has_metadata else EvidenceCoverage.NONE
    if not query_tokens:
        return [], EvidenceCoverage.NONE

    document_tokens = [_tokenize(chunk["text"]) for chunk in all_chunks]
    bm25_scores = _bm25_scores(query_tokens, document_tokens)

    scored_passages: list[EvidencePassage] = []
    token_sets: dict[str, set[str]] = {}
    for chunk, bm25_score, doc_tokens in zip(all_chunks, bm25_scores, document_tokens):
        semantic_score = _cosine_similarity(query_tokens, doc_tokens)
        lexical_coverage = _query_coverage(query_tokens, doc_tokens)
        shared_query_terms = len(set(query_tokens) & set(doc_tokens))
        required_shared_terms = min(MIN_QUERY_OVERLAP_TERMS, len(set(query_tokens)))
        # A single shared word in a long claim is not enough to call a passage
        # relevant, even when it is the best candidate in the document.
        if shared_query_terms < required_shared_terms or lexical_coverage < MIN_QUERY_COVERAGE:
            continue
        section_bonus = 0.04 if chunk["source_type"] == EvidenceCoverage.RESULTS_SECTION else 0.0
        hybrid_score = min(
            1.0,
            0.38 * bm25_score
            + 0.34 * semantic_score
            + 0.28 * lexical_coverage
            + section_bonus,
        )
        if hybrid_score < MIN_RETRIEVAL_SCORE:
            continue

        passage = EvidencePassage(
            id=chunk["id"],
            reference_id=chunk["reference_id"],
            section=chunk["section"],
            page=chunk.get("page"),
            paragraph=chunk.get("paragraph"),
            text=chunk["text"],
            source_type=chunk["source_type"],
            source_url=chunk.get("source_url"),
            retrieval_score=round(hybrid_score, 4),
            bm25_score=bm25_score,
            semantic_score=semantic_score,
        )
        scored_passages.append(passage)
        token_sets[passage.id] = set(doc_tokens)

    if not scored_passages:
        return [], EvidenceCoverage.NONE

    scored_passages.sort(key=lambda passage: passage.retrieval_score, reverse=True)
    selected = _select_diverse(scored_passages, token_sets, top_k)

    # RESULTS_SECTION is the more specific full-text evidence category.
    # When both results and non-results full-text passages are selected, retain
    # the conservative RESULTS_SECTION classification; individual passage
    # provenance remains available on each EvidencePassage.
    coverage_rank = {
        EvidenceCoverage.NONE: 0,
        EvidenceCoverage.METADATA_ONLY: 1,
        EvidenceCoverage.ABSTRACT: 2,
        EvidenceCoverage.FULL_TEXT: 3,
        EvidenceCoverage.RESULTS_SECTION: 4,
    }
    selected_coverage = max(
        (passage.source_type for passage in selected),
        key=lambda coverage: coverage_rank[coverage],
        default=EvidenceCoverage.NONE,
    )
    return selected, selected_coverage
