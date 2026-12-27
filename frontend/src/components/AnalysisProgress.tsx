import { useEffect, useState } from 'react'

const STAGES = [
  'Extracting claims, sections, and citation formats',
  'Resolving references across Crossref, OpenAlex, and Semantic Scholar',
  'Retrieving evidence passages via hybrid search',
  'Comparing structured attributes and applying abstention threshold',
]

export function AnalysisProgress({ label }: { label: string }) {
  const [step, setStep] = useState(0)

  useEffect(() => {
    const timer = setInterval(() => {
      setStep((s) => (s < STAGES.length - 1 ? s + 1 : s))
    }, 850)
    return () => clearInterval(timer)
  }, [])

  const pct = Math.round(((step + 1) / STAGES.length) * 100)

  return (
    <div className="max-w-lg py-16 space-y-8">
      <div className="space-y-1">
        <div className="flex items-baseline justify-between">
          <h2 className="text-xl font-bold text-[#141514]">Verifying citations</h2>
          <span className="font-mono text-sm font-semibold text-[#3F584C] tabular">{pct}%</span>
        </div>
        <p className="text-xs text-[#6F7470]">{label}</p>
      </div>

      <div className="h-1 bg-[#DEDED8]">
        <div
          className="h-full bg-[#141514] transition-all duration-500"
          style={{ width: `${pct}%` }}
        />
      </div>

      <div className="divide-y divide-[#DEDED8] border-y border-[#DEDED8]">
        {STAGES.map((stage, i) => (
          <div
            key={stage}
            className={`py-3 text-xs flex items-center justify-between ${
              i < step ? 'text-[#5F6460]' : i === step ? 'text-[#141514] font-semibold' : 'text-[#A0A4A0]'
            }`}
          >
            <span>{stage}</span>
            <span className="font-mono text-[11px]">{i < step ? 'done' : i === step ? 'running' : 'queued'}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
