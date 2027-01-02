import { useEffect, useState } from 'react'
import {
  ArrowLeft,
  ArrowUpRight,
  Check,
  Copy,
  ExternalLink,
  Info,
  Save,
  ShieldCheck,
} from 'lucide-react'
import type { ResolvedReference, SupportVerdict, VerifiedClaim } from '../types'
import { CoverageLabel, ExistenceBadge, VerdictBadge } from './badges'

interface ClaimDetailProps {
  claim: VerifiedClaim
  references: ResolvedReference[]
  effectiveVerdict: SupportVerdict
  threshold: number
  onBack: () => void
  onOverride: (claimId: string, verdict: SupportVerdict, comment: string) => Promise<void>
}

const VERDICTS: { value: SupportVerdict; label: string }[] = [
  { value: 'supported', label: 'Supported' },
  { value: 'partially_supported', label: 'Partially supported' },
  { value: 'unsupported', label: 'Unsupported' },
  { value: 'unverifiable', label: 'Unverifiable' },
]

function ScoreLine({ label, value, tone }: { label: string; value: number; tone: 'success' | 'warning' | 'danger' | 'neutral' }) {
  const safeValue = Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0
  const fill = {
    success: 'bg-[var(--ct-success)]',
    warning: 'bg-[var(--ct-warning)]',
    danger: 'bg-[var(--ct-danger)]',
    neutral: 'bg-[var(--ct-neutral)]',
  }[tone]

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-3 text-[10px]">
        <span className="font-medium text-[var(--ct-muted-strong)]">{label}</span>
        <span className="font-mono tabular text-[var(--ct-ink)]">{Math.round(safeValue * 100)}%</span>
      </div>
      <div className="h-1.5 overflow-hidden rounded-full bg-[var(--ct-soft)]">
        <div className={`h-full rounded-full ${fill}`} style={{ width: `${safeValue * 100}%` }} />
      </div>
    </div>
  )
}

