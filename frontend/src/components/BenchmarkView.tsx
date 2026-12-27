import { ArrowRight } from 'lucide-react'
import type { WorkspaceStats } from '../types'

interface BenchmarkViewProps {
  stats: WorkspaceStats | null
  onStartVerify: () => void
}

export function BenchmarkView({ stats, onStartVerify }: BenchmarkViewProps) {
  if (!stats || stats.total_claims === 0) {
    return (
      <div className="py-16 space-y-4 max-w-md">
        <h2 className="text-lg font-bold text-[#141514]">No live analytics yet</h2>
        <p className="text-xs text-[#5F6460] leading-relaxed">
          All analytics and threshold curves are computed directly from verified documents stored in your local database.
        </p>
        <button
          type="button"
          onClick={onStartVerify}
          className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-[#141514] text-[#F4F4F0] text-xs font-semibold hover:bg-[#3F584C] transition-colors"
        >
          Verify a document
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>
    )
  }

  const curve = stats.threshold_curve
  const svgW = 680
  const svgH = 220
  const padL = 44
  const padB = 34
  const padT = 18
  const padR = 20
  const plotW = svgW - padL - padR
  const plotH = svgH - padT - padB

  const toX = (t: number) => padL + ((t - 0.3) / 0.6) * plotW
  const toY = (pct: number) => padT + ((100 - pct) / 100) * plotH
  const covLine = curve.map((p) => `${toX(p.threshold)},${toY(p.coverage_pct)}`).join(' ')
  const confLine = curve.map((p) => `${toX(p.threshold)},${toY(p.avg_judged_confidence_pct)}`).join(' ')
  const verifiedPct = stats.total_references > 0 ? Math.round((stats.verified_references / stats.total_references) * 100) : 0

  const verdictRows = [
    { label: 'Supported', count: stats.verdict_counts.supported || 0, color: '#3F584C' },
    { label: 'Partially supported', count: stats.verdict_counts.partially_supported || 0, color: '#B98B2B' },
    { label: 'Unsupported', count: stats.verdict_counts.unsupported || 0, color: '#B54B3E' },
    { label: 'Unverifiable', count: stats.verdict_counts.unverifiable || 0, color: '#9EA39E' },
  ]

  return (
    <div className="space-y-12">
      {/* Live metric strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-y-5 hairline-b pb-8">
        <div className="pr-6 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Documents</div>
          <div className="text-3xl font-bold text-[#141514] tabular mt-1">{stats.total_documents}</div>
        </div>
        <div className="lg:px-6 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Claims checked</div>
          <div className="text-3xl font-bold text-[#141514] tabular mt-1">{stats.total_claims}</div>
        </div>
        <div className="pr-6 lg:px-6 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">References verified</div>
          <div className="text-3xl font-bold text-[#141514] tabular mt-1">{verifiedPct}%</div>
        </div>
        <div className="lg:pl-6">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Avg. verdict conf.</div>
          <div className="text-3xl font-bold text-[#3F584C] tabular mt-1">{Math.round(stats.avg_verdict_confidence * 100)}%</div>
        </div>
      </div>

      {/* Live Threshold Sweep Curve */}
      <div className="space-y-4">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-[#141514]">Coverage vs. abstention threshold</h2>
            <p className="text-xs text-[#6F7470]">Computed directly from {stats.total_claims} claims stored in SQLite.</p>
          </div>
          <div className="flex items-center gap-5 text-[11px] text-[#5F6460]">
            <span>Solid line: coverage %</span>
            <span>Dashed line: avg. judged confidence</span>
          </div>
        </div>

        <div className="overflow-x-auto">
          <svg viewBox={`0 0 ${svgW} ${svgH}`} className="w-full max-w-3xl">
            {[0, 25, 50, 75, 100].map((v) => (
              <g key={v}>
                <line x1={padL} y1={toY(v)} x2={svgW - padR} y2={toY(v)} stroke="#DEDED8" />
                <text x={padL - 8} y={toY(v) + 4} textAnchor="end" fontSize="10" fill="#7A7E7B">
                  {v}%
                </text>
              </g>
            ))}
            {curve.map((p) => (
              <text key={p.threshold} x={toX(p.threshold)} y={svgH - 12} textAnchor="middle" fontSize="10" fill="#6F7470">
                {Math.round(p.threshold * 100)}%
              </text>
            ))}
            <polyline fill="none" stroke="#3F584C" strokeWidth="2.2" points={covLine} />
            <polyline fill="none" stroke="#141514" strokeWidth="1.6" strokeDasharray="4 4" points={confLine} />
            {curve.map((p) => (
              <circle key={p.threshold} cx={toX(p.threshold)} cy={toY(p.coverage_pct)} r="3.5" fill="#141514" />
            ))}
          </svg>
        </div>
      </div>

      {/* Verdict distribution + Sweep table */}
      <div className="grid lg:grid-cols-12 gap-10 hairline-t pt-8">
        <div className="lg:col-span-5 space-y-4">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Verdict distribution</div>
          <div className="space-y-3.5">
            {verdictRows.map((row) => {
              const pct = stats.total_claims ? Math.round((row.count / stats.total_claims) * 100) : 0
              return (
                <div key={row.label} className="space-y-1 text-xs">
                  <div className="flex justify-between">
                    <span className="text-[#3F4340]">{row.label}</span>
                    <span className="font-mono tabular text-[#141514]">{row.count} ({pct}%)</span>
                  </div>
                  <div className="h-1.5 bg-[#E1E2DC]">
                    <div className="h-full" style={{ width: `${pct}%`, backgroundColor: row.color }} />
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        <div className="lg:col-span-7 overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-left text-[11px] font-semibold uppercase tracking-wider text-[#7A7E7B] hairline-b">
                <th className="py-2 pr-4">Threshold</th>
                <th className="py-2 pr-4">Judged</th>
                <th className="py-2 pr-4">Coverage</th>
                <th className="py-2">Avg. conf.</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#DEDED8] font-mono tabular">
              {curve.map((p) => (
                <tr key={p.threshold}>
                  <td className="py-2.5 pr-4 text-[#141514] font-semibold">{Math.round(p.threshold * 100)}%</td>
                  <td className="py-2.5 pr-4 text-[#5F6460]">{p.judged_count}/{p.total_claims}</td>
                  <td className="py-2.5 pr-4 text-[#3F584C]">{p.coverage_pct}%</td>
                  <td className="py-2.5 text-[#141514]">{p.avg_judged_confidence_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
