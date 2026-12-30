from __future__ import annotations

from app.pipeline.retriever import (
    _deduplicate_chunks,
    _sentence_windows,
    _source_type,
    _bm25_scores,
    build_chunks_for_reference,
    retrieve_evidence_for_claim,
)
from app.schemas import EvidenceCoverage, ExistenceStatus, ResolvedReference


def make_reference(
    reference_id: str,
    *,
    abstract: str | None = None,
    matched_title: str | None = "A Verified Research Paper",
) -> ResolvedReference:
    return ResolvedReference(
        id=reference_id,
        key=f"ref-{reference_id}",
        raw_reference="Author (2024). A Verified Research Paper.",
        style="apa",
        matched_title=matched_title,
        abstract=abstract,
        existence_status=ExistenceStatus.VERIFIED,
        citation_confidence=0.95,
    )


def test_sentence_windows_keep_two_sentence_context_and_overlap():
    text = (
        "The model uses an attention mechanism. "
        "It improves parallel processing. "
        "The evaluation uses a translation benchmark."
    )

    windows = _sentence_windows(text, window_size=2)

    assert windows == [
        "The model uses an attention mechanism. It improves parallel processing.",
        "It improves parallel processing. The evaluation uses a translation benchmark.",
    ]


def test_sentence_split_does_not_split_decimal_or_et_al_abbreviation():
    text = (
        "Smith et al. report a 3.5% improvement in accuracy. "
        "The model was evaluated on a second dataset."
    )

    windows = _sentence_windows(text, window_size=1)

    assert len(windows) == 2
    assert "et al." in windows[0]
    assert "3.5%" in windows[0]


def test_full_text_chunks_preserve_section_page_and_paragraph_metadata():
    reference = make_reference("paper-1")
    sections = [
        {
            "section": "Results — Main Evaluation",
            "page": 8,
            "paragraph": 3,
            "text": (
                "The proposed model improves retrieval precision. "
                "The evaluation reports evidence coverage."
            ),
            "source_url": "https://example.org/paper.pdf",
        }
    ]

    chunks = build_chunks_for_reference(reference, sections)

    assert len(chunks) == 1
    assert chunks[0]["section"] == "Results — Main Evaluation"
    assert chunks[0]["page"] == 8
    assert chunks[0]["paragraph"] == 3
    assert chunks[0]["source_type"] == EvidenceCoverage.RESULTS_SECTION
    assert chunks[0]["source_url"] == "https://example.org/paper.pdf"


def test_duplicate_passages_from_different_references_keep_both_provenances():
    passage = (
        "The proposed model improves retrieval precision and evidence coverage. "
        "The evaluation measures claim support using retrieved research passages."
    )
    ref_one = make_reference("paper-1", abstract=passage)
    ref_two = make_reference("paper-2", abstract=passage)

    results, coverage = retrieve_evidence_for_claim(
        "Does the proposed model improve retrieval precision and evidence coverage?",
        [ref_one, ref_two],
        sections_by_ref={},
        top_k=3,
    )

    source_ids = {result.reference_id for result in results}
    assert source_ids == {"paper-1", "paper-2"}
    assert coverage == EvidenceCoverage.ABSTRACT


def test_relevant_results_passage_ranks_ahead_of_unrelated_introduction():
    reference = make_reference("paper-1")
    sections = {
        "paper-1": [
            {
                "section": "Introduction",
                "page": 1,
                "paragraph": 2,
                "text": (
                    "Research systems often use language models to process documents. "
                    "This paper discusses the broader motivation for automated review."
                ),
            },
            {
                "section": "Results",
                "page": 9,
                "paragraph": 1,
                "text": (
                    "The retrieval method improves evidence passage ranking. "
                    "The evaluation measures retrieval precision and claim coverage."
                ),
            },
        ]
    }

    results, coverage = retrieve_evidence_for_claim(
        "How does the retrieval method improve evidence passage ranking and retrieval precision?",
        [reference],
        sections_by_ref=sections,
        top_k=2,
    )

    assert results
    assert results[0].section == "Results"
    assert results[0].source_type == EvidenceCoverage.RESULTS_SECTION
    assert coverage in {EvidenceCoverage.RESULTS_SECTION, EvidenceCoverage.FULL_TEXT}


def test_coverage_uses_selected_passages_not_unselected_available_sections():
    abstract = (
        "The retrieval method ranks scientific evidence passages using lexical relevance. "
        "The method improves the selection of claim-related research evidence."
    )
    reference = make_reference("paper-1", abstract=abstract)
    sections = {
        "paper-1": [
            {
                "section": "Results",
                "page": 10,
                "paragraph": 4,
                "text": (
                    "The appendix describes a separate experiment involving image compression. "
                    "The reported measurements concern pixel reconstruction quality."
                ),
            }
        ]
    }

    results, coverage = retrieve_evidence_for_claim(
        "How does the retrieval method rank scientific evidence passages?",
        [reference],
        sections_by_ref=sections,
        top_k=1,
    )

    assert len(results) == 1
    assert results[0].source_type == EvidenceCoverage.ABSTRACT
    assert coverage == EvidenceCoverage.ABSTRACT


