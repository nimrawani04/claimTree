from __future__ import annotations

import re
from typing import Optional

from ..config import (
    NLI_CONTRADICTION_THRESHOLD,
    NLI_DECISION_MARGIN,
    NLI_ENTAILMENT_THRESHOLD,
    NLI_PARTIAL_THRESHOLD,
)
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
from .nli import predict_claim_against_passages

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


def _numeric_mentions(text: str) -> list[dict[str, object]]:
    """Extract numeric assertions together with the sentence that gives them meaning."""
    pattern = re.compile(
        r"(?<![A-Za-z0-9.-])(?P<number>\d+(?:,\d{3})*(?:\.\d+)?)\s*"
        r"(?P<unit>percentage\s+points?|percent\s+points?|%|percent(?:age)?|trillion|billion|million|thousand|"
        r"bleu|days?|hours?|seconds?|milliseconds?|ms|gpus?|parameters?|params?|tokens?|x)?(?![A-Za-z])",
        re.IGNORECASE,
    )
    sentences = [
        part.strip()
        for block in re.split(r"[\r\n]+", text)
        for part in re.split(r"(?<=[.!?])\s+", block)
        if part.strip()
    ]
    mentions: list[dict[str, object]] = []
    for sentence in sentences:
        # Split compound assertions so each value retains its own metric/dataset.
        # Carry the subject into a following numeric clause when the author omits it:
        # "BERT scores 80.5% on GLUE and 86.7% on MultiNLI".
        subject_match = re.match(
            r"^\s*((?:The\s+)?[A-Z][A-Za-z0-9_-]*(?:\s+[a-z][A-Za-z0-9_-]*)?)\s+"
            r"(?=(?:achieves?|achieved|scores?|scored|contains?|has|reaches?|reached|"
            r"obtains?|obtained|reports?|reported|records?|recorded|was|is)\b)",
            sentence,
        )
        subject_prefix = subject_match.group(1).strip() if subject_match else ""
        clauses = re.split(r"\s+(?:and|whereas|while)\s+(?=\d)", sentence, flags=re.IGNORECASE)
        for clause_index, clause in enumerate(clauses):
            if clause_index and subject_prefix and not _leading_entity_markers(clause):
                clause = f"{subject_prefix} {clause}"
            for match in pattern.finditer(clause):
                raw_number = match.group("number").replace(",", "")
                value = float(raw_number)
                raw_unit = (match.group("unit") or "").lower().strip()
                if not raw_unit and value.is_integer() and 1900 <= value <= 2030:
                    continue

                unit = raw_unit
                multiplier = 1.0
                if unit in {"percent", "percentage", "%"}:
                    unit = "%"
                elif unit in {"percent point", "percent points", "percentage point", "percentage points"}:
                    unit = "percentage_points"
                elif unit in {"trillion"}:
                    multiplier, unit = 1_000_000_000_000.0, "scaled_count"
                elif unit in {"billion"}:
                    multiplier, unit = 1_000_000_000.0, "scaled_count"
                elif unit in {"million"}:
                    multiplier, unit = 1_000_000.0, "scaled_count"
                elif unit in {"thousand"}:
                    multiplier, unit = 1_000.0, "scaled_count"
                elif unit in {"day", "days"}:
                    unit = "days"
                elif unit in {"hour", "hours"}:
                    unit = "hours"
                elif unit in {"second", "seconds"}:
                    unit = "seconds"
                elif unit in {"millisecond", "milliseconds", "ms"}:
                    unit = "milliseconds"
                elif unit in {"gpu", "gpus"}:
                    unit = "gpus"
                elif unit in {"parameter", "parameters", "param", "params"}:
                    unit = "parameters"
                elif unit in {"token", "tokens"}:
                    unit = "tokens"

                # Prefer the nearest comma-delimited scientific result phrase.
                # Abstracts often list several benchmarks in one sentence:
                # "... GLUE score to 80.5%, MultiNLI accuracy to 86.7% ..."
                # The local phrase prevents those two metrics from contaminating
                # one another during numeric comparison.
                local_start = max(clause.rfind(",", 0, match.start()), clause.rfind(";", 0, match.start())) + 1
                local_context = clause[local_start:].strip()
                if clause_index and subject_prefix and not _leading_entity_markers(local_context):
                    local_context = f"{subject_prefix} {local_context}"

                mentions.append(
                    {
                        "value": value * multiplier,
                        "unit": unit or None,
                        "raw": match.group(0).strip(),
                        "context": local_context,
                    }
                )
    return mentions


