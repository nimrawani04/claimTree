import type { EvidenceCoverage, ExistenceStatus, SupportVerdict } from '../types'

export function VerdictBadge({ verdict }: { verdict: SupportVerdict }) {
  const map: Record<SupportVerdict, { label: string; dot: string; text: string; surface: string }> = {
    supported: {
      label: 'Supported',
      dot: 'bg-[var(--ct-success)]',
      text: 'text-[var(--ct-success)]',
      surface: 'bg-[var(--ct-success-soft)]',
    },
    partially_supported: {
      label: 'Partially supported',
      dot: 'bg-[var(--ct-warning)]',
      text: 'text-[var(--ct-warning)]',
      surface: 'bg-[var(--ct-warning-soft)]',
    },
    unsupported: {
      label: 'Unsupported',
      dot: 'bg-[var(--ct-danger)]',
      text: 'text-[var(--ct-danger)]',
      surface: 'bg-[var(--ct-danger-soft)]',
    },
    unverifiable: {
      label: 'Unverifiable',
      dot: 'bg-[var(--ct-neutral)]',
      text: 'text-[var(--ct-muted-strong)]',
      surface: 'bg-[var(--ct-soft)]',
    },
  }
  const { label, dot, text, surface } = map[verdict] || map.unverifiable
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-[9px] font-semibold ${text} ${surface}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {label}
    </span>
  )
}

export function ExistenceBadge({ status }: { status: ExistenceStatus }) {
  const map: Record<ExistenceStatus, { label: string; dot: string; text: string; surface: string }> = {
    verified: {
      label: 'Verified',
      dot: 'bg-[var(--ct-success)]',
      text: 'text-[var(--ct-success)]',
      surface: 'bg-[var(--ct-success-soft)]',
    },
    verified_with_discrepancies: {
      label: 'Metadata discrepancy',
      dot: 'bg-[var(--ct-warning)]',
      text: 'text-[var(--ct-warning)]',
      surface: 'bg-[var(--ct-warning-soft)]',
    },
    ambiguous_match: {
      label: 'Ambiguous match',
      dot: 'bg-sky-700',
      text: 'text-sky-800',
      surface: 'bg-sky-50',
    },
    fabrication_suspected: {
      label: 'Fabrication suspected',
      dot: 'bg-[var(--ct-danger)]',
      text: 'text-[var(--ct-danger)]',
      surface: 'bg-[var(--ct-danger-soft)]',
    },
    verification_unavailable: {
      label: 'Unavailable',
      dot: 'bg-[var(--ct-neutral)]',
      text: 'text-[var(--ct-muted-strong)]',
      surface: 'bg-[var(--ct-soft)]',
    },
    not_found: {
      label: 'Not found',
      dot: 'bg-[var(--ct-neutral)]',
      text: 'text-[var(--ct-muted-strong)]',
      surface: 'bg-[var(--ct-soft)]',
    },
  }
  const { label, dot, text, surface } = map[status] || map.not_found
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-[9px] font-semibold ${text} ${surface}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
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
  return (
    <span className="inline-flex items-center rounded-md border border-[var(--ct-line)] px-2 py-1 text-[8px] font-medium text-[var(--ct-muted-strong)]">
      {labels[coverage] || 'No evidence'}
    </span>
  )
}
