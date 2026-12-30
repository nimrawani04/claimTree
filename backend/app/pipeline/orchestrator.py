from __future__ import annotations

import asyncio
import time
import uuid
from typing import Any, Literal

from ..db import save_report
from ..config import NLI_ENABLED, NLI_MODEL_NAME
from ..schemas import (
    DocumentSummary,
    EvidenceCoverage,
    ExistenceStatus,
    SupportVerdict,
    VerificationReport,
    VerifiedClaim,
)
from .extractor import (
    ExtractedDocument,
    extract_document_from_pdf,
    extract_document_from_text,
    match_citation_key_to_reference,
)
from .resolver import resolve_reference
from .retriever import retrieve_evidence_for_claim
from .verifier import verify_claim
from .nli import nli_runtime_info


def _compute_summary(refs: list[Any], claims: list[VerifiedClaim]) -> DocumentSummary:
    full_text_count = 0
    abstract_only_count = 0
    metadata_only_count = 0

    for c in claims:
        if c.evidence_coverage in (EvidenceCoverage.FULL_TEXT, EvidenceCoverage.RESULTS_SECTION):
            full_text_count += 1
        elif c.evidence_coverage == EvidenceCoverage.ABSTRACT:
            abstract_only_count += 1
        elif c.evidence_coverage == EvidenceCoverage.METADATA_ONLY:
            metadata_only_count += 1

    avg_conf = (
        round(sum(c.verdict_confidence for c in claims) / len(claims), 3) if claims else 0.0
    )

    return DocumentSummary(
        total_claims=len(claims),
        total_references=len(refs),
        supported=sum(1 for c in claims if c.verdict == SupportVerdict.SUPPORTED),
        partially_supported=sum(1 for c in claims if c.verdict == SupportVerdict.PARTIALLY_SUPPORTED),
        unsupported=sum(1 for c in claims if c.verdict == SupportVerdict.UNSUPPORTED),
        unverifiable=sum(1 for c in claims if c.verdict == SupportVerdict.UNVERIFIABLE),
        verified_references=sum(
            1 for r in refs if r.existence_status in (ExistenceStatus.VERIFIED, ExistenceStatus.VERIFIED_WITH_DISCREPANCIES)
        ),
        discrepancy_references=sum(
            1 for r in refs if r.existence_status == ExistenceStatus.VERIFIED_WITH_DISCREPANCIES
        ),
        ambiguous_references=sum(1 for r in refs if r.existence_status == ExistenceStatus.AMBIGUOUS_MATCH),
        not_found_references=sum(1 for r in refs if r.existence_status == ExistenceStatus.NOT_FOUND),
        suspected_fabricated=sum(1 for r in refs if r.existence_status == ExistenceStatus.FABRICATION_SUSPECTED),
        unavailable_references=sum(1 for r in refs if r.existence_status == ExistenceStatus.VERIFICATION_UNAVAILABLE),
        full_text_available=full_text_count,
        abstract_only=abstract_only_count,
        metadata_only=metadata_only_count,
        abstained_count=sum(1 for c in claims if c.abstained),
        average_verdict_confidence=avg_conf,
    )


