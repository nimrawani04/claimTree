from __future__ import annotations

import re
from typing import Optional

from ..schemas import (
    AttributeComparisonRow,
    EvidenceCoverage,
    EvidencePassage,
    ExistenceStatus,
    NLIScores,
    ResolvedReference,
    SignalBreakdown,
    StructuredAttributes,
    SupportVerdict,
    VerifiedClaim,
)
from .extractor import ExtractedClaim

METRIC_KEYWORDS = [
    ("bleu", "BLEU"),
    ("accuracy", "Accuracy"),
    ("f1", "F1 Score"),
    ("glue", "GLUE Score"),
    ("training time", "Training Time"),
    ("memory consumption", "Memory Consumption"),
    ("memory", "Memory"),
    ("parallelization", "Parallelization"),
    ("parallelisation", "Parallelization"),
    ("latency", "Latency"),
    ("error rate", "Error Rate"),
    ("perplexity", "Perplexity"),
    ("precision", "Precision"),
    ("recall", "Recall"),
]

DATASET_PATTERNS = [
    r"WMT\s*2014\s*English[- ]to[- ]German",
    r"WMT\s*2014\s*English[- ]to[- ]French",
    r"SQuAD\s*v?1\.1",
    r"SQuAD\s*v?2\.0",
    r"GLUE(?:\s+benchmark)?",
    r"MultiNLI",
    r"ImageNet",
    r"MNIST",
    r"CIFAR-?(?:10|100)",
    r"edge\s+devices",
]

NUMBER_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(%|percent|bleu|days?|hours?|gpus?|ms|seconds?|x)?", re.IGNORECASE)
GENERALIZATION_RE = re.compile(r"\b(all|every|always|never|universal(?:ly)?|completely|guaranteed)\b", re.IGNORECASE)
CAUSAL_RE = re.compile(r"\b(proves?|causes?|guarantees?|solves?)\b", re.IGNORECASE)
COMPARISON_RE = re.compile(
    r"\b(outperforms?|reduces?|reduced|increases?|increased|improves?|improved|faster|slower|better|worse|higher|lower|more|less)\b",
    re.IGNORECASE,
)


def extract_structured_attributes(text: str) -> StructuredAttributes:
    lower = text.lower()
    metric: Optional[str] = None
    for kw, label in METRIC_KEYWORDS:
        if kw in lower:
            metric = label
            break

    # Extract meaningful numeric values (skip standalone years like 2014, 2017)
    values: list[str] = []
    unit: Optional[str] = None
    for m in NUMBER_RE.finditer(text):
        num = m.group(1)
        u = (m.group(2) or "").lower()
        if not u and num.isdigit() and 1900 <= int(num) <= 2030:
            continue
        formatted = f"{num}{u}" if u == "%" else (f"{num} {u}".strip() if u else num)
        if formatted not in values:
            values.append(formatted)
        if u and not unit:
            unit = u

    dataset: Optional[str] = None
    for pat in DATASET_PATTERNS:
        dm = re.search(pat, text, re.IGNORECASE)
        if dm:
            dataset = dm.group(0)
            break

    subject_m = re.match(r"^(?:However,\s+|Building on[^,]+,\s+|To [^,]+,\s+)?((?:The\s+)?[A-Za-z0-9\-]+(?:\s+[A-Za-z0-9\-]+){0,2})", text.strip())
    subject = subject_m.group(1) if subject_m else None

    return StructuredAttributes(
        subject=subject,
        metric=metric,
        values=values,
        unit=unit,
        dataset=dataset,
        comparison_terms=list(dict.fromkeys(m.group(0).lower() for m in COMPARISON_RE.finditer(text))),
        generalization_terms=list(dict.fromkeys(m.group(0).lower() for m in GENERALIZATION_RE.finditer(text))),
        causal_terms=list(dict.fromkeys(m.group(0).lower() for m in CAUSAL_RE.finditer(text))),
    )


def _extract_numeric_float(val_str: str) -> Optional[float]:
    m = re.match(r"(\d+(?:\.\d+)?)", val_str.strip())
    return float(m.group(1)) if m else None


