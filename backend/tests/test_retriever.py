from __future__ import annotations

from app.pipeline.retriever import (
    _deduplicate_chunks,
    _sentence_windows,
    build_chunks_for_reference,
    retrieve_evidence_for_claim,
)
from app.schemas import (
    EvidenceCoverage,
    ExistenceStatus,
    MetadataComparison,
    ResolvedReference,
)


def make_reference(
    reference_id: str = "ref-1",
    abstract: str | None = None,
) -> ResolvedReference:
    return ResolvedReference(
        id=reference_id,
        key="Smith et al., 2024",
        raw_reference="Smith et al. (2024). A Test Paper. Test Journal.",
        style="apa",
        matched_title="A Test Paper",
        matched_authors=["Jane Smith"],
        matched_year=2024,
        abstract=abstract,
        matched_sources=["Crossref"],
        existence_status=ExistenceStatus.VERIFIED,
        citation_confidence=0.95,
        comparison=MetadataComparison(overall_score=0.95),
    )


def test_sentence_windows_preserve_abbreviations_and_decimal_values():
    text = (
        "Smith et al. report a 3.5% reduction in error. "
        "The result was measured on the GLUE benchmark. "
        "It was replicated in a second experiment."
    )

    windows = _sentence_windows(text, window_size=2)

    assert len(windows) == 2
    assert "Smith et al." in windows[0]
    assert "3.5%" in windows[0]
    assert "GLUE benchmark" in windows[0]
    assert "second experiment" in windows[1]


def test_build_chunks_preserves_source_location_and_section_type():
    reference = make_reference(abstract="The paper studies language models. It reports benchmark results.")
    sections = [
        {
            "section": "Results — GLUE",
            "page": 7,
            "paragraph": 3,
            "text": "BERT achieved 80.5% on the GLUE benchmark. The score improved over the baseline.",
            "source_url": "https://example.org/paper.pdf",
        },
        {
            "section": "Methods",
            "page": 4,
            "paragraph": 1,
            "text": "The model was trained using masked language modelling. The training data was tokenized.",
        },
    ]

    chunks = build_chunks_for_reference(reference, sections)

    result_chunk = next(chunk for chunk in chunks if chunk["section"] == "Results — GLUE")
    method_chunk = next(chunk for chunk in chunks if chunk["section"] == "Methods")
    abstract_chunk = next(chunk for chunk in chunks if chunk["section"] == "Abstract")

    assert result_chunk["source_type"] == EvidenceCoverage.RESULTS_SECTION
    assert method_chunk["source_type"] == EvidenceCoverage.FULL_TEXT
    assert abstract_chunk["source_type"] == EvidenceCoverage.ABSTRACT
    assert result_chunk["page"] == 7
    assert result_chunk["paragraph"] == 3
    assert result_chunk["source_url"] == "https://example.org/paper.pdf"


def test_deduplication_removes_near_duplicates_within_reference_only():
    chunks = [
        {"id": "a", "reference_id": "ref-1", "text": "BERT achieved 80.5% accuracy on the GLUE benchmark."},
        {"id": "b", "reference_id": "ref-1", "text": "BERT achieved 80.5% accuracy on the GLUE benchmark."},
        {"id": "c", "reference_id": "ref-2", "text": "BERT achieved 80.5% accuracy on the GLUE benchmark."},
    ]

    deduplicated = _deduplicate_chunks(chunks)

    assert [chunk["id"] for chunk in deduplicated] == ["a", "c"]


def test_retrieval_prefers_matching_results_passages_and_reports_selected_coverage():
    reference = make_reference()
    sections = {
        reference.id: [
            {
                "section": "Methods",
                "page": 2,
                "paragraph": 1,
                "text": "The authors used a tokenization pipeline and masked language modelling during pretraining.",
            },
            {
                "section": "Results — MultiNLI",
                "page": 8,
                "paragraph": 4,
                "text": "BERT achieved 86.7% accuracy on MultiNLI. This result improved the prior baseline.",
            },
        ]
    }

    passages, coverage = retrieve_evidence_for_claim(
        "BERT achieved 86.7% accuracy on MultiNLI.",
        [reference],
        sections,
        top_k=1,
    )

    assert len(passages) == 1
    assert passages[0].section == "Results — MultiNLI"
    assert passages[0].page == 8
    assert passages[0].source_type == EvidenceCoverage.RESULTS_SECTION
    assert coverage == EvidenceCoverage.RESULTS_SECTION


def test_irrelevant_passages_are_not_returned_as_evidence():
    reference = make_reference()
    sections = {
        reference.id: [
            {
                "section": "Methods",
                "page": 2,
                "paragraph": 1,
                "text": "A study of marine sediment layers and coastal geological formations.",
            }
        ]
    }

    passages, coverage = retrieve_evidence_for_claim(
        "BERT accuracy on the GLUE benchmark",
        [reference],
        sections,
        top_k=3,
    )

    assert passages == []
    assert coverage == EvidenceCoverage.NONE


def test_top_k_zero_returns_no_passages():
    reference = make_reference(abstract="BERT is a language representation model.")

    passages, coverage = retrieve_evidence_for_claim(
        "BERT language representation",
        [reference],
        {reference.id: []},
        top_k=0,
    )

    assert passages == []
    assert coverage == EvidenceCoverage.NONE


def test_full_text_evidence_can_be_retrieved_without_abstract():
    reference = make_reference(abstract=None)
    sections = {
        reference.id: [
            {
                "section": "Experimental Results",
                "page": 10,
                "paragraph": 2,
                "text": "The proposed method achieved 91.2% accuracy on the held-out test dataset.",
            }
        ]
    }

    passages, coverage = retrieve_evidence_for_claim(
        "The proposed method achieved 91.2% accuracy on the held-out test dataset.",
        [reference],
        sections,
        top_k=2,
    )

    assert passages
    assert passages[0].source_type == EvidenceCoverage.RESULTS_SECTION
    assert coverage == EvidenceCoverage.RESULTS_SECTION
