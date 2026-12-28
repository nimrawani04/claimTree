import { useMemo, useState } from 'react'
import { ArrowRight, Check, Copy, Download } from 'lucide-react'
import type { SupportVerdict, VerificationReport, VerifiedClaim } from '../types'
import { getExportUrl } from '../api'
import { CoverageLabel, ExistenceBadge, VerdictBadge } from './badges'

interface ResultsDashboardProps {
  report: VerificationReport
  threshold: number
  searchQuery: string
  onClearSearch: () => void
  onThresholdChange: (v: number) => void
  onSelectClaim: (claim: VerifiedClaim) => void
}

function effectiveVerdict(claim: VerifiedClaim, threshold: number): SupportVerdict {
  if (claim.raw_verdict === 'unverifiable') return 'unverifiable'
  if (claim.verdict_confidence < threshold) return 'unverifiable'
  return claim.raw_verdict
}

export function ResultsDashboard({
  report,
  threshold,
  searchQuery,
  onClearSearch,
  onThresholdChange,
  onSelectClaim,
}: ResultsDashboardProps) {
  const [filter, setFilter] = useState<'all' | SupportVerdict>('all')
  const [view, setView] = useState<'claims' | 'references'>('claims')
  const [copiedId, setCopiedId] = useState(false)

  const handleCopyReportId = () => {
    navigator.clipboard?.writeText(report.document_id).catch(() => {})
    setCopiedId(true)
    setTimeout(() => setCopiedId(false), 1500)
  }

  const computedCounts = useMemo(() => {
    const counts = { supported: 0, partially_supported: 0, unsupported: 0, unverifiable: 0, abstained: 0 }
    for (const c of report.claims) {
      const v = effectiveVerdict(c, threshold)
      counts[v] += 1
      if (v === 'unverifiable') counts.abstained += 1
    }
    return counts
  }, [report.claims, threshold])

  const filteredClaims = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    return report.claims.filter((c) => {
      if (filter !== 'all' && effectiveVerdict(c, threshold) !== filter) return false
      if (!q) return true
      return (
        c.claim_text.toLowerCase().includes(q) ||
        c.explanation.toLowerCase().includes(q) ||
        c.citation_keys.some((k) => k.toLowerCase().includes(q))
      )
    })
  }, [report.claims, filter, threshold, searchQuery])

  const total = Math.max(report.claims.length, 1)
  const answeredCount = report.claims.length - computedCounts.abstained
  const coveragePct = Math.round((answeredCount / total) * 100)

  return (
    <div className="space-y-8">
      {/* Flat metric strip */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-y-5 hairline-b pb-7">
        <div className="pr-4 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Supported</div>
          <div className="text-3xl font-bold text-[#2F463B] tabular mt-1">{computedCounts.supported}</div>
        </div>
        <div className="lg:px-5 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Partial</div>
          <div className="text-3xl font-bold text-[#876216] tabular mt-1">{computedCounts.partially_supported}</div>
        </div>
        <div className="pr-4 lg:px-5 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Unsupported</div>
          <div className="text-3xl font-bold text-[#8E3227] tabular mt-1">{computedCounts.unsupported}</div>
        </div>
        <div className="lg:px-5 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Unverifiable</div>
          <div className="text-3xl font-bold text-[#555A56] tabular mt-1">{computedCounts.unverifiable}</div>
        </div>
        <div className="col-span-2 lg:col-span-1 lg:pl-5">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Verified refs</div>
          <div className="text-3xl font-bold text-[#141514] tabular mt-1">
            {report.summary.verified_references}
            <span className="text-sm font-mono font-normal text-[#6F7470]"> / {report.summary.total_references}</span>
          </div>
        </div>
      </div>

      {/* Distribution bar + live threshold control + exports on open canvas */}
      <div className="grid lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-7 space-y-2.5">
          <div className="flex items-center justify-between text-xs text-[#5F6460]">
            <span>
              Coverage: <strong className="text-[#141514] tabular">{coveragePct}%</strong> ({answeredCount}/{report.claims.length} judged)
            </span>
            <button
              type="button"
              onClick={handleCopyReportId}
              title="Copy report ID"
              className="inline-flex items-center gap-1.5 font-mono text-[11px] text-[#7A7E7B] hover:text-[#141514] transition-colors"
            >
              {copiedId ? <Check className="w-3 h-3 text-[#3F584C]" /> : <Copy className="w-3 h-3" />}
              {report.document_id} · {report.processing_time_ms} ms
              {report.offline_mode ? ' · curated corpus' : ''}
            </button>
          </div>
          <div className="h-2 w-full bg-[#E1E2DC] flex">
            {computedCounts.supported > 0 && (
              <div className="h-full bg-[#3F584C] transition-all" style={{ width: `${(computedCounts.supported / total) * 100}%` }} />
            )}
            {computedCounts.partially_supported > 0 && (
              <div className="h-full bg-[#B98B2B] transition-all" style={{ width: `${(computedCounts.partially_supported / total) * 100}%` }} />
            )}
            {computedCounts.unsupported > 0 && (
              <div className="h-full bg-[#B54B3E] transition-all" style={{ width: `${(computedCounts.unsupported / total) * 100}%` }} />
            )}
            {computedCounts.unverifiable > 0 && (
              <div className="h-full bg-[#A8ACA7] transition-all" style={{ width: `${(computedCounts.unverifiable / total) * 100}%` }} />
            )}
          </div>
        </div>

        <div className="lg:col-span-3 space-y-1.5">
          <div className="flex justify-between text-xs">
            <span className="text-[#6F7470] font-medium">Threshold</span>
            <span className="font-mono font-semibold text-[#141514] tabular">{Math.round(threshold * 100)}%</span>
          </div>
          <input
            type="range"
            min={0.3}
            max={0.95}
            step={0.05}
            value={threshold}
            onChange={(e) => onThresholdChange(parseFloat(e.target.value))}
            className="ct-slider w-full"
          />
        </div>

        <div className="lg:col-span-2 flex flex-wrap lg:justify-end gap-3 text-xs font-semibold">
          {(['pdf', 'json', 'csv', 'html'] as const).map((fmt) => (
            <a
              key={fmt}
              href={getExportUrl(report.document_id, fmt)}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-[#5F6460] hover:text-[#141514] transition-colors uppercase"
            >
              <Download className="w-3 h-3" />
              {fmt}
            </a>
          ))}
        </div>
      </div>

      {/* Underline tabs & filter row */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 hairline-b">
        <div className="flex items-center gap-6">
          <button
            type="button"
            onClick={() => setView('claims')}
            className={`pb-3 text-sm font-semibold border-b-2 -mb-px transition-colors ${
              view === 'claims' ? 'border-[#141514] text-[#141514]' : 'border-transparent text-[#7A7E7B] hover:text-[#141514]'
            }`}
          >
            Claims ({report.claims.length})
          </button>
          <button
            type="button"
            onClick={() => setView('references')}
            className={`pb-3 text-sm font-semibold border-b-2 -mb-px transition-colors ${
              view === 'references' ? 'border-[#141514] text-[#141514]' : 'border-transparent text-[#7A7E7B] hover:text-[#141514]'
            }`}
          >
            References ({report.references.length})
          </button>
        </div>

        {view === 'claims' && (
          <div className="flex flex-wrap gap-4 pb-3 text-xs">
            {(['all', 'supported', 'partially_supported', 'unsupported', 'unverifiable'] as const).map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setFilter(f)}
                className={`transition-colors ${
                  filter === f ? 'text-[#141514] font-bold underline underline-offset-4' : 'text-[#7A7E7B] hover:text-[#141514]'
                }`}
              >
                {f === 'all' ? 'All' : f.replace('_', ' ').replace(/\b\w/g, (l) => l.toUpperCase())}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Active search indicator */}
      {searchQuery.trim() && (
        <div className="flex items-center justify-between text-xs text-[#5F6460]">
          <span>
            Showing <strong className="text-[#141514]">{filteredClaims.length}</strong> claim(s) matching “{searchQuery.trim()}”
          </span>
          <button
            type="button"
            onClick={onClearSearch}
            className="font-semibold text-[#3F584C] hover:text-[#141514]"
          >
            Clear filter
          </button>
        </div>
      )}

      {/* Clean hairline list */}
      {view === 'claims' ? (
        <div className="divide-y divide-[#DEDED8] border-b border-[#DEDED8]">
          {filteredClaims.length === 0 ? (
            <div className="py-12 text-center text-sm text-[#6F7470]">No claims match the current filter.</div>
          ) : (
            filteredClaims.map((claim) => {
              const eff = effectiveVerdict(claim, threshold)
              const confPct = Math.round(claim.verdict_confidence * 100)
              const abstainedBySlider = claim.raw_verdict !== 'unverifiable' && claim.verdict_confidence < threshold
              return (
                <button
                  key={claim.claim_id}
                  type="button"
                  onClick={() => onSelectClaim(claim)}
                  className="w-full text-left py-5 hover:bg-[#ECECE7] transition-colors flex flex-col lg:flex-row lg:items-center justify-between gap-4 px-2 -mx-2 group"
                >
                  <div className="space-y-1.5 flex-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                      <span className="font-mono text-[11px] text-[#7A7E7B]">{claim.claim_id}</span>
                      <VerdictBadge verdict={eff} />
                      <CoverageLabel coverage={claim.evidence_coverage} />
                      {abstainedBySlider && (
                        <span className="text-[11px] font-mono text-[#3F584C]">
                          abstained &lt; {Math.round(threshold * 100)}%
                        </span>
                      )}
                      <span className="text-[11px] text-[#7A7E7B]">
                        p.{claim.location.page} · {claim.citation_keys.join(', ')}
                      </span>
                    </div>
                    <p className="text-[15px] font-semibold text-[#141514] leading-snug">{claim.claim_text}</p>
                    <p className="text-xs text-[#5F6460] line-clamp-1">{claim.explanation}</p>
                  </div>

                  <div className="flex items-center gap-5 shrink-0">
                    <span className="font-mono text-sm font-semibold text-[#141514] tabular">{confPct}%</span>
                    <ArrowRight className="w-4 h-4 text-[#8E928E] group-hover:text-[#141514] group-hover:translate-x-0.5 transition-all" />
                  </div>
                </button>
              )
            })
          )}
        </div>
      ) : (
        <div className="divide-y divide-[#DEDED8] border-b border-[#DEDED8]">
          {report.references.map((ref) => (
            <div key={ref.id} className="py-5 space-y-1.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-4">
                  <span className="font-mono text-xs text-[#6F7470]">{ref.key}</span>
                  <ExistenceBadge status={ref.existence_status} />
                </div>
                <span className="text-xs font-mono text-[#5F6460] tabular">
                  {Math.round(ref.citation_confidence * 100)}% match
                </span>
              </div>
              <div className="text-[15px] font-semibold text-[#141514]">
                {ref.matched_title || ref.supplied_title || ref.raw_reference}
              </div>
              <div className="text-xs text-[#5F6460]">{ref.notes}</div>
              {ref.comparison.discrepancies.length > 0 && (
                <div className="text-xs text-[#876216] pt-0.5">
                  {ref.comparison.discrepancies.join(' ')}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