def _compare_attributes(
    claim_attr: StructuredAttributes,
    ev_attr: StructuredAttributes,
    claim_text: str,
    evidence_text: str,
) -> tuple[list[AttributeComparisonRow], float, bool, bool]:
    """
    Returns (rows, numeric_agreement_score, has_hard_numeric_conflict, missing_numeric_evidence).
    """
    rows: list[AttributeComparisonRow] = []
    has_conflict = False
    missing_numeric = False

    # Metric comparison (check if the claim's specific metric appears in combined evidence)
    ev_lower = evidence_text.lower()
    if claim_attr.metric:
        claim_metric_in_ev = False
        for kw, label in METRIC_KEYWORDS:
            if label == claim_attr.metric and kw in ev_lower:
                claim_metric_in_ev = True
                break
        if claim_metric_in_ev or (ev_attr.metric and ev_attr.metric == claim_attr.metric):
            m_match = "yes"
            ev_metric_display = claim_attr.metric
        elif ev_attr.metric:
            m_match = "partial"
            ev_metric_display = ev_attr.metric
        else:
            m_match = "missing"
            ev_metric_display = "Not reported in retrieved passage"
        rows.append(
            AttributeComparisonRow(
                attribute="Metric",
                claim_value=claim_attr.metric,
                evidence_value=ev_metric_display,
                match=m_match,
            )
        )

    # Dataset comparison (check if the claim's specific dataset appears in combined evidence)
    claim_dataset_in_ev = False
    if claim_attr.dataset:
        claim_ds_token = claim_attr.dataset.lower().split()[0]
        claim_dataset_in_ev = claim_ds_token in ev_lower
        if claim_dataset_in_ev or (ev_attr.dataset and claim_ds_token in ev_attr.dataset.lower()):
            d_match = "yes"
            ev_ds_display = claim_attr.dataset
        elif ev_attr.dataset:
            d_match = "partial"
            ev_ds_display = ev_attr.dataset
        else:
            d_match = "missing"
            ev_ds_display = "Not specified in retrieved passage"
        rows.append(
            AttributeComparisonRow(
                attribute="Dataset / Scope",
                claim_value=claim_attr.dataset,
                evidence_value=ev_ds_display,
                match=d_match,
            )
        )

    # Numerical comparison
    num_score = 0.75
    if claim_attr.values:
        c_val = claim_attr.values[0]
        c_num = _extract_numeric_float(c_val)
        c_has_pct = "%" in c_val or "percent" in c_val

        ev_nums = [(_extract_numeric_float(v), v) for v in ev_attr.values if _extract_numeric_float(v) is not None]
        # Exact match check
        exact_hit = any(c_num is not None and en is not None and abs(c_num - en) <= 0.15 for en, _ in ev_nums)

        if exact_hit:
            num_score = 1.0
            rows.append(
                AttributeComparisonRow(
                    attribute="Reported Value",
                    claim_value=c_val,
                    evidence_value=next(ev_s for en, ev_s in ev_nums if c_num is not None and en is not None and abs(c_num - en) <= 0.15),
                    match="yes",
                )
            )
        elif not ev_nums:
            missing_numeric = True
            num_score = 0.25
            rows.append(
                AttributeComparisonRow(
                    attribute="Reported Value",
                    claim_value=c_val,
                    evidence_value="No quantitative value in retrieved evidence",
                    match="missing",
                )
            )
        else:
            # Same unit/metric/dataset with a different reported number -> likely numerical contradiction!
            same_unit_ev = [
                (en, ev_s)
                for en, ev_s in ev_nums
                if (c_has_pct and ("%" in ev_s or "percent" in ev_s)) or (not c_has_pct and "%" not in ev_s)
            ]
            metric_aligned = bool(
                claim_attr.metric and (
                    claim_attr.metric == ev_attr.metric
                    or any(label == claim_attr.metric and kw in ev_lower for kw, label in METRIC_KEYWORDS)
                )
            )
            dataset_aligned = bool(claim_dataset_in_ev or (claim_attr.dataset and claim_attr.dataset == ev_attr.dataset))
            if same_unit_ev and (metric_aligned or dataset_aligned):
                has_conflict = True
                num_score = 0.05
                rows.append(
                    AttributeComparisonRow(
                        attribute="Reported Value",
                        claim_value=c_val,
                        evidence_value=same_unit_ev[0][1],
                        match="no",
                    )
                )
            else:
                missing_numeric = True
                num_score = 0.30
                rows.append(
                    AttributeComparisonRow(
                        attribute="Reported Value",
                        claim_value=c_val,
                        evidence_value=ev_nums[0][1],
                        match="partial",
                    )
                )

    # Generalization scope check
    if claim_attr.generalization_terms and not ev_attr.generalization_terms:
        rows.append(
            AttributeComparisonRow(
                attribute="Claim Scope",
                claim_value=", ".join(claim_attr.generalization_terms),
                evidence_value="Specific evaluated benchmarks/tasks only",
                match="partial",
            )
        )

    return rows, num_score, has_conflict, missing_numeric


