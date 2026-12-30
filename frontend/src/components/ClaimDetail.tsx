import { useState } from 'react'
import { ArrowLeft, Check, Copy, ExternalLink } from 'lucide-react'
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
  const [copiedClaim, setCopiedClaim] = useState(false)

  const actionLabels: Record<VerifiedClaim['recommended_action'], { label: string; cls: string }> = {
    keep: { label: 'Keep claim', cls: 'text-[#2F463B]' },
    revise: { label: 'Revise claim', cls: 'text-[#876216]' },
    remove: { label: 'Remove or replace citation', cls: 'text-[#8E3227]' },
    disclose_uncertainty: { label: 'Disclose uncertainty', cls: 'text-[#555A56]' },
  }
  const recAction = actionLabels[claim.recommended_action] || actionLabels.disclose_uncertainty

  const handleCopyClaim = () => {
    navigator.clipboard?.writeText(claim.claim_text).catch(() => {})
    setCopiedClaim(true)
    setTimeout(() => setCopiedClaim(false), 1500)
  }

  const linkedRefs = references.filter((r) => claim.reference_ids.includes(r.id))
  const usesNliModel = claim.verifier_method.startsWith('deberta_v3_small_nli')
  const verifierMethodLabel = usesNliModel
    ? 'DeBERTa NLI model + structured checks'
    : 'Structured heuristic fallback'
  const thresholdAbstained = claim.raw_verdict !== 'unverifiable' && claim.verdict_confidence < threshold

  const handleSaveOverride = async () => {
    setSaving(true)
    setSavedMsg(null)
    try {
      await onOverride(claim.claim_id, overrideVerdict, overrideComment)
      setSavedMsg('Saved.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-10">
      <button
        type="button"
        onClick={onBack}
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#5F6460] hover:text-[#141514] transition-colors"
      >
        <ArrowLeft className="w-3.5 h-3.5" />
        Back to results
      </button>

      {/* Claim heading block */}
      <div className="space-y-4 hairline-b pb-8">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <span className="font-mono text-xs text-[#6F7470]">{claim.claim_id}</span>
          <VerdictBadge verdict={effectiveVerdict} />
          <CoverageLabel coverage={claim.evidence_coverage} />
          <span className="text-xs text-[#7A7E7B]">
            Page {claim.location.page}, paragraph {claim.location.paragraph}, {claim.location.section}
          </span>
        </div>

        <div className="flex items-start justify-between gap-4 max-w-4xl">
          <h2 className="text-2xl sm:text-[26px] font-bold text-[#141514] leading-snug">
            {claim.claim_text}
          </h2>
          <button
            type="button"
            onClick={handleCopyClaim}
            title="Copy claim text"
            className="inline-flex items-center gap-1 text-xs font-medium text-[#6F7470] hover:text-[#141514] shrink-0 mt-1.5"
          >
            {copiedClaim ? <Check className="w-3.5 h-3.5 text-[#3F584C]" /> : <Copy className="w-3.5 h-3.5" />}
            {copiedClaim ? 'Copied' : 'Copy'}
          </button>
        </div>

        <p className="text-sm text-[#3F4340] leading-relaxed max-w-3xl">{claim.explanation}</p>

        <div className="text-xs">
          <span className="text-[#6F7470]">Recommended action: </span>
          <span className={`font-semibold ${recAction.cls}`}>{recAction.label}</span>
        </div>

        <div className="text-xs">
          <span className="text-[#6F7470]">Verification method: </span>
          <span className="font-semibold text-[#3F4340]">{verifierMethodLabel}</span>
          <span className="block text-[#7A7E7B] mt-1">
            {usesNliModel
              ? 'A language-inference model compared the retrieved passage with this claim. Its scores are not calibrated probabilities.'
              : 'The optional NLI model was not used; this result relies on structured checks and heuristic fallback.'}
          </span>
        </div>

        {/* Flat dual confidence strip */}
        <div className="grid sm:grid-cols-2 gap-8 pt-4 max-w-2xl">
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs">
              <span className="text-[#6F7470]">Citation resolution confidence</span>
              <span className="font-mono font-semibold text-[#141514] tabular">{Math.round(claim.citation_confidence * 100)}%</span>
            </div>
            <div className="h-1.5 bg-[#DEDED8]">
              <div className="h-full bg-[#3F584C]" style={{ width: `${Math.round(claim.citation_confidence * 100)}%` }} />
            </div>
          </div>
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs">
              <span className="text-[#6F7470]">Verdict confidence (τ {Math.round(threshold * 100)}%)</span>
              <span className="font-mono font-semibold text-[#141514] tabular">{Math.round(claim.verdict_confidence * 100)}%</span>
            </div>
            <div className="h-1.5 bg-[#DEDED8] relative">
              <div
                className={`h-full ${thresholdAbstained ? 'bg-[#8F9590]' : 'bg-[#141514]'}`}
                style={{ width: `${Math.round(claim.verdict_confidence * 100)}%` }}
              />
              <div
                className="absolute -top-1 -bottom-1 w-0.5 bg-[#B54B3E]"
                style={{ left: `${Math.round(threshold * 100)}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Main two-column open layout */}
      <div className="grid lg:grid-cols-12 gap-10">
        <div className="lg:col-span-8 space-y-10">
          {/* Evidence passages */}
          <div className="space-y-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">
              Retrieved evidence ({claim.evidence_passages.length})
            </div>
            {claim.evidence_passages.length === 0 ? (
              <p className="text-sm text-[#6F7470] py-4 hairline-t">No accessible evidence passages retrieved.</p>
            ) : (
              <div className="divide-y divide-[#DEDED8] border-y border-[#DEDED8]">
                {claim.evidence_passages.map((ev) => (
                  <div key={ev.id} className="py-5 space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div className="flex items-center gap-3 text-[#5F6460]">
                        <span className="font-semibold text-[#141514]">{ev.section}</span>
                        {ev.page && <span>p.{ev.page}</span>}
                        <CoverageLabel coverage={ev.source_type} />
                      </div>
                      <span className="font-mono text-[11px] text-[#7A7E7B] tabular">
                        score {ev.retrieval_score.toFixed(2)}
                      </span>
                    </div>
                    <blockquote className="text-sm text-[#141514] leading-relaxed border-l-2 border-[#3F584C] pl-4">
                      “{ev.text}”
                    </blockquote>
                    {ev.source_url && (
                      <a
                        href={ev.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-xs font-semibold text-[#3F584C] hover:underline"
                      >
                        Source
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Structured attribute comparison */}
          {claim.attribute_comparison.length > 0 && (
            <div className="space-y-3">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">
                Structured attribute comparison
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-[11px] font-semibold uppercase tracking-wider text-[#7A7E7B] hairline-b">
                      <th className="py-2 pr-4">Attribute</th>
                      <th className="py-2 pr-4">Claim</th>
                      <th className="py-2 pr-4">Evidence</th>
                      <th className="py-2">Match</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DEDED8] text-xs">
                    {claim.attribute_comparison.map((row) => (
                      <tr key={row.attribute}>
                        <td className="py-3 pr-4 font-semibold text-[#141514]">{row.attribute}</td>
                        <td className="py-3 pr-4 text-[#3F4340]">{row.claim_value}</td>
                        <td className="py-3 pr-4 text-[#5F6460]">{row.evidence_value}</td>
                        <td className="py-3 font-semibold">
                          <span
                            className={
                              row.match === 'yes'
                                ? 'text-[#2F463B]'
                                : row.match === 'no'
                                  ? 'text-[#8E3227]'
                                  : row.match === 'partial'
                                    ? 'text-[#876216]'
                                    : 'text-[#6F7470]'
                            }
                          >
                            {row.match === 'yes' ? 'Match' : row.match === 'no' ? 'Conflict' : row.match === 'partial' ? 'Partial' : 'Missing'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        {/* Right open column */}
        <div className="lg:col-span-4 lg:border-l lg:border-[#DEDED8] lg:pl-8 space-y-8">
          <div className="space-y-4">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Cited publication</div>
            {linkedRefs.map((ref) => (
              <div key={ref.id} className="space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[#6F7470]">{ref.key}</span>
                  <ExistenceBadge status={ref.existence_status} />
                </div>
                <div className="text-sm font-bold text-[#141514] leading-snug">
                  {ref.matched_title || ref.supplied_title || ref.raw_reference}
                </div>
                {ref.matched_year && <div className="text-[#5F6460]">{ref.matched_year} {ref.matched_venue ? `· ${ref.matched_venue}` : ''}</div>}
                {ref.comparison.discrepancies.length > 0 && (
                  <div className="text-[#876216] pt-1">{ref.comparison.discrepancies.join(' ')}</div>
                )}
              </div>
            ))}
          </div>

          <div className="hairline-t pt-6 space-y-2.5 text-xs">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Signals</div>
            <div className="flex justify-between"><span className="text-[#5F6460]">Entailment</span><span className="font-mono tabular">{Math.round(claim.nli_scores.entailment * 100)}%</span></div>
            <div className="flex justify-between"><span className="text-[#5F6460]">Contradiction</span><span className="font-mono tabular">{Math.round(claim.nli_scores.contradiction * 100)}%</span></div>
            <div className="flex justify-between"><span className="text-[#5F6460]">Neutral</span><span className="font-mono tabular">{Math.round(claim.nli_scores.neutral * 100)}%</span></div>
          </div>

          <div className="hairline-t pt-6 space-y-3">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Reviewer override</div>
            <select
              value={overrideVerdict}
              onChange={(e) => setOverrideVerdict(e.target.value as SupportVerdict)}
              className="w-full bg-transparent border-b border-[#C8CBC4] py-2 text-xs font-medium text-[#141514] outline-none focus:border-[#141514]"
            >
              <option value="supported">Supported</option>
              <option value="partially_supported">Partially supported</option>
              <option value="unsupported">Unsupported</option>
              <option value="unverifiable">Unverifiable</option>
            </select>
            <textarea
              value={overrideComment}
              onChange={(e) => setOverrideComment(e.target.value)}
              rows={2}
              placeholder="Optional reviewer note"
              className="w-full bg-transparent border-b border-[#C8CBC4] py-1.5 text-xs text-[#141514] placeholder:text-[#8E928E] outline-none focus:border-[#141514] resize-none"
            />
            <button
              type="button"
              onClick={handleSaveOverride}
              disabled={saving}
              className="px-4 py-2 bg-[#141514] text-[#F4F4F0] text-xs font-semibold hover:bg-[#3F584C] disabled:opacity-50 transition-colors"
            >
              {saving ? 'Saving...' : 'Save decision'}
            </button>
            {savedMsg && <span className="text-xs text-[#2F463B] font-semibold ml-3">{savedMsg}</span>}
          </div>
        </div>
      </div>
    </div>
  )
}