def _context_tokens(text: str) -> set[str]:
    stop = {
        "the", "a", "an", "of", "to", "in", "for", "on", "with", "by", "from", "and",
        "or", "is", "are", "was", "were", "be", "been", "being", "that", "this", "as",
        "achieve", "achieves", "achieved", "obtain", "obtains", "obtained", "report",
        "reports", "reported", "show", "shows", "showed", "score", "scores", "result",
        "results", "using", "used", "model", "models", "task", "tasks", "benchmark",
        "benchmarks", "approximately", "about", "around",
    }
    tokens = re.findall(r"[a-z]+(?:-\d+)?", text.lower())
    return {token for token in tokens if token not in stop and len(token) > 2}


def _leading_entity_markers(text: str) -> set[str]:
    """Find model/dataset identifiers without mistaking sentence starters for entities."""
    generic = {
        "the", "our", "their", "this", "these", "those", "we", "they", "model",
        "models", "system", "method", "approach", "architecture", "paper", "study",
        "results", "result", "experiments", "experiment", "a", "an", "building",
        "however", "therefore", "moreover", "furthermore",
    }
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9_-]*", text)
    markers: set[str] = set()
    for index, token in enumerate(tokens):
        lower = token.lower()
        if lower in generic:
            continue
        # Acronyms and versioned names are strong subject identifiers anywhere
        # in a sentence (BERT, GPT-3, BERT_LARGE).
        if token.isupper() or any(ch.isdigit() for ch in token) or "_" in token:
            # Benchmark/model variants such as BERT_LARGE retain the base
            # model identity for claim-to-paper evidence alignment.
            base_identifier = lower.split("_", 1)[0]
            markers.add(base_identifier)
        # Title-case names are useful after the sentence-initial token, but
        # ordinary sentence starters are deliberately excluded.
        elif (
            len(token) > 2
            and token[0].isupper()
            and (
                index > 0 and token[1:].islower()
                or any(char.isupper() for char in token[1:])
            )
        ):
            # Mixed-case names such as RoBERTa are identifiers even at the
            # start of a sentence; ordinary words such as "On" are not.
            markers.add(lower)
    return markers