async def run_verification_pipeline(
    extracted: ExtractedDocument,
    filename: str,
    input_type: Literal["text", "pdf", "sample"] = "text",
    abstention_threshold: float = 0.60,
    use_live_apis: bool = True,
    mode: str = "claim_support",
) -> VerificationReport:
    t0 = time.perf_counter()

    # 1. Resolve references concurrently across Crossref, OpenAlex, Semantic Scholar (+ local curated corpus)
    resolve_tasks = [resolve_reference(ref, use_live_apis=use_live_apis) for ref in extracted.references]
    resolve_results = await asyncio.gather(*resolve_tasks) if resolve_tasks else []

    resolved_refs = []
    sections_by_ref: dict[str, list[dict[str, Any]]] = {}
    any_offline = False

    for resolved, sections, offline in resolve_results:
        resolved_refs.append(resolved)
        sections_by_ref[resolved.id] = sections
        if offline:
            any_offline = True

    ref_by_id = {r.id: r for r in resolved_refs}

    # 2. Retrieve evidence & verify each extracted claim
    verified_claims: list[VerifiedClaim] = []
    for ext_claim in extracted.claims:
        linked_refs = []
        for k in ext_claim.citation_keys:
            parsed = match_citation_key_to_reference(k, extracted.references)
            if parsed and parsed.id in ref_by_id:
                rr = ref_by_id[parsed.id]
                if rr not in linked_refs:
                    linked_refs.append(rr)

        if mode == "existence_only":
            passages, coverage = [], EvidenceCoverage.METADATA_ONLY if linked_refs else EvidenceCoverage.NONE
        else:
            passages, coverage = retrieve_evidence_for_claim(
                ext_claim.claim_text, linked_refs, sections_by_ref, top_k=3
            )

        verify_kwargs = {
            "extracted": ext_claim,
            "resolved_refs": linked_refs,
            "evidence_passages": passages,
            "coverage": coverage,
            "abstention_threshold": abstention_threshold,
        }
        if NLI_ENABLED:
            # Model inference is synchronous CPU/GPU work; keep it off FastAPI's
            # event loop so a long document does not block unrelated requests.
            verified = await asyncio.to_thread(verify_claim, **verify_kwargs)
        else:
            verified = verify_claim(**verify_kwargs)
        verified_claims.append(verified)

    summary = _compute_summary(resolved_refs, verified_claims)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    databases = ["Crossref", "OpenAlex", "Semantic Scholar"] if use_live_apis else []
    databases.append("Local Curated Corpus (demo/fallback)")

    nli_info = nli_runtime_info()
    if nli_info["loaded"]:
        verifier_model_description = f"DeBERTa-v3-small NLI cross-encoder ({NLI_MODEL_NAME}) + structured rules"
    elif NLI_ENABLED and nli_info["load_error"]:
        verifier_model_description = "Structured heuristic fallback (optional NLI model unavailable)"
    elif NLI_ENABLED:
        verifier_model_description = "Optional DeBERTa NLI enabled (lazy load; no eligible claim invoked it yet)"
    else:
        verifier_model_description = "Structured scientific attribute + heuristic verifier (NLI model disabled)"

    limitations = [
        "Confidence scores are uncalibrated experimental heuristics, not statistically calibrated probabilities.",
        "An 'Unverifiable' verdict indicates insufficient accessible evidence, not that a claim is false.",
        "A 'Not found' reference is not definitive proof of fabrication; obscure or new works may be unindexed.",
        "Automated verification results should always be reviewed by a human before high-stakes decisions.",
    ]
    if nli_info["loaded"]:
        limitations.append(
            "The general-domain SNLI/MultiNLI model is not calibrated on scientific citation claims; its scores require domain-specific evaluation."
        )
    if NLI_ENABLED and nli_info["load_error"]:
        limitations.append(
            "The optional NLI model could not be loaded; the affected claims used the structured heuristic fallback."
        )

    report = VerificationReport(
        document_id=str(uuid.uuid4())[:12],
        filename=filename,
        input_type=input_type,
        abstention_threshold=abstention_threshold,
        mode=mode,
        offline_mode=(not use_live_apis) or any_offline,
        summary=summary,
        references=resolved_refs,
        claims=verified_claims,
        databases_queried=databases,
        models_used=[
            "Regex + Heuristic Atomic Claim Extractor",
            "Fuzzy Bibliographic Matcher (0.50T + 0.25A + 0.15Y + 0.10D)",
            "Hybrid BM25 + Character-Ngram Cosine Retriever",
            verifier_model_description,
        ],
        limitations=limitations,
        processing_time_ms=elapsed_ms,
    )

    save_report(report.model_dump())
    return report


async def verify_text(
    text: str,
    filename: str = "Pasted Text",
    input_type: Literal["text", "pdf", "sample"] = "text",
    abstention_threshold: float = 0.60,
    use_live_apis: bool = True,
    mode: str = "claim_support",
) -> VerificationReport:
    extracted = extract_document_from_text(text)
    return await run_verification_pipeline(
        extracted=extracted,
        filename=filename,
        input_type=input_type,
        abstention_threshold=abstention_threshold,
        use_live_apis=use_live_apis,
        mode=mode,
    )


async def verify_pdf(
    file_bytes: bytes,
    filename: str,
    abstention_threshold: float = 0.60,
    use_live_apis: bool = True,
    mode: str = "claim_support",
) -> VerificationReport:
    extracted = extract_document_from_pdf(file_bytes)
    return await run_verification_pipeline(
        extracted=extracted,
        filename=filename,
        input_type="pdf",
        abstention_threshold=abstention_threshold,
        use_live_apis=use_live_apis,
        mode=mode,
    )