def _lexical_stem_overlap(claim_text: str, evidence_text: str) -> float:
    stop = {"the", "a", "an", "of", "to", "in", "for", "on", "with", "by", "from", "and", "or", "is", "are", "was", "were", "that", "this", "as", "be"}
    c_words = [w[:5] for w in re.findall(r"[a-z0-9]+", claim_text.lower()) if w not in stop and len(w) > 2]
    e_words = {w[:5] for w in re.findall(r"[a-z0-9]+", evidence_text.lower()) if w not in stop and len(w) > 2}
    if not c_words:
        return 0.0
    hits = sum(1 for w in c_words if w in e_words)
    return round(hits / len(c_words), 4)


def verify_claim(
    extracted: ExtractedClaim,
    resolved_refs: list[ResolvedReference],
    evidence_passages: list[EvidencePassage],
    coverage: EvidenceCoverage,
    abstention_threshold: float = 0.60,
) -> VerifiedClaim:
    # Citation confidence = max confidence across linked references
    citation_conf = max((r.citation_confidence for r in resolved_refs), default=0.0)
    ref_ids = [r.id for r in resolved_refs]

    claim_attr = extract_structured_attributes(extracted.claim_text)
    combined_evidence_text = " ".join(p.text for p in evidence_passages)
    ev_attr = extract_structured_attributes(combined_evidence_text) if combined_evidence_text else StructuredAttributes()

    # Deterministic safeguard 1: No resolved references or fabricated/not-found references
    statuses = {r.existence_status for r in resolved_refs}
    if not resolved_refs or statuses.issubset({ExistenceStatus.NOT_FOUND, ExistenceStatus.FABRICATION_SUSPECTED}):
        reason = (
            "Cited reference could not be verified in academic databases; claim support cannot be established."
        )
        return VerifiedClaim(
            claim_id=extracted.claim_id,
            original_sentence=extracted.original_sentence,
            claim_text=extracted.claim_text,
            is_atomic=extracted.is_atomic,
            implicit_context=extracted.implicit_context,
            citation_keys=extracted.citation_keys,
            reference_ids=ref_ids,
            location=extracted.location,
            verdict=SupportVerdict.UNVERIFIABLE,
            raw_verdict=SupportVerdict.UNVERIFIABLE,
            abstained=True,
            abstention_reason=reason,
            citation_confidence=round(citation_conf, 3),
            verdict_confidence=0.22,
            evidence_coverage=EvidenceCoverage.NONE,
            explanation=reason,
            recommended_action="remove",
            claim_attributes=claim_attr,
            evidence_attributes=ev_attr,
            evidence_passages=[],
        )

    # Deterministic safeguard 2: API unavailable
    if statuses == {ExistenceStatus.VERIFICATION_UNAVAILABLE}:
        reason = "Verification infrastructure (academic metadata APIs) was unavailable."
        return VerifiedClaim(
            claim_id=extracted.claim_id,
            original_sentence=extracted.original_sentence,
            claim_text=extracted.claim_text,
            is_atomic=extracted.is_atomic,
            implicit_context=extracted.implicit_context,
            citation_keys=extracted.citation_keys,
            reference_ids=ref_ids,
            location=extracted.location,
            verdict=SupportVerdict.UNVERIFIABLE,
            raw_verdict=SupportVerdict.UNVERIFIABLE,
            abstained=True,
            abstention_reason=reason,
            citation_confidence=0.0,
            verdict_confidence=0.10,
            evidence_coverage=EvidenceCoverage.NONE,
            explanation=reason,
            recommended_action="disclose_uncertainty",
            claim_attributes=claim_attr,
            evidence_attributes=ev_attr,
        )

    # Deterministic safeguard 3: Ambiguous publication match
    if ExistenceStatus.AMBIGUOUS_MATCH in statuses and len(statuses) == 1:
        reason = "Ambiguous publication match: multiple candidate papers exist for this citation."
        return VerifiedClaim(
            claim_id=extracted.claim_id,
            original_sentence=extracted.original_sentence,
            claim_text=extracted.claim_text,
            is_atomic=extracted.is_atomic,
            implicit_context=extracted.implicit_context,
            citation_keys=extracted.citation_keys,
            reference_ids=ref_ids,
            location=extracted.location,
            verdict=SupportVerdict.UNVERIFIABLE,
            raw_verdict=SupportVerdict.UNVERIFIABLE,
            abstained=True,
            abstention_reason=reason,
            citation_confidence=round(citation_conf, 3),
            verdict_confidence=0.38,
            evidence_coverage=coverage,
            explanation=reason,
            recommended_action="disclose_uncertainty",
            claim_attributes=claim_attr,
            evidence_attributes=ev_attr,
            evidence_passages=evidence_passages,
        )

    # Deterministic safeguard 4: Metadata only (no abstract or full text)
    if coverage in (EvidenceCoverage.NONE, EvidenceCoverage.METADATA_ONLY) or not evidence_passages:
        reason = "Only bibliographic metadata is available. Claim support cannot be verified without abstract or full-text evidence."
        return VerifiedClaim(
            claim_id=extracted.claim_id,
            original_sentence=extracted.original_sentence,
            claim_text=extracted.claim_text,
            is_atomic=extracted.is_atomic,
            implicit_context=extracted.implicit_context,
            citation_keys=extracted.citation_keys,
            reference_ids=ref_ids,
            location=extracted.location,
            verdict=SupportVerdict.UNVERIFIABLE,
            raw_verdict=SupportVerdict.UNVERIFIABLE,
            abstained=True,
            abstention_reason=reason,
            citation_confidence=round(citation_conf, 3),
            verdict_confidence=0.35,
            evidence_coverage=coverage,
            explanation=reason,
            recommended_action="disclose_uncertainty",
            claim_attributes=claim_attr,
            evidence_attributes=ev_attr,
        )

    # Structured comparison & NLI-style heuristic scoring
    comp_rows, numeric_score, has_conflict, missing_numeric = _compare_attributes(
        claim_attr, ev_attr, extracted.claim_text, combined_evidence_text
    )
    top_ret_score = evidence_passages[0].retrieval_score if evidence_passages else 0.0
    stem_overlap = _lexical_stem_overlap(extracted.claim_text, combined_evidence_text)

    coverage_score_map = {
        EvidenceCoverage.FULL_TEXT: 0.92,
        EvidenceCoverage.RESULTS_SECTION: 0.85,
        EvidenceCoverage.ABSTRACT: 0.58,
        EvidenceCoverage.METADATA_ONLY: 0.15,
        EvidenceCoverage.NONE: 0.0,
    }
    cov_score = coverage_score_map.get(coverage, 0.3)

    # Compute NLI-like probabilities
    overgeneralized = bool(claim_attr.generalization_terms and not ev_attr.generalization_terms)
    if has_conflict:
        entail, contra, neut = 0.08, 0.84, 0.08
    elif missing_numeric and coverage == EvidenceCoverage.ABSTRACT:
        entail, contra, neut = 0.16, 0.10, 0.74
    elif missing_numeric and stem_overlap >= 0.35:
        entail, contra, neut = 0.44, 0.14, 0.42
    elif missing_numeric:
        entail, contra, neut = 0.22, 0.10, 0.68
    elif overgeneralized and stem_overlap >= 0.35:
        entail, contra, neut = 0.56, 0.16, 0.28
    elif stem_overlap >= 0.45 and numeric_score >= 0.75:
        entail, contra, neut = 0.84, 0.04, 0.12
    elif stem_overlap >= 0.28:
        entail, contra, neut = 0.58, 0.08, 0.34
    else:
        entail, contra, neut = 0.20, 0.12, 0.68

    nli = NLIScores(entailment=round(entail, 3), contradiction=round(contra, 3), neutral=round(neut, 3))

    # Determine raw verdict
    if has_conflict:
        raw_verdict = SupportVerdict.UNSUPPORTED
        explanation = (
            "Numerical discrepancy detected between the claim and retrieved evidence from the cited publication."
        )
        action = "revise"
    elif missing_numeric and coverage == EvidenceCoverage.ABSTRACT:
        raw_verdict = SupportVerdict.UNVERIFIABLE
        explanation = (
            "The claim contains a specific quantitative figure that is not reported in the accessible abstract. "
            "Full-text evidence is required before concluding whether the claim is supported or unsupported."
        )
        action = "disclose_uncertainty"
    elif missing_numeric and stem_overlap >= 0.35:
        raw_verdict = SupportVerdict.PARTIALLY_SUPPORTED
        explanation = (
            "The retrieved evidence supports the general direction of the claim, but does not establish the specific "
            "quantitative figure stated by the writer."
        )
        action = "revise"
    elif overgeneralized and stem_overlap >= 0.35:
        raw_verdict = SupportVerdict.PARTIALLY_SUPPORTED
        explanation = (
            "The evidence supports improvements on specific evaluated tasks, but the claim generalizes more broadly "
            "than the reported results."
        )
        action = "revise"
    elif entail >= 0.72 and numeric_score >= 0.75:
        raw_verdict = SupportVerdict.SUPPORTED
        explanation = (
            "The retrieved passage directly supports the claim, and extracted metrics/values are consistent."
        )
        action = "keep"
    elif entail >= 0.50:
        raw_verdict = SupportVerdict.PARTIALLY_SUPPORTED
        explanation = (
            "Retrieved passages relate closely to the claim, though some details or scope qualifiers are not fully confirmed."
        )
        action = "revise"
    else:
        raw_verdict = SupportVerdict.UNVERIFIABLE
        explanation = (
            "Available evidence does not contain sufficient information to reliably verify or refute this claim."
        )
        action = "disclose_uncertainty"

    # Weighted verdict confidence formula from blueprint:
    # C = 0.25*R + 0.20*E + 0.25*N + 0.15*M + 0.15*A
    r_sig = min(1.0, max(0.0, top_ret_score * 1.15))
    e_sig = cov_score
    n_sig = max(entail, contra) if raw_verdict != SupportVerdict.UNVERIFIABLE else max(neut * 0.55, 0.30)
    m_sig = numeric_score
    a_sig = 0.88 if (has_conflict or entail >= 0.72) else (0.72 if raw_verdict == SupportVerdict.PARTIALLY_SUPPORTED else 0.45)

    verdict_conf = round(
        min(0.97, max(0.15, 0.25 * r_sig + 0.20 * e_sig + 0.25 * n_sig + 0.15 * m_sig + 0.15 * a_sig)),
        3,
    )

    signals = SignalBreakdown(
        retrieval_relevance=round(r_sig, 3),
        evidence_coverage=round(e_sig, 3),
        nli_confidence=round(n_sig, 3),
        metadata_agreement=round(m_sig, 3),
        method_agreement=round(a_sig, 3),
    )

    # Selective prediction / calibrated abstention
    abstained = False
    abstention_reason: Optional[str] = None
    final_verdict = raw_verdict

    if raw_verdict == SupportVerdict.UNVERIFIABLE:
        abstained = True
        abstention_reason = explanation
    elif verdict_conf < abstention_threshold:
        final_verdict = SupportVerdict.UNVERIFIABLE
        abstained = True
        abstention_reason = (
            f"Abstained because verdict confidence ({verdict_conf:.0%}) is below the configured threshold "
            f"({abstention_threshold:.0%}). Initial signal: {raw_verdict.value.replace('_', ' ')}."
        )
        action = "disclose_uncertainty"

    return VerifiedClaim(
        claim_id=extracted.claim_id,
        original_sentence=extracted.original_sentence,
        claim_text=extracted.claim_text,
        is_atomic=extracted.is_atomic,
        implicit_context=extracted.implicit_context,
        citation_keys=extracted.citation_keys,
        reference_ids=ref_ids,
        location=extracted.location,
        verdict=final_verdict,
        raw_verdict=raw_verdict,
        abstained=abstained,
        abstention_reason=abstention_reason,
        citation_confidence=round(citation_conf, 3),
        verdict_confidence=verdict_conf,
        evidence_coverage=coverage,
        explanation=explanation,
        recommended_action=action,
        nli_scores=nli,
        signal_breakdown=signals,
        claim_attributes=claim_attr,
        evidence_attributes=ev_attr,
        attribute_comparison=comp_rows,
        evidence_passages=evidence_passages,
    )