def test_empty_query_and_nonpositive_top_k_return_no_evidence():
    reference = make_reference(
        "paper-1",
        abstract="The paper studies evidence retrieval and scientific claim verification.",
    )

    no_query_results, no_query_coverage = retrieve_evidence_for_claim(
        "the and of",
        [reference],
        sections_by_ref={},
    )
    no_top_k_results, no_top_k_coverage = retrieve_evidence_for_claim(
        "evidence retrieval",
        [reference],
        sections_by_ref={},
        top_k=0,
    )

    assert no_query_results == []
    assert no_query_coverage == EvidenceCoverage.NONE
    assert no_top_k_results == []
    assert no_top_k_coverage == EvidenceCoverage.NONE



def test_one_shared_query_term_is_not_enough_to_return_a_passage():
    reference = make_reference(
        "paper-weak",
        abstract="A benchmark of marine biodiversity measured coastal ecosystem changes.",
    )

    passages, coverage = retrieve_evidence_for_claim(
        "BERT achieved 86.7 percent accuracy on the MultiNLI benchmark.",
        [reference],
        sections_by_ref={},
        top_k=3,
    )

    assert passages == []
    assert coverage == EvidenceCoverage.NONE


def test_deduplication_keeps_results_provenance_over_earlier_introduction():
    text = (
        "BERT achieved 86.7 percent accuracy on MultiNLI. "
        "The result improved the earlier baseline."
    )
    chunks = [
        {
            "id": "intro-copy",
            "reference_id": "paper-1",
            "section": "Introduction",
            "source_type": EvidenceCoverage.FULL_TEXT,
            "page": 2,
            "paragraph": 1,
            "text": text,
        },
        {
            "id": "results-copy",
            "reference_id": "paper-1",
            "section": "Results",
            "source_type": EvidenceCoverage.RESULTS_SECTION,
            "page": 8,
            "paragraph": 4,
            "source_url": "https://example.org/paper.pdf",
            "text": text,
        },
    ]

    deduplicated = _deduplicate_chunks(chunks)

    assert len(deduplicated) == 1
    assert deduplicated[0]["id"] == "results-copy"
    assert deduplicated[0]["section"] == "Results"
    assert deduplicated[0]["page"] == 8
    assert deduplicated[0]["paragraph"] == 4


def test_mixed_results_and_general_full_text_coverage_is_conservative():
    reference = make_reference("paper-mixed")
    sections = {
        reference.id: [
            {
                "section": "Methods",
                "page": 4,
                "paragraph": 2,
                "text": (
                    "BERT uses deep bidirectional language representations "
                    "to understand contextual token relationships."
                ),
            },
            {
                "section": "Results",
                "page": 9,
                "paragraph": 3,
                "text": (
                    "BERT achieved 86.7 percent accuracy on MultiNLI. "
                    "The evaluation reports the final benchmark score."
                ),
            },
        ]
    }

    passages, coverage = retrieve_evidence_for_claim(
        "BERT uses bidirectional representations and achieved 86.7 percent accuracy on MultiNLI.",
        [reference],
        sections,
        top_k=2,
    )

    selected_types = {passage.source_type for passage in passages}
    assert EvidenceCoverage.FULL_TEXT in selected_types
    assert EvidenceCoverage.RESULTS_SECTION in selected_types
    assert coverage == EvidenceCoverage.RESULTS_SECTION



def test_metadata_only_reference_is_not_reported_as_no_evidence():
    reference = make_reference("metadata-paper", abstract=None)

    passages, coverage = retrieve_evidence_for_claim(
        "A claim about this paper's findings",
        [reference],
        sections_by_ref={},
    )

    assert passages == []
    assert coverage == EvidenceCoverage.METADATA_ONLY


def test_no_reference_metadata_and_no_passages_reports_none():
    reference = make_reference("unresolved-paper", abstract=None, matched_title=None)
    reference.matched_url = None

    passages, coverage = retrieve_evidence_for_claim(
        "A claim about a paper",
        [reference],
        sections_by_ref={},
    )

    assert passages == []
    assert coverage == EvidenceCoverage.NONE


def test_dataset_or_benchmark_heading_is_not_automatically_a_results_section():
    assert _source_type("Benchmark Dataset") == EvidenceCoverage.FULL_TEXT
    assert _source_type("Experimental Setup") == EvidenceCoverage.FULL_TEXT
    assert _source_type("Results and Evaluation") == EvidenceCoverage.RESULTS_SECTION


def test_bm25_weak_single_term_match_stays_low_in_absolute_scale():
    scores = _bm25_scores(
        ["bert", "achieved", "86.7", "accuracy", "multinli"],
        [["bert"]],
    )

    assert len(scores) == 1
    assert 0.0 < scores[0] < 0.20
