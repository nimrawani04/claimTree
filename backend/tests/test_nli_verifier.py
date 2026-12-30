from __future__ import annotations

from app.pipeline import verifier
from app.pipeline.extractor import ExtractedClaim
from app.schemas import (
    CitationLocation,
    EvidenceCoverage,
    EvidencePassage,
    ExistenceStatus,
    ResolvedReference,
    SupportVerdict,
)


def make_claim(text: str) -> ExtractedClaim:
    return ExtractedClaim(
        claim_id="claim-001",
        original_sentence=text,
        claim_text=text,
        citation_keys=["Smith et al., 2024"],
        location=CitationLocation(page=1, paragraph=1, section="Introduction"),
        is_atomic=True,
    )


def make_reference() -> ResolvedReference:
    return ResolvedReference(
        id="ref-001",
        key="Smith et al., 2024",
        raw_reference="Smith et al. (2024). Example paper.",
        style="apa",
        matched_title="Example paper",
        matched_authors=["Jane Smith"],
        matched_year=2024,
        existence_status=ExistenceStatus.VERIFIED,
        citation_confidence=0.95,
    )


def make_passage(text: str) -> EvidencePassage:
    return EvidencePassage(
        id="ev-001",
        reference_id="ref-001",
        section="Results",
        page=5,
        paragraph=2,
        text=text,
        source_type=EvidenceCoverage.RESULTS_SECTION,
        source_url="https://example.org/paper.pdf",
        retrieval_score=0.90,
    )


def test_high_nli_entailment_produces_supported_verdict(monkeypatch):
    monkeypatch.setattr(
        verifier,
        "predict_claim_against_passages",
        lambda *_: {"entailment": 0.91, "contradiction": 0.04, "neutral": 0.05},
    )
    text = "The proposed approach improves retrieval accuracy."
    result = verifier.verify_claim(
        make_claim(text),
        [make_reference()],
        [make_passage("The proposed approach improves retrieval accuracy.")],
        EvidenceCoverage.RESULTS_SECTION,
        abstention_threshold=0.60,
    )

    assert result.raw_verdict == SupportVerdict.SUPPORTED
    assert result.verdict == SupportVerdict.SUPPORTED
    assert result.verifier_method == "deberta_v3_small_nli+structured_rules"
    assert result.nli_scores.entailment == 0.91


def test_high_nli_contradiction_produces_unsupported_verdict(monkeypatch):
    monkeypatch.setattr(
        verifier,
        "predict_claim_against_passages",
        lambda *_: {"entailment": 0.04, "contradiction": 0.91, "neutral": 0.05},
    )
    text = "The proposed approach improves retrieval accuracy."
    result = verifier.verify_claim(
        make_claim(text),
        [make_reference()],
        [make_passage("The proposed approach reduces retrieval accuracy.")],
        EvidenceCoverage.RESULTS_SECTION,
        abstention_threshold=0.60,
    )

    assert result.raw_verdict == SupportVerdict.UNSUPPORTED
    assert result.verdict == SupportVerdict.UNSUPPORTED
    assert "contradicts" in result.explanation.lower()


def test_moderate_nli_entailment_produces_partially_supported_verdict(monkeypatch):
    monkeypatch.setattr(
        verifier,
        "predict_claim_against_passages",
        lambda *_: {"entailment": 0.60, "contradiction": 0.12, "neutral": 0.28},
    )
    text = "The proposed approach improves retrieval accuracy."
    result = verifier.verify_claim(
        make_claim(text),
        [make_reference()],
        [make_passage("The proposed approach is evaluated for retrieval quality.")],
        EvidenceCoverage.RESULTS_SECTION,
        abstention_threshold=0.50,
    )

    assert result.raw_verdict == SupportVerdict.PARTIALLY_SUPPORTED
    assert result.verifier_method == "deberta_v3_small_nli+structured_rules"


def test_neutral_nli_prediction_abstains_as_unverifiable(monkeypatch):
    monkeypatch.setattr(
        verifier,
        "predict_claim_against_passages",
        lambda *_: {"entailment": 0.08, "contradiction": 0.07, "neutral": 0.85},
    )
    text = "The proposed approach improves retrieval accuracy."
    result = verifier.verify_claim(
        make_claim(text),
        [make_reference()],
        [make_passage("The paper introduces an approach and describes its evaluation setup.")],
        EvidenceCoverage.RESULTS_SECTION,
        abstention_threshold=0.50,
    )

    assert result.raw_verdict == SupportVerdict.UNVERIFIABLE
    assert result.abstained is True


def test_numeric_conflict_takes_precedence_over_nli_entailment(monkeypatch):
    monkeypatch.setattr(
        verifier,
        "predict_claim_against_passages",
        lambda *_: {"entailment": 0.95, "contradiction": 0.02, "neutral": 0.03},
    )
    claim_text = "BERT achieved 40% accuracy on the GLUE benchmark."
    passage_text = "BERT achieved 80.5% accuracy on the GLUE benchmark."
    result = verifier.verify_claim(
        make_claim(claim_text),
        [make_reference()],
        [make_passage(passage_text)],
        EvidenceCoverage.RESULTS_SECTION,
        abstention_threshold=0.50,
    )

    assert result.raw_verdict == SupportVerdict.UNSUPPORTED
    assert "Numerical discrepancy" in result.explanation
    assert result.verifier_method == "deberta_v3_small_nli+structured_rules"


def test_unavailable_nli_uses_visible_heuristic_fallback(monkeypatch):
    monkeypatch.setattr(verifier, "predict_claim_against_passages", lambda *_: None)
    text = "The proposed approach improves retrieval accuracy."
    result = verifier.verify_claim(
        make_claim(text),
        [make_reference()],
        [make_passage("The proposed approach improves retrieval accuracy.")],
        EvidenceCoverage.RESULTS_SECTION,
        abstention_threshold=0.50,
    )

    assert result.verifier_method == "hybrid_structured_heuristic"