def _normalize_dataset_label(value: Optional[str]) -> str:
    """Normalize common dataset label variants without merging distinct datasets."""
    if not value:
        return ""
    normalized = re.sub(r"\s+", " ", value.lower()).strip()
    normalized = re.sub(r"\b(benchmark|dataset|score)\b", "", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    aliases = {
        "glue": "glue",
        "the glue": "glue",
        "multi nli": "multinli",
    }
    return aliases.get(normalized, normalized)


def _numeric_context_matches(claim_context: str, evidence_context: str) -> bool:
    """Avoid comparing numbers that belong to different metrics, datasets or subjects."""
    claim_attr = extract_structured_attributes(claim_context)
    evidence_attr = extract_structured_attributes(evidence_context)

    if claim_attr.metric and evidence_attr.metric and claim_attr.metric != evidence_attr.metric:
        return False
    if claim_attr.dataset and evidence_attr.dataset:
        claim_dataset = _normalize_dataset_label(claim_attr.dataset)
        evidence_dataset = _normalize_dataset_label(evidence_attr.dataset)
        if claim_dataset != evidence_dataset:
            return False

    claim_tokens = _context_tokens(claim_context)
    evidence_tokens = _context_tokens(evidence_context)
    shared = claim_tokens & evidence_tokens

    dataset_match = bool(
        claim_attr.dataset
        and evidence_attr.dataset
        and _normalize_dataset_label(claim_attr.dataset)
        == _normalize_dataset_label(evidence_attr.dataset)
    )
    metric_match = bool(claim_attr.metric and evidence_attr.metric and claim_attr.metric == evidence_attr.metric)

    # Dataset/metric labels are not model or method identities. Remove them
    # before comparing leading named entities (e.g. WMT must not clash with
    # Transformer merely because the results sentence starts with the dataset).
    claim_entities = _leading_entity_markers(claim_context)
    evidence_entities = _leading_entity_markers(evidence_context)
    if claim_attr.dataset:
        dataset_terms = _context_tokens(claim_attr.dataset)
        claim_entities -= dataset_terms
        evidence_entities -= dataset_terms
    if evidence_attr.dataset:
        dataset_terms = _context_tokens(evidence_attr.dataset)
        claim_entities -= dataset_terms
        evidence_entities -= dataset_terms
    if claim_attr.metric:
        metric_token = claim_attr.metric.lower().replace(" score", "")
        claim_entities.discard(metric_token)
        evidence_entities.discard(metric_token)
    if evidence_attr.metric:
        metric_token = evidence_attr.metric.lower().replace(" score", "")
        claim_entities.discard(metric_token)
        evidence_entities.discard(metric_token)

    if claim_entities and evidence_entities and claim_entities.isdisjoint(evidence_entities):
        return False

    if dataset_match and metric_match:
        return True

    minimum_shared = 1 if len(claim_tokens) <= 4 else 2
    overlap_ratio = len(shared) / max(len(claim_tokens), 1)
    return len(shared) >= minimum_shared and overlap_ratio >= 0.25


def _compare_attributes(
    claim_attr: StructuredAttributes,
    ev_attr: StructuredAttributes,
    claim_text: str,
    evidence_text: str,
) -> tuple[list[AttributeComparisonRow], float, bool, bool]:
    """
    Compare claim attributes without mixing figures from unrelated evidence contexts.

    Returns (rows, numeric_agreement_score, has_hard_numeric_conflict,
    missing_numeric_evidence).
    """
    rows: list[AttributeComparisonRow] = []
    has_conflict = False
    missing_numeric = False
    ev_lower = evidence_text.lower()

    # Metric comparison (informational; quantitative verdicts use sentence-level checks below).
    if claim_attr.metric:
        evidence_metrics = {
            label
            for keyword, label in METRIC_KEYWORDS
            if re.search(rf"\b{re.escape(keyword)}\b", ev_lower)
        }
        if claim_attr.metric in evidence_metrics:
            metric_match, metric_display = "yes", claim_attr.metric
        elif evidence_metrics:
            metric_match, metric_display = "partial", ", ".join(sorted(evidence_metrics))
        else:
            metric_match, metric_display = "missing", "Not reported in retrieved passage"
        rows.append(
            AttributeComparisonRow(
                attribute="Metric",
                claim_value=claim_attr.metric,
                evidence_value=metric_display,
                match=metric_match,
            )
        )

    claim_dataset = claim_attr.dataset
    if claim_dataset:
        dataset_present = claim_dataset.lower() in ev_lower
        rows.append(
            AttributeComparisonRow(
                attribute="Dataset / Scope",
                claim_value=claim_dataset,
                evidence_value=claim_dataset if dataset_present else (
                    ev_attr.dataset or "Not specified in retrieved passage"
                ),
                match="yes" if dataset_present else ("partial" if ev_attr.dataset else "missing"),
            )
        )

    claim_mentions = _numeric_mentions(claim_text)
    evidence_mentions = _numeric_mentions(evidence_text)
    num_score = 0.75

    if claim_mentions:
        matched_claims = 0
        mismatched_claims: list[tuple[dict[str, object], dict[str, object]]] = []
        matched_evidence: list[str] = []

        for claim_mention in claim_mentions:
            claim_unit = claim_mention["unit"]
            relevant: list[dict[str, object]] = []
            for evidence_mention in evidence_mentions:
                evidence_unit = evidence_mention["unit"]
                if claim_unit != evidence_unit:
                    continue
                if _numeric_context_matches(
                    str(claim_mention["context"]),
                    str(evidence_mention["context"]),
                ):
                    relevant.append(evidence_mention)

            if not relevant:
                continue

            claim_value = float(claim_mention["value"])
            exact = next(
                (
                    mention for mention in relevant
                    if abs(claim_value - float(mention["value"]))
                    <= max(0.15, abs(claim_value) * 0.001)
                ),
                None,
            )
            if exact is not None:
                matched_claims += 1
                matched_evidence.append(str(exact["raw"]))
            else:
                # Only a figure in a matching metric/dataset/subject context can
                # contradict the claim. Other figures in the paper are ignored.
                mismatched_claims.append((claim_mention, relevant[0]))

        num_score = round(matched_claims / len(claim_mentions), 3)
        if mismatched_claims:
            has_conflict = True
            missing_numeric = matched_claims < len(claim_mentions)
        elif matched_claims < len(claim_mentions):
            missing_numeric = True

        if matched_claims == len(claim_mentions):
            comparison = "yes"
            evidence_display = ", ".join(matched_evidence)
        elif has_conflict:
            comparison = "no"
            evidence_display = ", ".join(
                str(evidence["raw"]) for _, evidence in mismatched_claims
            )
        elif matched_claims:
            comparison = "partial"
            evidence_display = ", ".join(matched_evidence) or "Only some values were located"
        else:
            comparison = "missing"
            evidence_display = "No context-matched quantitative value found"

        rows.append(
            AttributeComparisonRow(
                attribute="Reported Values",
                claim_value=", ".join(str(item["raw"]) for item in claim_mentions),
                evidence_value=evidence_display,
                match=comparison,
            )
        )

    # Scope claims down when their universal language is broader than the evidence.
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

    # Run a real NLI cross-encoder when the optional model is enabled and available.
    # A failure to load/infer returns None and deliberately falls back to the existing
    # structured heuristics; the method field makes that fallback visible in the report.
    overgeneralized = bool(claim_attr.generalization_terms and not ev_attr.generalization_terms)
    model_scores = predict_claim_against_passages(extracted.claim_text, evidence_passages)
    if model_scores is not None:
        entail = float(model_scores["entailment"])
        contra = float(model_scores["contradiction"])
        neut = float(model_scores["neutral"])
        verifier_method = "deberta_v3_small_nli+structured_rules"
    else:
        # Lightweight fallback for default installations without the optional ML extra.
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
        verifier_method = "hybrid_structured_heuristic"

    nli = NLIScores(
        entailment=round(entail, 3),
        contradiction=round(contra, 3),
        neutral=round(neut, 3),
    )

    # Deterministic scientific checks take precedence over NLI. The model evaluates
    # semantic premise/hypothesis relationships; the explicit numeric checks remain
    # the stronger guard for extracted quantitative assertions.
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
    elif missing_numeric:
        raw_verdict = SupportVerdict.UNVERIFIABLE
        explanation = (
            "The claim contains a quantitative assertion that could not be matched to a value in the retrieved evidence."
        )
        action = "disclose_uncertainty"
    elif overgeneralized and stem_overlap >= 0.35:
        raw_verdict = SupportVerdict.PARTIALLY_SUPPORTED
        explanation = (
            "The evidence supports findings on specific evaluated tasks, but the claim generalizes more broadly "
            "than the reported results."
        )
        action = "revise"
    elif model_scores is not None and (
        contra >= NLI_CONTRADICTION_THRESHOLD
        and contra >= entail + NLI_DECISION_MARGIN
    ):
        raw_verdict = SupportVerdict.UNSUPPORTED
        explanation = (
            "The NLI model found that the retrieved evidence contradicts the claim. "
            "Review the cited passage and surrounding context before making a final decision."
        )
        action = "revise"
    elif model_scores is not None and (
        entail >= NLI_ENTAILMENT_THRESHOLD
        and entail >= contra + NLI_DECISION_MARGIN
        and numeric_score >= 0.75
    ):
        raw_verdict = SupportVerdict.SUPPORTED
        explanation = (
            "The NLI model found that the retrieved evidence supports the claim, and the extracted "
            "quantitative attributes show no detected conflict."
        )
        action = "keep"
    elif model_scores is not None and entail >= NLI_PARTIAL_THRESHOLD and entail > contra:
        raw_verdict = SupportVerdict.PARTIALLY_SUPPORTED
        explanation = (
            "The NLI model found partial semantic support, but the evidence does not establish the claim strongly enough "
            "for a supported verdict."
        )
        action = "revise"
    elif model_scores is not None:
        raw_verdict = SupportVerdict.UNVERIFIABLE
        explanation = (
            "The NLI model did not find sufficiently strong entailment or contradiction in the retrieved evidence. "
            "The available passages are inconclusive."
        )
        action = "disclose_uncertainty"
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
        verifier_method=verifier_method,
    )