export function ClaimDetail({
  claim,
  references,
  effectiveVerdict,
  threshold,
  onBack,
  onOverride,
}: ClaimDetailProps) {
  const [overrideVerdict, setOverrideVerdict] = useState<SupportVerdict>(effectiveVerdict)
  const [overrideComment, setOverrideComment] = useState('')
  const [saving, setSaving] = useState(false)
  const [savedMsg, setSavedMsg] = useState<string | null>(null)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [copiedClaim, setCopiedClaim] = useState(false)

  useEffect(() => {
    setOverrideVerdict(effectiveVerdict)
    setOverrideComment('')
    setSavedMsg(null)
    setSaveError(null)
  }, [claim.claim_id, effectiveVerdict])

  const actionLabels: Record<VerifiedClaim['recommended_action'], { label: string; tone: string; description: string }> = {
    keep: { label: 'Keep claim', tone: 'text-[var(--ct-success)]', description: 'The available evidence appears consistent with this statement.' },
    revise: { label: 'Revise claim', tone: 'text-[var(--ct-warning)]', description: 'Narrow or qualify the statement to match the evidence.' },
    remove: { label: 'Replace citation', tone: 'text-[var(--ct-danger)]', description: 'The current source does not substantiate the stated claim.' },
    disclose_uncertainty: { label: 'Disclose uncertainty', tone: 'text-[var(--ct-muted-strong)]', description: 'The available evidence is not sufficient for a firm conclusion.' },
  }
  const recommended = actionLabels[claim.recommended_action] || actionLabels.disclose_uncertainty

  const linkedRefs = references.filter((reference) => claim.reference_ids.includes(reference.id))
  const usesNliModel = claim.verifier_method.startsWith('deberta_v3_small_nli')
  const verifierMethodLabel = usesNliModel
    ? 'DeBERTa NLI + structured checks'
    : 'Structured heuristic fallback'
  const thresholdAbstained = claim.raw_verdict !== 'unverifiable' && claim.verdict_confidence < threshold

  const handleCopyClaim = async () => {
    try {
      if (!navigator.clipboard?.writeText) return
      await navigator.clipboard.writeText(claim.claim_text)
      setCopiedClaim(true)
      window.setTimeout(() => setCopiedClaim(false), 1600)
    } catch {
      setCopiedClaim(false)
    }
  }

  const handleSaveOverride = async () => {
    setSaving(true)
    setSavedMsg(null)
    setSaveError(null)
    try {
      await onOverride(claim.claim_id, overrideVerdict, overrideComment.trim())
      setSavedMsg('Reviewer decision saved.')
    } catch (error) {
      setSaveError(error instanceof Error ? error.message : 'Could not save the reviewer decision. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="ct-enter space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-2 rounded-lg px-2 py-2 text-[10px] font-semibold text-[var(--ct-muted-strong)] transition-colors hover:bg-[var(--ct-hover)] hover:text-[var(--ct-ink)]"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> All claims
        </button>
        <div className="flex flex-wrap items-center gap-2 text-[9px] text-[var(--ct-muted)]">
          <span className="font-mono">{claim.claim_id}</span>
          <span>·</span>
          <span>{claim.location.section || 'Section unavailable'}</span>
          {claim.location.page > 0 && <span>· Page {claim.location.page}</span>}
        </div>
      </div>

      <section className="border-y border-[var(--ct-line)] py-5 sm:py-7">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <VerdictBadge verdict={effectiveVerdict} />
          <CoverageLabel coverage={claim.evidence_coverage} />
          {thresholdAbstained && (
            <span className="rounded-md bg-[var(--ct-soft)] px-2 py-1 text-[8px] font-semibold text-[var(--ct-muted-strong)]">
              Below current threshold ({Math.round(threshold * 100)}%)
            </span>
          )}
        </div>

        <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <h2 className="max-w-4xl text-[19px] font-semibold leading-[1.55] tracking-[-0.035em] text-[var(--ct-ink)] sm:text-[24px]">
            {claim.claim_text}
          </h2>
          <button
            type="button"
            onClick={handleCopyClaim}
            className="inline-flex shrink-0 items-center gap-1.5 self-start rounded-lg border border-[var(--ct-line)] px-2.5 py-2 text-[9px] font-semibold text-[var(--ct-muted-strong)] transition-colors hover:border-[var(--ct-line-strong)] hover:text-[var(--ct-ink)]"
          >
            {copiedClaim ? <Check className="h-3.5 w-3.5 text-[var(--ct-accent)]" /> : <Copy className="h-3.5 w-3.5" />}
            {copiedClaim ? 'Copied' : 'Copy claim'}
          </button>
        </div>

        <p className="mt-4 max-w-4xl text-[11px] leading-[1.8] text-[var(--ct-muted-strong)]">{claim.explanation}</p>

        <div className="mt-5 flex flex-col gap-3 border-t border-[var(--ct-line)] pt-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="text-[9px] font-semibold uppercase tracking-[0.13em] text-[var(--ct-muted)]">Recommended next step</div>
            <div className={`mt-1 text-[11px] font-semibold ${recommended.tone}`}>{recommended.label}</div>
            <p className="mt-1 text-[9px] leading-relaxed text-[var(--ct-muted)]">{recommended.description}</p>
          </div>
          <div className="grid grid-cols-2 gap-4 sm:min-w-[280px]">
            <div>
              <div className="text-[9px] text-[var(--ct-muted)]">Citation match score</div>
              <div className="mt-1 font-mono text-[15px] font-semibold tabular text-[var(--ct-ink)]">{Math.round(claim.citation_confidence * 100)}%</div>
              <div className="mt-1 h-1 overflow-hidden rounded-full bg-[var(--ct-soft)]">
                <div className="h-full rounded-full bg-[var(--ct-accent)]" style={{ width: `${Math.min(100, Math.max(0, claim.citation_confidence * 100))}%` }} />
              </div>
            </div>
            <div>
              <div className="text-[9px] text-[var(--ct-muted)]">Reported verdict score</div>
              <div className="mt-1 font-mono text-[15px] font-semibold tabular text-[var(--ct-ink)]">{Math.round(claim.verdict_confidence * 100)}%</div>
              <div className="mt-1 h-1 overflow-hidden rounded-full bg-[var(--ct-soft)]">
                <div className="h-full rounded-full bg-[var(--ct-accent)]" style={{ width: `${Math.min(100, Math.max(0, claim.verdict_confidence * 100))}%` }} />
              </div>
            </div>
          </div>
        </div>
      </section>

      <div className="grid gap-8 xl:grid-cols-[minmax(0,1.55fr)_minmax(280px,0.75fr)]">
        <main className="min-w-0 space-y-8">
          <section>
            <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
              <div>
                <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">Source material</div>
                <h3 className="mt-1 text-[15px] font-semibold tracking-[-0.025em] text-[var(--ct-ink)]">Retrieved evidence</h3>
              </div>
              <span className="font-mono text-[9px] text-[var(--ct-muted)]">{claim.evidence_passages.length} passage{claim.evidence_passages.length === 1 ? '' : 's'}</span>
            </div>

            {claim.evidence_passages.length === 0 ? (
              <div className="border-y border-[var(--ct-line)] py-8">
                <div className="flex items-center gap-2 text-[11px] font-semibold text-[var(--ct-muted-strong)]">
                  <Info className="h-4 w-4" /> No accessible evidence passages were retrieved.
                </div>
                <p className="mt-2 max-w-xl text-[10px] leading-relaxed text-[var(--ct-muted)]">
                  This is an evidence-availability limitation. It does not, by itself, show that the claim is false.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-[var(--ct-line)] border-y border-[var(--ct-line)]">
                {claim.evidence_passages.map((passage, index) => (
                  <article key={passage.id} className="py-5 first:pt-4 last:pb-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[9px]">
                        <span className="font-mono text-[var(--ct-muted)]">E{String(index + 1).padStart(2, '0')}</span>
                        <span className="font-semibold text-[var(--ct-ink)]">{passage.section || 'Section unavailable'}</span>
                        {passage.page !== null && <span className="text-[var(--ct-muted)]">Page {passage.page}</span>}
                        {passage.paragraph !== null && <span className="text-[var(--ct-muted)]">Paragraph {passage.paragraph}</span>}
                        <CoverageLabel coverage={passage.source_type} />
                      </div>
                      <span className="font-mono text-[9px] text-[var(--ct-muted)]">Retrieval score {passage.retrieval_score.toFixed(2)}</span>
                    </div>
                    <blockquote className="mt-3 border-l-2 border-[var(--ct-accent)] bg-[var(--ct-editor)] px-4 py-3 text-[11px] leading-[1.9] text-[var(--ct-ink)] sm:px-5">
                      {passage.text}
                    </blockquote>
                    {passage.source_url && (
                      <a
                        href={passage.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-3 inline-flex items-center gap-1.5 text-[9px] font-semibold text-[var(--ct-accent)] hover:underline"
                      >
                        Open source passage <ExternalLink className="h-3 w-3" />
                      </a>
                    )}
                  </article>
                ))}
              </div>
            )}
          </section>

          {claim.attribute_comparison.length > 0 && (
            <section>
              <div className="mb-3">
                <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">Structured checks</div>
                <h3 className="mt-1 text-[15px] font-semibold text-[var(--ct-ink)]">Claim attributes compared with evidence</h3>
              </div>
              <div className="overflow-x-auto border-y border-[var(--ct-line)]">
                <table className="w-full min-w-[520px] text-left">
                  <thead>
                    <tr className="border-b border-[var(--ct-line)] text-[8px] font-semibold uppercase tracking-[0.13em] text-[var(--ct-muted)]">
                      <th className="py-3 pr-4">Attribute</th>
                      <th className="py-3 pr-4">Claim</th>
                      <th className="py-3 pr-4">Evidence</th>
                      <th className="py-3">Assessment</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--ct-line)]">
                    {claim.attribute_comparison.map((row) => (
                      <tr key={row.attribute} className="text-[9px] leading-relaxed">
                        <td className="py-3 pr-4 font-semibold text-[var(--ct-ink)]">{row.attribute}</td>
                        <td className="py-3 pr-4 text-[var(--ct-muted-strong)]">{row.claim_value}</td>
                        <td className="py-3 pr-4 text-[var(--ct-muted-strong)]">{row.evidence_value}</td>
                        <td className="py-3 font-semibold">
                          <span className={
                            row.match === 'yes'
                              ? 'text-[var(--ct-success)]'
                              : row.match === 'no'
                                ? 'text-[var(--ct-danger)]'
                                : row.match === 'partial'
                                  ? 'text-[var(--ct-warning)]'
                                  : 'text-[var(--ct-muted)]'
                          }>
                            {row.match === 'yes' ? 'Match' : row.match === 'no' ? 'Conflict' : row.match === 'partial' ? 'Partial' : 'Not found'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </main>

        <aside className="min-w-0 space-y-7 xl:border-l xl:border-[var(--ct-line)] xl:pl-6">
          <section>
            <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">Cited publications</div>
            <h3 className="mt-1 text-[15px] font-semibold text-[var(--ct-ink)]">Reference details</h3>
            {linkedRefs.length === 0 ? (
              <p className="mt-3 text-[10px] leading-relaxed text-[var(--ct-muted)]">No resolved reference is linked to this claim.</p>
            ) : (
              <div className="mt-3 divide-y divide-[var(--ct-line)] border-y border-[var(--ct-line)]">
                {linkedRefs.map((reference) => {
                  const sourceUrl = reference.open_access_url || reference.matched_url
                  return (
                    <div key={reference.id} className="py-4 first:pt-3 last:pb-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-mono text-[9px] text-[var(--ct-muted)]">{reference.key}</span>
                        <ExistenceBadge status={reference.existence_status} />
                      </div>
                      <h4 className="mt-2 text-[11px] font-semibold leading-relaxed text-[var(--ct-ink)]">
                        {reference.matched_title || reference.supplied_title || reference.raw_reference}
                      </h4>
                      <p className="mt-1 text-[9px] leading-relaxed text-[var(--ct-muted-strong)]">
                        {reference.matched_authors.length > 0 ? reference.matched_authors.join(', ') : reference.supplied_authors.join(', ')}
                        {reference.matched_year ? ` · ${reference.matched_year}` : reference.supplied_year ? ` · ${reference.supplied_year}` : ''}
                        {reference.matched_venue ? ` · ${reference.matched_venue}` : ''}
                      </p>
                      {reference.matched_doi && (
                        <p className="mt-2 break-all font-mono text-[8px] text-[var(--ct-muted)]">DOI: {reference.matched_doi}</p>
                      )}
                      <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1">
                        {sourceUrl && (
                          <a href={sourceUrl} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[9px] font-semibold text-[var(--ct-accent)] hover:underline">
                            Publication <ArrowUpRight className="h-3 w-3" />
                          </a>
                        )}
                        {reference.matched_url && reference.open_access_url && reference.matched_url !== reference.open_access_url && (
                          <a href={reference.matched_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[9px] font-semibold text-[var(--ct-muted-strong)] hover:underline">
                            Metadata record <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                      {reference.comparison.discrepancies.length > 0 && (
                        <p className="mt-2 text-[9px] leading-relaxed text-[var(--ct-warning)]">{reference.comparison.discrepancies.join(' ')}</p>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </section>

          <section className="border-t border-[var(--ct-line)] pt-5">
            <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">Model signals</div>
            <h3 className="mt-1 text-[13px] font-semibold text-[var(--ct-ink)]">NLI score breakdown</h3>
            <div className="mt-4 space-y-3">
              <ScoreLine label="Entailment" value={claim.nli_scores.entailment} tone="success" />
              <ScoreLine label="Contradiction" value={claim.nli_scores.contradiction} tone="danger" />
              <ScoreLine label="Neutral" value={claim.nli_scores.neutral} tone="neutral" />
            </div>
            <p className="mt-3 flex items-start gap-1.5 text-[8px] leading-relaxed text-[var(--ct-muted)]">
              <Info className="mt-0.5 h-3 w-3 shrink-0" />
              These are model softmax scores, not calibrated probabilities. They should not be interpreted as certainty.
            </p>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <div>
                <div className="text-[8px] text-[var(--ct-muted)]">Verifier method</div>
                <div className="mt-1 text-[9px] font-semibold text-[var(--ct-ink)]">{verifierMethodLabel}</div>
              </div>
              <div>
                <div className="text-[8px] text-[var(--ct-muted)]">Evidence coverage</div>
                <div className="mt-1 text-[9px] font-semibold text-[var(--ct-ink)]"><CoverageLabel coverage={claim.evidence_coverage} /></div>
              </div>
            </div>
          </section>

          <section className="border-t border-[var(--ct-line)] pt-5">
            <div className="flex items-center gap-2 text-[9px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">
              <ShieldCheck className="h-3.5 w-3.5 text-[var(--ct-accent)]" />
              Human review
            </div>
            <h3 className="mt-1 text-[13px] font-semibold text-[var(--ct-ink)]">Reviewer decision</h3>
            <p className="mt-1 text-[9px] leading-relaxed text-[var(--ct-muted)]">Record a human-reviewed verdict and an optional note for this claim.</p>

            <label htmlFor="review-verdict" className="mt-4 block text-[9px] font-semibold text-[var(--ct-muted-strong)]">Reviewer verdict</label>
            <select
              id="review-verdict"
              value={overrideVerdict}
              onChange={(event) => setOverrideVerdict(event.target.value as SupportVerdict)}
              className="mt-1.5 w-full rounded-lg border border-[var(--ct-line)] bg-[var(--ct-panel)] px-3 py-2.5 text-[10px] font-medium text-[var(--ct-ink)] outline-none transition-colors focus:border-[var(--ct-accent)]"
            >
              {VERDICTS.map((verdict) => <option key={verdict.value} value={verdict.value}>{verdict.label}</option>)}
            </select>

            <label htmlFor="review-comment" className="mt-3 block text-[9px] font-semibold text-[var(--ct-muted-strong)]">Reviewer note <span className="font-normal text-[var(--ct-muted)]">(optional)</span></label>
            <textarea
              id="review-comment"
              value={overrideComment}
              onChange={(event) => setOverrideComment(event.target.value)}
              rows={3}
              maxLength={2000}
              placeholder="Explain why you agree or disagree with the automated assessment..."
              className="mt-1.5 w-full resize-y rounded-lg border border-[var(--ct-line)] bg-[var(--ct-panel)] px-3 py-2.5 text-[10px] leading-relaxed text-[var(--ct-ink)] outline-none transition-colors placeholder:text-[var(--ct-placeholder)] focus:border-[var(--ct-accent)]"
            />
            <div className="mt-1 text-right font-mono text-[8px] text-[var(--ct-muted)]">{overrideComment.length}/2000</div>

            <button
              type="button"
              onClick={handleSaveOverride}
              disabled={saving}
              className="mt-3 inline-flex min-h-9 w-full items-center justify-center gap-2 rounded-lg bg-[var(--ct-accent)] px-3 py-2 text-[10px] font-semibold text-white transition-colors hover:bg-[var(--ct-accent-hover)] disabled:cursor-wait disabled:opacity-50"
            >
              {saving ? <span className="h-3 w-3 animate-spin rounded-full border-2 border-white/40 border-t-white" /> : <Save className="h-3.5 w-3.5" />}
              {saving ? 'Saving decision…' : 'Save reviewer decision'}
            </button>
            {savedMsg && <p role="status" className="mt-2 text-[9px] font-semibold text-[var(--ct-success)]">{savedMsg}</p>}
            {saveError && <p role="alert" className="mt-2 text-[9px] font-medium leading-relaxed text-[var(--ct-danger)]">{saveError}</p>}
          </section>
        </aside>
      </div>
    </div>
  )
}
