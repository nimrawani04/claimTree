import type { EvidenceCoverage, ExistenceStatus, SupportVerdict } from '../types'

export function VerdictBadge({ verdict }: { verdict: SupportVerdict }) {
  const map: Record<SupportVerdict, { label: string; dot: string; text: string }> = {
    supported: { label: 'Supported', dot: 'bg-[#3F584C]', text: 'text-[#2F463B]' },
    partially_supported: { label: 'Partially supported', dot: 'bg-[#B98B2B]', text: 'text-[#876216]' },
    unsupported: { label: 'Unsupported', dot: 'bg-[#B54B3E]', text: 'text-[#8E3227]' },
    unverifiable: { label: 'Unverifiable', dot: 'bg-[#8F9590]', text: 'text-[#555A56]' },
  }
  const { label, dot, text } = map[verdict] || map.unverifiable
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-semibold ${text}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${dot}`} />
      {label}
    </span>
  )
}

export function ExistenceBadge({ status }: { status: ExistenceStatus }) {
  const map: Record<ExistenceStatus, { label: string; dot: string; text: string }> = {
    verified: { label: 'Verified', dot: 'bg-[#3F584C]', text: 'text-[#2F463B]' },
    verified_with_discrepancies: { label: 'Metadata discrepancy', dot: 'bg-[#B98B2B]', text: 'text-[#876216]' },
    ambiguous_match: { label: 'Ambiguous match', dot: 'bg-[#5B7A94]', text: 'text-[#3B556B]' },
    fabrication_suspected: { label: 'Fabrication suspected', dot: 'bg-[#B54B3E]', text: 'text-[#8E3227]' },
    verification_unavailable: { label: 'Unavailable', dot: 'bg-[#8F9590]', text: 'text-[#555A56]' },
    not_found: { label: 'Not found', dot: 'bg-[#8F9590]', text: 'text-[#555A56]' },
  }
  const { label, dot, text } = map[status] || map.not_found
  return (
    <span className={`inline-flex items-center gap-1.5 text-xs font-semibold ${text}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${dot}`} />
      {label}
    </span>
  )
}

export function CoverageLabel({ coverage }: { coverage: EvidenceCoverage }) {
  const labels: Record<EvidenceCoverage, string> = {
    full_text: 'Full text',
    results_section: 'Results section',
    abstract: 'Abstract only',
    metadata_only: 'Metadata only',
    none: 'No evidence',
  }
  return <span className="text-[11px] font-mono text-[#6F7470]">{labels[coverage] || 'No evidence'}</span>
}
