from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class ExistenceStatus(str, Enum):
    VERIFIED = "verified"
    VERIFIED_WITH_DISCREPANCIES = "verified_with_discrepancies"
    AMBIGUOUS_MATCH = "ambiguous_match"
    NOT_FOUND = "not_found"
    FABRICATION_SUSPECTED = "fabrication_suspected"
    VERIFICATION_UNAVAILABLE = "verification_unavailable"


class SupportVerdict(str, Enum):
    SUPPORTED = "supported"
    PARTIALLY_SUPPORTED = "partially_supported"
    UNSUPPORTED = "unsupported"
    UNVERIFIABLE = "unverifiable"


class EvidenceCoverage(str, Enum):
    FULL_TEXT = "full_text"
    RESULTS_SECTION = "results_section"
    ABSTRACT = "abstract"
    METADATA_ONLY = "metadata_only"
    NONE = "none"


class CitationLocation(BaseModel):
    page: int = 1
    paragraph: int = 1
    section: str = "Main Text"
    char_start: Optional[int] = None
    char_end: Optional[int] = None


class ParsedReference(BaseModel):
    id: str
    key: str  # e.g., "[1]", "Vaswani et al., 2017"
    raw_reference: str
    style: str = "apa"
    title: Optional[str] = None
    authors: list[str] = Field(default_factory=list)
    year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None


class MetadataComparison(BaseModel):
    title_match: Optional[float] = None
    author_match: Optional[float] = None
    year_match: Optional[float] = None
    doi_match: Optional[float] = None
    overall_score: float = 0.0
    discrepancies: list[str] = Field(default_factory=list)


class ResolvedReference(BaseModel):
    id: str
    key: str
    raw_reference: str
    style: str
    supplied_title: Optional[str] = None
    supplied_authors: list[str] = Field(default_factory=list)
    supplied_year: Optional[int] = None
    supplied_doi: Optional[str] = None
    matched_title: Optional[str] = None
    matched_authors: list[str] = Field(default_factory=list)
    matched_year: Optional[int] = None
    matched_venue: Optional[str] = None
    matched_doi: Optional[str] = None
    matched_url: Optional[str] = None
    open_access_url: Optional[str] = None
    abstract: Optional[str] = None
    matched_sources: list[str] = Field(default_factory=list)
    existence_status: ExistenceStatus = ExistenceStatus.NOT_FOUND
    citation_confidence: float = 0.0
    comparison: MetadataComparison = Field(default_factory=MetadataComparison)
    notes: str = ""


class EvidencePassage(BaseModel):
    id: str
    reference_id: str
    section: str = "Abstract"
    page: Optional[int] = None
    paragraph: Optional[int] = None
    text: str
    source_type: EvidenceCoverage = EvidenceCoverage.ABSTRACT
    source_url: Optional[str] = None
    retrieval_score: float = 0.0
    bm25_score: float = 0.0
    semantic_score: float = 0.0


class StructuredAttributes(BaseModel):
    subject: Optional[str] = None
    metric: Optional[str] = None
    values: list[str] = Field(default_factory=list)
    unit: Optional[str] = None
    dataset: Optional[str] = None
    comparison_terms: list[str] = Field(default_factory=list)
    generalization_terms: list[str] = Field(default_factory=list)
    causal_terms: list[str] = Field(default_factory=list)


class AttributeComparisonRow(BaseModel):
    attribute: str
    claim_value: str
    evidence_value: str
    match: Literal["yes", "partial", "no", "missing"]


class NLIScores(BaseModel):
    entailment: float = 0.0
    contradiction: float = 0.0
    neutral: float = 1.0


class SignalBreakdown(BaseModel):
    retrieval_relevance: float = 0.0
    evidence_coverage: float = 0.0
    nli_confidence: float = 0.0
    metadata_agreement: float = 0.0
    method_agreement: float = 0.0


class VerifiedClaim(BaseModel):
    claim_id: str
    original_sentence: str
    claim_text: str
    is_atomic: bool = False
    implicit_context: bool = False
    citation_keys: list[str] = Field(default_factory=list)
    reference_ids: list[str] = Field(default_factory=list)
    location: CitationLocation = Field(default_factory=CitationLocation)
    verdict: SupportVerdict = SupportVerdict.UNVERIFIABLE
    raw_verdict: SupportVerdict = SupportVerdict.UNVERIFIABLE
    abstained: bool = False
    abstention_reason: Optional[str] = None
    citation_confidence: float = 0.0
    verdict_confidence: float = 0.0
    evidence_coverage: EvidenceCoverage = EvidenceCoverage.NONE
    explanation: str = ""
    recommended_action: Literal["keep", "revise", "remove", "disclose_uncertainty"] = "disclose_uncertainty"
    nli_scores: NLIScores = Field(default_factory=NLIScores)
    signal_breakdown: SignalBreakdown = Field(default_factory=SignalBreakdown)
    claim_attributes: StructuredAttributes = Field(default_factory=StructuredAttributes)
    evidence_attributes: StructuredAttributes = Field(default_factory=StructuredAttributes)
    attribute_comparison: list[AttributeComparisonRow] = Field(default_factory=list)
    evidence_passages: list[EvidencePassage] = Field(default_factory=list)
    verifier_method: str = "hybrid_structured_heuristic"


class DocumentSummary(BaseModel):
    total_claims: int = 0
    total_references: int = 0
    supported: int = 0
    partially_supported: int = 0
    unsupported: int = 0
    unverifiable: int = 0
    verified_references: int = 0
    discrepancy_references: int = 0
    ambiguous_references: int = 0
    not_found_references: int = 0
    suspected_fabricated: int = 0
    unavailable_references: int = 0
    full_text_available: int = 0
    abstract_only: int = 0
    metadata_only: int = 0
    abstained_count: int = 0
    average_verdict_confidence: float = 0.0


class VerificationReport(BaseModel):
    document_id: str
    filename: str
    input_type: Literal["text", "pdf", "sample"] = "text"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"))
    abstention_threshold: float = 0.60
    mode: str = "claim_support"
    offline_mode: bool = False
    summary: DocumentSummary = Field(default_factory=DocumentSummary)
    references: list[ResolvedReference] = Field(default_factory=list)
    claims: list[VerifiedClaim] = Field(default_factory=list)
    databases_queried: list[str] = Field(default_factory=list)
    models_used: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    processing_time_ms: int = 0


class VerifyTextRequest(BaseModel):
    text: str = Field(..., min_length=10, description="Text containing academic citations to verify")
    filename: str = Field(default="Pasted Text")
    abstention_threshold: float = Field(default=0.60, ge=0.0, le=1.0)
    use_live_apis: bool = Field(default=True)
    mode: Literal["existence_only", "claim_support"] = "claim_support"


class DocumentListItem(BaseModel):
    document_id: str
    filename: str
    input_type: str
    created_at: str
    total_claims: int
    total_references: int
    supported: int
    partially_supported: int
    unsupported: int
    unverifiable: int
    processing_time_ms: int


class ReviewerOverrideRequest(BaseModel):
    reviewer_verdict: SupportVerdict
    reviewer_comment: str = ""
