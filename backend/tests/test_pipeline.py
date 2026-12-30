from __future__ import annotations

import asyncio

from app.db import init_db
from app.pipeline.extractor import extract_document_from_text
from app.pipeline.orchestrator import _compute_summary, verify_text
from app.pipeline.report import export_csv, export_html, export_pdf
from app.pipeline.verifier import extract_structured_attributes
from app.samples.sample_cases import SAMPLE_CASES
from app.schemas import EvidenceCoverage, ExistenceStatus, SupportVerdict, VerifiedClaim


def test_extract_apa_and_ieee_citations():
    doc = extract_document_from_text(SAMPLE_CASES[0]["text"])
    assert len(doc.references) >= 4
    assert len(doc.claims) >= 4
    keys = {k for c in doc.claims for k in c.citation_keys}
    assert any("Vaswani" in k for k in keys)
    assert any("Devlin" in k for k in keys)

    ieee_doc = extract_document_from_text(SAMPLE_CASES[1]["text"])
    assert len(ieee_doc.references) == 2
    assert any(c.implicit_context for c in ieee_doc.claims)


def test_structured_attributes_extraction():
    attr = extract_structured_attributes(
        "BERT achieves 80.5% accuracy on the GLUE benchmark and outperforms all baseline models."
    )
    assert attr.metric == "Accuracy"
    assert "80.5%" in attr.values
    assert attr.dataset is not None and "GLUE" in attr.dataset
    assert "all" in attr.generalization_terms


def test_end_to_end_sample_verification_offline(tmp_path, monkeypatch):
    import app.db as db_mod

    monkeypatch.setattr(db_mod, "DB_PATH", tmp_path / "test_claimtrace.db")
    init_db()

    report = asyncio.run(
        verify_text(
            text=SAMPLE_CASES[0]["text"],
            filename="sample_review.txt",
            input_type="sample",
            abstention_threshold=0.55,
            use_live_apis=False,
        )
    )

    assert report.summary.total_claims >= 4
    assert report.summary.total_references >= 4

    verdicts = {c.verdict for c in report.claims}
    # Expect mixed verdicts: supported, unsupported (numerical mismatch on GLUE 95.8% vs 80.5%), unverifiable
    assert SupportVerdict.SUPPORTED in verdicts
    assert SupportVerdict.UNSUPPORTED in verdicts
    assert SupportVerdict.UNVERIFIABLE in verdicts

    # Vaswani 2018 vs 2017 should be flagged as discrepancy
    vaswani_ref = next(r for r in report.references if r.matched_title and "Attention Is All You Need" in r.matched_title)
    assert vaswani_ref.existence_status == ExistenceStatus.VERIFIED_WITH_DISCREPANCIES

    # Verify export generators work cleanly
    report_dict = report.model_dump()
    csv_out = export_csv(report_dict)
    html_out = export_html(report_dict)
    pdf_out = export_pdf(report_dict)
    assert "claim_id" in csv_out
    assert "ClaimTrace Verification Report" in html_out
    assert pdf_out.startswith(b"%PDF")

    # Verify live workspace stats are computed dynamically from SQLite
    stats = db_mod.compute_workspace_stats()
    assert stats["total_documents"] == 1
    assert stats["total_claims"] == report.summary.total_claims
    assert len(stats["threshold_curve"]) == 7

    # Verify diagnostics & deletion
    diag = db_mod.get_db_diagnostics()
    assert diag["documents"] == 1
    assert db_mod.delete_document(report.document_id) is True
    assert db_mod.delete_document(report.document_id) is False
    assert db_mod.get_db_diagnostics()["documents"] == 0



def test_document_summary_counts_results_section_as_full_text():
    result_claim = VerifiedClaim(
        claim_id="claim-result",
        original_sentence="The model achieved 86.7% accuracy.",
        claim_text="The model achieved 86.7% accuracy.",
        evidence_coverage=EvidenceCoverage.RESULTS_SECTION,
        verdict_confidence=0.82,
    )
    abstract_claim = VerifiedClaim(
        claim_id="claim-abstract",
        original_sentence="The paper discusses language models.",
        claim_text="The paper discusses language models.",
        evidence_coverage=EvidenceCoverage.ABSTRACT,
        verdict_confidence=0.65,
    )
    metadata_claim = VerifiedClaim(
        claim_id="claim-metadata",
        original_sentence="The paper reports an improvement.",
        claim_text="The paper reports an improvement.",
        evidence_coverage=EvidenceCoverage.METADATA_ONLY,
        verdict_confidence=0.30,
    )

    summary = _compute_summary([], [result_claim, abstract_claim, metadata_claim])

    assert summary.full_text_available == 1
    assert summary.abstract_only == 1
    assert summary.metadata_only == 1
