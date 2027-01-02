import { useMemo, useState } from 'react'
import {
  ArrowRight,
  Check,
  Copy,
  Download,
  ExternalLink,
  FileText,
  Filter,
  Info,
  Search,
} from 'lucide-react'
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

type ClaimFilter = 'all' | SupportVerdict
type ResultsView = 'claims' | 'references'

const FILTERS: { id: ClaimFilter; label: string }[] = [
  { id: 'all', label: 'All claims' },
  { id: 'supported', label: 'Supported' },
  { id: 'partially_supported', label: 'Partial' },
  { id: 'unsupported', label: 'Unsupported' },
  { id: 'unverifiable', label: 'Unverifiable' },
]

function effectiveVerdict(claim: VerifiedClaim, threshold: number): SupportVerdict {
  if (claim.raw_verdict === 'unverifiable') return 'unverifiable'
  if (claim.verdict_confidence < threshold) return 'unverifiable'
  return claim.raw_verdict
}

function verdictLabel(verdict: SupportVerdict): string {
  return verdict === 'partially_supported'
    ? 'Partially supported'
    : verdict.charAt(0).toUpperCase() + verdict.slice(1)
}

function formatDate(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

export function ResultsDashboard({
  report,
  threshold,
  searchQuery,
  onClearSearch,
  onThresholdChange,
  onSelectClaim,
}: ResultsDashboardProps) {
  const [filter, setFilter] = useState<ClaimFilter>('all')
  const [view, setView] = useState<ResultsView>('claims')
  const [copiedId, setCopiedId] = useState(false)

  const computedCounts = useMemo(() => {
    const counts: Record<SupportVerdict, number> = {
      supported: 0,
      partially_supported: 0,
      unsupported: 0,
      unverifiable: 0,
    }
    for (const claim of report.claims) {
      counts[effectiveVerdict(claim, threshold)] += 1
    }
    return counts
  }, [report.claims, threshold])

  const filteredClaims = useMemo(() => {
    const query = searchQuery.trim().toLowerCase()
    return report.claims.filter((claim) => {
      if (filter !== 'all' && effectiveVerdict(claim, threshold) !== filter) return false
      if (!query) return true
      return (
        claim.claim_text.toLowerCase().includes(query) ||
        claim.explanation.toLowerCase().includes(query) ||
        claim.citation_keys.some((key) => key.toLowerCase().includes(query)) ||
        claim.claim_id.toLowerCase().includes(query)
      )
    })
  }, [report.claims, filter, threshold, searchQuery])

  const filteredReferences = useMemo(() => {
    const query = searchQuery.trim().toLowerCase()
    if (!query) return report.references
    return report.references.filter((reference) =>
      [
        reference.key,
        reference.raw_reference,
        reference.matched_title || '',
        reference.supplied_title || '',
        reference.matched_doi || '',
        reference.notes,
      ].some((value) => value.toLowerCase().includes(query)),
    )
  }, [report.references, searchQuery])

  const totalClaims = report.claims.length
  const total = Math.max(totalClaims, 1)
  const judgedCount = totalClaims - computedCounts.unverifiable
  const coveragePct = Math.round((judgedCount / total) * 100)
  const exportFormats = ['pdf', 'json', 'csv', 'html'] as const

  const handleCopyReportId = async () => {
    try {
      if (!navigator.clipboard?.writeText) return
      await navigator.clipboard.writeText(report.document_id)
      setCopiedId(true)
      window.setTimeout(() => setCopiedId(false), 1600)
    } catch {
      setCopiedId(false)
    }
  }

  return (
    <div className="ct-enter space-y-7 sm:space-y-8">
      <section className="flex flex-col gap-4 border-b border-[var(--ct-line)] pb-6 lg:flex-row lg:items-end lg:justify-between">
        <div className="min-w-0">
          <div className="mb-2 flex flex-wrap items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">
            <span>Verification report</span>
            <span className="text-[var(--ct-line-strong)]">/</span>
            <span className="text-[var(--ct-accent)]">{report.input_type.toUpperCase()}</span>
            {report.offline_mode && (
              <span className="rounded-full border border-[var(--ct-line)] bg-[var(--ct-soft)] px-2 py-0.5 text-[9px] tracking-normal text-[var(--ct-muted-strong)]">
                Local corpus
              </span>
            )}
          </div>
          <h2 className="max-w-3xl truncate text-[23px] font-semibold tracking-[-0.045em] text-[var(--ct-ink)] sm:text-[28px]">
            {report.filename}
          </h2>
          <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] text-[var(--ct-muted)]">
            <span>{formatDate(report.created_at)}</span>
            <span className="hidden text-[var(--ct-line-strong)] sm:inline">·</span>
            <span>{report.processing_time_ms.toLocaleString()} ms processing</span>
            <button
              type="button"
              onClick={handleCopyReportId}
              className="inline-flex items-center gap-1.5 font-mono transition-colors hover:text-[var(--ct-ink)]"
              title="Copy report ID"
            >
              {copiedId ? <Check className="h-3 w-3 text-[var(--ct-accent)]" /> : <Copy className="h-3 w-3" />}
              {copiedId ? 'Copied report ID' : report.document_id}
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="mr-1 text-[10px] font-medium text-[var(--ct-muted)]">Export report</span>
          {exportFormats.map((format) => (
            <a
              key={format}
              href={getExportUrl(report.document_id, format)}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--ct-line)] bg-[var(--ct-panel)] px-2.5 py-2 text-[9px] font-semibold uppercase tracking-[0.08em] text-[var(--ct-muted-strong)] transition-colors hover:border-[var(--ct-line-strong)] hover:text-[var(--ct-ink)]"
            >
              <Download className="h-3 w-3" />
              {format}
            </a>
          ))}
        </div>
      </section>

      <section aria-label="Verification summary" className="space-y-4">
        <div className="grid grid-cols-2 gap-x-4 gap-y-5 sm:grid-cols-4 xl:grid-cols-5">
          {([
            ['supported', 'Supported', 'text-[var(--ct-success)]'],
            ['partially_supported', 'Partial', 'text-[var(--ct-warning)]'],
            ['unsupported', 'Unsupported', 'text-[var(--ct-danger)]'],
            ['unverifiable', 'Unverifiable', 'text-[var(--ct-muted-strong)]'],
          ] as const).map(([key, label, color]) => (
            <div key={key} className="border-l-2 border-[var(--ct-line-strong)] pl-3 first:border-[var(--ct-success)]">
              <div className="text-[9px] font-semibold uppercase tracking-[0.13em] text-[var(--ct-muted)]">{label}</div>
              <div className={`mt-1 text-[25px] font-semibold tracking-[-0.045em] tabular ${color}`}>
                {computedCounts[key]}
              </div>
            </div>
          ))}
          <div className="col-span-2 border-l-2 border-[var(--ct-line-strong)] pl-3 sm:col-span-4 xl:col-span-1">
            <div className="text-[9px] font-semibold uppercase tracking-[0.13em] text-[var(--ct-muted)]">References matched</div>
            <div className="mt-1 text-[25px] font-semibold tracking-[-0.045em] text-[var(--ct-ink)] tabular">
              {report.summary.verified_references}
              <span className="ml-1 text-[12px] font-medium text-[var(--ct-muted)]">/ {report.summary.total_references}</span>
            </div>
          </div>
        </div>

        <div className="grid gap-4 border-y border-[var(--ct-line)] py-4 lg:grid-cols-[minmax(0,1fr)_minmax(220px,300px)] lg:items-center">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 text-[10px]">
              <span className="font-semibold text-[var(--ct-ink)]">Judgement coverage</span>
              <span className="font-mono tabular text-[var(--ct-muted-strong)]">{coveragePct}% · {judgedCount} of {totalClaims} claims received a verdict</span>
            </div>
            <div
              className="flex h-2.5 w-full overflow-hidden rounded-full bg-[var(--ct-soft)]"
              role="img"
              aria-label={`Verdict distribution: ${computedCounts.supported} supported, ${computedCounts.partially_supported} partially supported, ${computedCounts.unsupported} unsupported, ${computedCounts.unverifiable} unverifiable`}
            >
              {(['supported', 'partially_supported', 'unsupported', 'unverifiable'] as const).map((key) => (
                computedCounts[key] > 0 ? (
                  <div
                    key={key}
                    className={
                      key === 'supported'
                        ? 'bg-[var(--ct-success)]'
                        : key === 'partially_supported'
                          ? 'bg-[var(--ct-warning)]'
                          : key === 'unsupported'
                            ? 'bg-[var(--ct-danger)]'
                            : 'bg-[var(--ct-neutral)]'
                    }
                    style={{ width: `${(computedCounts[key] / total) * 100}%` }}
                  />
                ) : null
              ))}
            </div>
            <div className="flex flex-wrap gap-x-4 gap-y-1 text-[9px] text-[var(--ct-muted)]">
              <span><i className="mr-1.5 inline-block h-1.5 w-1.5 rounded-full bg-[var(--ct-success)]" />Supported</span>
              <span><i className="mr-1.5 inline-block h-1.5 w-1.5 rounded-full bg-[var(--ct-warning)]" />Partial</span>
              <span><i className="mr-1.5 inline-block h-1.5 w-1.5 rounded-full bg-[var(--ct-danger)]" />Unsupported</span>
              <span><i className="mr-1.5 inline-block h-1.5 w-1.5 rounded-full bg-[var(--ct-neutral)]" />Unverifiable</span>
            </div>
          </div>

          <div className="border-t border-[var(--ct-line)] pt-4 lg:border-l lg:border-t-0 lg:pl-5 lg:pt-0">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor="results-threshold" className="text-[10px] font-semibold text-[var(--ct-ink)]">Abstention threshold</label>
              <span className="font-mono text-[11px] font-semibold text-[var(--ct-accent)] tabular">{Math.round(threshold * 100)}%</span>
            </div>
            <input
              id="results-threshold"
              type="range"
              min={0.3}
              max={0.95}
              step={0.05}
              value={threshold}
              onChange={(event) => onThresholdChange(parseFloat(event.target.value))}
              className="ct-range mt-3 w-full"
              style={{ '--range-progress': `${((threshold - 0.3) / 0.65) * 100}%` } as React.CSSProperties}
            />
            <p className="mt-1 text-[9px] leading-relaxed text-[var(--ct-muted)]">
              Lower-confidence claims are shown as unverifiable. This changes the displayed verdicts, not the underlying model output.
            </p>
          </div>
        </div>
      </section>

      <section className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-1 rounded-xl bg-[var(--ct-soft)] p-1" role="tablist" aria-label="Report content">
            <button
              type="button"
              role="tab"
              aria-selected={view === 'claims'}
              onClick={() => setView('claims')}
              className={`rounded-lg px-3.5 py-2 text-[10px] font-semibold transition-all ${view === 'claims' ? 'bg-white text-[var(--ct-ink)] shadow-sm' : 'text-[var(--ct-muted-strong)] hover:text-[var(--ct-ink)]'}`}
            >
              Claims <span className="ml-1 font-mono text-[9px] text-[var(--ct-muted)]">{report.claims.length}</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={view === 'references'}
              onClick={() => setView('references')}
              className={`rounded-lg px-3.5 py-2 text-[10px] font-semibold transition-all ${view === 'references' ? 'bg-white text-[var(--ct-ink)] shadow-sm' : 'text-[var(--ct-muted-strong)] hover:text-[var(--ct-ink)]'}`}
            >
              References <span className="ml-1 font-mono text-[9px] text-[var(--ct-muted)]">{report.references.length}</span>
            </button>
          </div>

          <div className="flex items-center gap-2 text-[10px] text-[var(--ct-muted)]">
            <Filter className="h-3.5 w-3.5" />
            {view === 'claims' ? `${filteredClaims.length} shown` : `${filteredReferences.length} shown`}
          </div>
        </div>

        {view === 'claims' ? (
          <>
            <div className="flex flex-wrap items-center gap-1.5 border-b border-[var(--ct-line)] pb-3">
              {FILTERS.map((item) => {
                const count = item.id === 'all' ? report.claims.length : computedCounts[item.id]
                const active = filter === item.id
                return (
                  <button
                    key={item.id}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setFilter(item.id)}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[9px] font-semibold transition-colors ${
                      active
                        ? 'bg-[var(--ct-active)] text-[var(--ct-ink)]'
                        : 'text-[var(--ct-muted)] hover:bg-[var(--ct-hover)] hover:text-[var(--ct-ink)]'
                    }`}
                  >
                    {item.label}
                    <span className="font-mono text-[9px] opacity-70">{count}</span>
                  </button>
                )
              })}
            </div>

            {searchQuery.trim() && (
              <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] text-[var(--ct-muted-strong)]">
                <span>
                  {filteredClaims.length} claim{filteredClaims.length === 1 ? '' : 's'} match <strong className="font-semibold text-[var(--ct-ink)]">“{searchQuery.trim()}”</strong>
                </span>
                <button type="button" onClick={onClearSearch} className="inline-flex items-center gap-1 font-semibold text-[var(--ct-accent)] hover:underline">
                  Clear search
                </button>
              </div>
            )}

            <div className="overflow-hidden border-y border-[var(--ct-line)]">
              {filteredClaims.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-16 text-center">
                  <Search className="h-5 w-5 text-[var(--ct-muted)]" />
                  <p className="mt-3 text-[12px] font-semibold text-[var(--ct-ink)]">No matching claims</p>
                  <p className="mt-1 max-w-sm text-[10px] leading-relaxed text-[var(--ct-muted)]">Try another search term or select a different verdict filter.</p>
                  {(filter !== 'all' || searchQuery.trim()) && (
                    <button
                      type="button"
                      onClick={() => {
                        setFilter('all')
                        onClearSearch()
                      }}
                      className="mt-3 text-[10px] font-semibold text-[var(--ct-accent)] hover:underline"
                    >
                      Reset filters
                    </button>
                  )}
                </div>
              ) : (
                <div className="divide-y divide-[var(--ct-line)]">
                  {filteredClaims.map((claim, index) => {
                    const verdict = effectiveVerdict(claim, threshold)
                    const abstainedBySlider = claim.raw_verdict !== 'unverifiable' && claim.verdict_confidence < threshold
                    return (
                      <button
                        key={claim.claim_id}
                        type="button"
                        onClick={() => onSelectClaim(claim)}
                        aria-label={`Review claim ${claim.claim_id}: ${claim.claim_text}`}
                        className="group flex w-full flex-col gap-3 px-3 py-4 text-left transition-colors hover:bg-[var(--ct-hover)] focus-visible:bg-[var(--ct-hover)] sm:px-4 lg:flex-row lg:items-start lg:justify-between"
                      >
                        <div className="flex min-w-0 flex-1 gap-3">
                          <span className="mt-0.5 w-6 shrink-0 font-mono text-[9px] text-[var(--ct-muted)]">{String(index + 1).padStart(2, '0')}</span>
                          <div className="min-w-0 flex-1">
                            <div className="mb-2 flex flex-wrap items-center gap-x-3 gap-y-1">
                              <span className="font-mono text-[9px] text-[var(--ct-muted)]">{claim.claim_id}</span>
                              <VerdictBadge verdict={verdict} />
                              <CoverageLabel coverage={claim.evidence_coverage} />
                              {abstainedBySlider && (
                                <span className="rounded-md bg-[var(--ct-soft)] px-1.5 py-0.5 text-[8px] font-medium text-[var(--ct-muted-strong)]">
                                  Below threshold
                                </span>
                              )}
                            </div>
                            <p className="text-[12px] font-semibold leading-[1.65] text-[var(--ct-ink)] sm:text-[13px]">{claim.claim_text}</p>
                            <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[9px] text-[var(--ct-muted)]">
                              <span>{claim.location.section || 'Section not identified'}</span>
                              {claim.location.page > 0 && <span>Page {claim.location.page}</span>}
                              {claim.citation_keys.length > 0 && <span className="truncate">{claim.citation_keys.join(' · ')}</span>}
                              <span>{claim.evidence_passages.length} evidence passage{claim.evidence_passages.length === 1 ? '' : 's'}</span>
                            </div>
                          </div>
                        </div>
                        <div className="flex shrink-0 items-center justify-between gap-4 pl-9 lg:justify-end lg:pl-0">
                          <div className="text-left lg:text-right">
                            <div className="font-mono text-[12px] font-semibold tabular text-[var(--ct-ink)]">{Math.round(claim.verdict_confidence * 100)}%</div>
                            <div className="mt-0.5 text-[8px] uppercase tracking-[0.1em] text-[var(--ct-muted)]">Reported score</div>
                          </div>
                          <ArrowRight className="h-4 w-4 text-[var(--ct-muted)] transition-transform group-hover:translate-x-0.5 group-hover:text-[var(--ct-accent)]" />
                        </div>
                      </button>
                    )
                  })}
                </div>
              )}
            </div>
          </>
        ) : (
          <>
            {searchQuery.trim() && (
              <div className="flex items-center justify-between text-[10px] text-[var(--ct-muted-strong)]">
                <span>{filteredReferences.length} references match “{searchQuery.trim()}”</span>
                <button type="button" onClick={onClearSearch} className="font-semibold text-[var(--ct-accent)] hover:underline">Clear search</button>
              </div>
            )}
            <div className="overflow-hidden border-y border-[var(--ct-line)]">
              {filteredReferences.length === 0 ? (
                <p className="py-12 text-center text-[11px] text-[var(--ct-muted)]">No references match this search.</p>
              ) : (
                <div className="divide-y divide-[var(--ct-line)]">
                  {filteredReferences.map((reference, index) => {
                    const referenceClaims = report.claims.filter((claim) => claim.reference_ids.includes(reference.id))
                    const link = reference.open_access_url || reference.matched_url
                    return (
                      <div key={reference.id} className="flex flex-col gap-3 px-3 py-4 sm:px-4 lg:flex-row lg:items-start lg:justify-between">
                        <div className="flex min-w-0 gap-3">
                          <span className="mt-0.5 w-6 shrink-0 font-mono text-[9px] text-[var(--ct-muted)]">{String(index + 1).padStart(2, '0')}</span>
                          <div className="min-w-0 flex-1">
                            <div className="mb-1.5 flex flex-wrap items-center gap-2">
                              <span className="font-mono text-[9px] text-[var(--ct-muted)]">{reference.key}</span>
                              <ExistenceBadge status={reference.existence_status} />
                            </div>
                            <h3 className="text-[12px] font-semibold leading-relaxed text-[var(--ct-ink)]">
                              {reference.matched_title || reference.supplied_title || reference.raw_reference}
                            </h3>
                            <p className="mt-1 text-[9px] leading-relaxed text-[var(--ct-muted-strong)]">
                              {reference.matched_authors.length > 0 ? reference.matched_authors.join(', ') : reference.supplied_authors.join(', ')}
                              {reference.matched_year ? ` · ${reference.matched_year}` : reference.supplied_year ? ` · ${reference.supplied_year}` : ''}
                              {reference.matched_venue ? ` · ${reference.matched_venue}` : ''}
                            </p>
                            {reference.comparison.discrepancies.length > 0 && (
                              <p className="mt-2 text-[9px] leading-relaxed text-[var(--ct-warning)]">{reference.comparison.discrepancies.join(' ')}</p>
                            )}
                            {reference.notes && <p className="mt-1 text-[9px] leading-relaxed text-[var(--ct-muted)]">{reference.notes}</p>}
                          </div>
                        </div>
                        <div className="flex shrink-0 items-center justify-between gap-4 pl-9 lg:justify-end lg:pl-0">
                          <div className="text-left lg:text-right">
                            <div className="font-mono text-[11px] font-semibold tabular text-[var(--ct-ink)]">{Math.round(reference.citation_confidence * 100)}%</div>
                            <div className="text-[8px] uppercase tracking-[0.1em] text-[var(--ct-muted)]">Match score</div>
                            <div className="mt-1 text-[8px] text-[var(--ct-muted)]">{referenceClaims.length} linked claim{referenceClaims.length === 1 ? '' : 's'}</div>
                          </div>
                          {link && (
                            <a
                              href={link}
                              target="_blank"
                              rel="noreferrer"
                              aria-label={`Open source for ${reference.key}`}
                              className="rounded-lg border border-[var(--ct-line)] p-2 text-[var(--ct-muted)] transition-colors hover:border-[var(--ct-line-strong)] hover:text-[var(--ct-accent)]"
                            >
                              <ExternalLink className="h-3.5 w-3.5" />
                            </a>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          </>
        )}
      </section>

      <section className="flex items-start gap-2 border-t border-[var(--ct-line)] pt-4 text-[9px] leading-relaxed text-[var(--ct-muted)]">
        <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        <p>
          Automated verdicts are evidence-assessment signals, not proof. Scores shown here are not calibrated probabilities; inspect the retrieved passages and cited publication before relying on a decision.
        </p>
      </section>
    </div>
  )
}
