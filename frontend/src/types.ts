export type ExistenceStatus =
  | 'verified'
  | 'verified_with_discrepancies'
  | 'ambiguous_match'
  | 'not_found'
  | 'fabrication_suspected'
  | 'verification_unavailable'

export type SupportVerdict =
  | 'supported'
  | 'partially_supported'
  | 'unsupported'
  | 'unverifiable'

export type EvidenceCoverage =
  | 'full_text'
  | 'results_section'
  | 'abstract'
  | 'metadata_only'
  | 'none'

export interface CitationLocation {
  page: number
  paragraph: number
  section: string
}

export interface MetadataComparison {
  title_match: number | null
  author_match: number | null
  year_match: number | null
  doi_match: number | null
  overall_score: number
  discrepancies: string[]
}

export interface ResolvedReference {
  id: string
  key: string
  raw_reference: string
  style: string
  supplied_title: string | null
  supplied_authors: string[]
  supplied_year: number | null
  supplied_doi: string | null
  matched_title: string | null
  matched_authors: string[]
  matched_year: number | null
  matched_venue: string | null
  matched_doi: string | null
  matched_url: string | null
  open_access_url: string | null
  abstract: string | null
  matched_sources: string[]
  existence_status: ExistenceStatus
  citation_confidence: number
  comparison: MetadataComparison
  notes: string
}

export interface EvidencePassage {
  id: string
  reference_id: string
  section: string
  page: number | null
  paragraph: number | null
  text: string
  source_type: EvidenceCoverage
  source_url: string | null
  retrieval_score: number
  bm25_score: number
  semantic_score: number
}

export interface AttributeComparisonRow {
  attribute: string
  claim_value: string
  evidence_value: string
  match: 'yes' | 'partial' | 'no' | 'missing'
}

export interface NLIScores {
  entailment: number
  contradiction: number
  neutral: number
}

export interface SignalBreakdown {
  retrieval_relevance: number
  evidence_coverage: number
  nli_confidence: number
  metadata_agreement: number
  method_agreement: number
}

export interface VerifiedClaim {
  claim_id: string
  original_sentence: string
  claim_text: string
  is_atomic: boolean
  implicit_context: boolean
  citation_keys: string[]
  reference_ids: string[]
  location: CitationLocation
  verdict: SupportVerdict
  raw_verdict: SupportVerdict
  abstained: boolean
  abstention_reason: string | null
  citation_confidence: number
  verdict_confidence: number
  evidence_coverage: EvidenceCoverage
  explanation: string
  recommended_action: 'keep' | 'revise' | 'remove' | 'disclose_uncertainty'
  nli_scores: NLIScores
  signal_breakdown: SignalBreakdown
  attribute_comparison: AttributeComparisonRow[]
  evidence_passages: EvidencePassage[]
  verifier_method: string
}

export interface DocumentSummary {
  total_claims: number
  total_references: number
  supported: number
  partially_supported: number
  unsupported: number
  unverifiable: number
  verified_references: number
  discrepancy_references: number
  ambiguous_references: number
  not_found_references: number
  suspected_fabricated: number
  unavailable_references: number
  full_text_available: number
  abstract_only: number
  metadata_only: number
  abstained_count: number
  average_verdict_confidence: number
}

export interface VerificationReport {
  document_id: string
  filename: string
  input_type: 'text' | 'pdf' | 'sample'
  created_at: string
  abstention_threshold: number
  mode: string
  offline_mode: boolean
  summary: DocumentSummary
  references: ResolvedReference[]
  claims: VerifiedClaim[]
  databases_queried: string[]
  models_used: string[]
  limitations: string[]
  processing_time_ms: number
}

export interface SampleCase {
  id: string
  title: string
  description: string
  text: string
}

export interface DocumentListItem {
  document_id: string
  filename: string
  input_type: string
  created_at: string
  total_claims: number
  total_references: number
  supported: number
  partially_supported: number
  unsupported: number
  unverifiable: number
  processing_time_ms: number
}

export interface ThresholdCurvePoint {
  threshold: number
  judged_count: number
  total_claims: number
  coverage_pct: number
  abstention_pct: number
  avg_judged_confidence_pct: number
}

export interface RecentSeriesItem {
  document_id: string
  filename: string
  total_claims: number
  supported: number
  unsupported: number
  avg_verdict_confidence: number
}

export interface WorkspaceStats {
  total_documents: number
  total_claims: number
  total_references: number
  verified_references: number
  discrepancy_references: number
  ambiguous_references: number
  not_found_references: number
  suspected_fabricated: number
  unavailable_references: number
  verdict_counts: Record<SupportVerdict, number>
  coverage_counts: Record<EvidenceCoverage, number>
  style_counts: Record<string, number>
  databases_used: string[]
  avg_citation_confidence: number
  avg_verdict_confidence: number
  reviewer_overrides: number
  recent_series: RecentSeriesItem[]
  threshold_curve: ThresholdCurvePoint[]
}
