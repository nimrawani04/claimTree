from __future__ import annotations

from app.pipeline.retriever import (
    _deduplicate_chunks,
    _sentence_windows,
    build_chunks_for_reference,
    retrieve_evidence_for_claim,
)
from app.schemas import EvidenceCoverage, ExistenceStatus, ResolvedReference


def reference(
    *,
    abstract: str | None = None,
    reference_id: str = "ref-1",
    open_access_url: str | None = "https://example.org/paper.pdf",
) -> ResolvedReference:
    return ResolvedReference(
        id=reference_id,
        key="Author et al., 2024",
        raw_reference="Author et al. (2024). Example paper.",
        style="apa",
        matched_title="Example paper",
        matched_url="https://example.org/paper",
        open_access_url=open_access_url,
        abstract=abstract,
        existence_status=ExistenceStatus.VERIFIED,
        citation_confidence=0.95,
    )


def test_sentence_windows_preserve_context_with_overlap():
    text = (
        "BERT is a bidirectional language model. "
        "It uses masked language modelling during pretraining. "
        "The model is evaluated on MultiNLI. "
        "It achieves 86.7 percent accuracy."
    )

    windows = _sentence_windows(text, window_size=2)

    assert len(windows) == 3
    assert "BERT is a bidirectional language model." in windows[0]
    assert "It uses masked language modelling" in windows[0]
    assert "It uses masked language modelling" in windows[1]
    assert "86.7 percent accuracy." in windows[2]


def test_build_chunks_preserves_full_text_location_and_source_url():
    ref = reference()
    sections = [
        {
            "section": "Results and Evaluation",
            "page": 7,
            "paragraph": 3,
            "text": (
                "The model achieved 86.7 percent accuracy on MultiNLI. "
                "This result exceeded the baseline."
            ),
            "source_url": "https://example.org/fulltext",
        }
    ]

    chunks = build_chunks_for_reference(ref, sections)

    assert len(chunks) == 1
    assert chunks[0]["source_type"] == EvidenceCoverage.RESULTS_SECTION
    assert chunks[0]["page"] == 7
    assert chunks[0]["paragraph"] == 3
    assert chunks[0]["source_url"] == "https://example.org/fulltext"


def test_abstract_is_split_into_sentence_windows_and_marked_as_abstract():
    ref = reference(
        abstract=(
            "BERT is a language model. "
            "It uses bidirectional context. "
            "It is evaluated on MultiNLI."
        )
    )

    chunks = build_chunks_for_reference(ref, [])

    assert len(chunks) == 2
    assert all(chunk["source_type"] == EvidenceCoverage.ABSTRACT for chunk in chunks)
    assert all(chunk["section"] == "Abstract" for chunk in chunks)


def test_duplicate_passages_are_removed_without_losing_first_location():
    chunks = [
        {
            "id": "first",
            "section": "Results",
            "page": 4,
            "text": "BERT achieves 86.7 percent accuracy on MultiNLI.",
        },
        {
            "id": "second",
            "section": "Appendix",
            "page": 12,
            "text": "BERT achieves 86.7 percent accuracy on MultiNLI.",
        },
    ]

    unique = _deduplicate_chunks(chunks)

    assert len(unique) == 1
    assert unique[0]["id"] == "first"
    assert unique[0]["page"] == 4


def test_unrelated_evidence_is_not_returned_as_a_relevant_passage():
    ref = reference(
        abstract=(
            "Marine ecosystems contain diverse fish populations. "
            "Coral reefs support many aquatic species."
        )
    )

    passages, coverage = retrieve_evidence_for_claim(
        "BERT achieved 86.7 percent accuracy on the MultiNLI benchmark.",
        [ref],
        {},
        top_k=3,
    )

    assert passages == []
    assert coverage == EvidenceCoverage.NONE


def test_retrieval_returns_relevant_passages_with_source_metadata():
    ref = reference(
        abstract=(
            "BERT is a bidirectional language representation model. "
            "BERT achieved 86.7 percent accuracy on MultiNLI."
        )
    )
    sections = {
        ref.id: [
            {
                "section": "Results",
                "page": 8,
                "paragraph": 2,
                "text": (
                    "BERT achieved 86.7 percent accuracy on MultiNLI. "
                    "The result improved the previous baseline."
                ),
            }
        ]
    }

    passages, coverage = retrieve_evidence_for_claim(
        "BERT achieved 86.7 percent accuracy on MultiNLI.",
        [ref],
        sections,
        top_k=2,
    )

    assert passages
    assert passages[0].reference_id == ref.id
    assert passages[0].source_url == ref.open_access_url
    assert passages[0].retrieval_score > 0
    assert coverage in {EvidenceCoverage.RESULTS_SECTION, EvidenceCoverage.FULL_TEXT}


def test_coverage_reflects_selected_passages_not_all_available_sources():
    ref = reference(
        abstract=(
            "BERT achieved 86.7 percent accuracy on MultiNLI. "
            "The evaluation used a held-out development set."
        )
    )
    sections = {
        ref.id: [
            {
                "section": "Introduction",
                "page": 2,
                "paragraph": 1,
                "text": (
                    "This paper discusses broad trends in computational linguistics. "
                    "The historical context is summarized."
                ),
            }
        ]
    }

    passages, coverage = retrieve_evidence_for_claim(
        "BERT achieved 86.7 percent accuracy on MultiNLI.",
        [ref],
        sections,
        top_k=1,
    )

    assert len(passages) == 1
    assert passages[0].source_type == EvidenceCoverage.ABSTRACT
    assert coverage == EvidenceCoverage.ABSTRACT


def test_top_k_zero_returns_no_passages():
    ref = reference(abstract="BERT is a language model.")

    passages, coverage = retrieve_evidence_for_claim(
        "BERT is a language model.",
        [ref],
        {},
        top_k=0,
    )

    assert passages == []
    assert coverage == EvidenceCoverage.NONE
