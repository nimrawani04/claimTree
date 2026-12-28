import { useRef, useState } from 'react'
import { ArrowRight } from 'lucide-react'
import type { SampleCase, WorkspaceStats } from '../types'

interface LandingInputProps {
  samples: SampleCase[]
  stats: WorkspaceStats | null
  threshold: number
  onThresholdChange: (v: number) => void
  onVerifyText: (text: string, useLiveApis: boolean, mode: 'claim_support' | 'existence_only') => void
  onVerifyPdf: (file: File, useLiveApis: boolean, mode: 'claim_support' | 'existence_only') => void
  onRunSample: (sampleId: string, useLiveApis: boolean) => void
  onOpenHistory: () => void
  error: string | null
}

export function LandingInput({
  samples,
  stats,
  threshold,
  onThresholdChange,
  onVerifyText,
  onVerifyPdf,
  onRunSample,
  onOpenHistory,
  error,
}: LandingInputProps) {
  const [inputMode, setInputMode] = useState<'text' | 'pdf'>('text')
  const [verifyMode, setVerifyMode] = useState<'claim_support' | 'existence_only'>('claim_support')
  const [text, setText] = useState('')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [useLiveApis, setUseLiveApis] = useState(true)
  const [dragging, setDragging] = useState(false)
  const fileRef = useRef<HTMLInputElement>(null)

  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0

  const totalClaims = stats?.total_claims ?? 0
  const totalRefs = stats?.total_references ?? 0
  const verifiedRefs = stats?.verified_references ?? 0
  const verifiedPct = totalRefs > 0 ? Math.round((verifiedRefs / totalRefs) * 100) : null
  const totalDocs = stats?.total_documents ?? 0

  const handleSubmit = () => {
    if (inputMode === 'text') {
      if (text.trim().length < 10) return
      onVerifyText(text.trim(), useLiveApis, verifyMode)
    } else if (selectedFile) {
      onVerifyPdf(selectedFile, useLiveApis, verifyMode)
    }
  }

  return (
    <div className="space-y-12">
      {/* Data-driven flat metric strip separated only by vertical hairlines */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-y-6 hairline-b pb-8">
        <div className="pr-6 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Claims checked</div>
          <div className="text-3xl font-bold text-[#141514] tabular mt-1">{totalClaims}</div>
        </div>
        <div className="lg:px-6 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">References verified</div>
          <div className="text-3xl font-bold text-[#141514] tabular mt-1">
            {verifiedPct !== null ? `${verifiedPct}%` : '—'}
            {totalRefs > 0 && (
              <span className="text-xs font-mono font-normal text-[#6F7470] ml-2">
                {verifiedRefs}/{totalRefs}
              </span>
            )}
          </div>
        </div>
        <div className="pr-6 lg:px-6 lg:border-r lg:border-[#DEDED8]">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Saved reports</div>
          <button
            type="button"
            onClick={onOpenHistory}
            className="text-3xl font-bold text-[#141514] tabular mt-1 hover:text-[#3F584C] transition-colors"
          >
            {totalDocs}
          </button>
        </div>
        <div className="lg:pl-6">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Abstention threshold</div>
          <div className="text-3xl font-bold text-[#3F584C] tabular mt-1">{Math.round(threshold * 100)}%</div>
        </div>
      </div>

      {/* Open-canvas input workspace (no outer card box) */}
      <div className="grid lg:grid-cols-12 gap-10">
        <div className="lg:col-span-8 space-y-5">
          {/* Underline mode switch */}
          <div className="flex items-center justify-between hairline-b">
            <div className="flex items-center gap-6">
              <button
                type="button"
                onClick={() => setInputMode('text')}
                className={`pb-3 text-sm font-semibold border-b-2 -mb-px transition-colors ${
                  inputMode === 'text'
                    ? 'border-[#141514] text-[#141514]'
                    : 'border-transparent text-[#7A7E7B] hover:text-[#141514]'
                }`}
              >
                Paste text
              </button>
              <button
                type="button"
                onClick={() => setInputMode('pdf')}
                className={`pb-3 text-sm font-semibold border-b-2 -mb-px transition-colors ${
                  inputMode === 'pdf'
                    ? 'border-[#141514] text-[#141514]'
                    : 'border-transparent text-[#7A7E7B] hover:text-[#141514]'
                }`}
              >
                Upload PDF
              </button>
            </div>
            {inputMode === 'text' && text.length > 0 && (
              <button
                type="button"
                onClick={() => setText('')}
                className="pb-3 text-xs text-[#7A7E7B] hover:text-[#141514]"
              >
                Clear
              </button>
            )}
          </div>

          {inputMode === 'text' ? (
            <div className="space-y-1.5">
              <textarea
                value={text}
                onChange={(e) => setText(e.target.value)}
                onKeyDown={(e) => {
                  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && text.trim().length >= 10) {
                    e.preventDefault()
                    handleSubmit()
                  }
                }}
                rows={9}
                placeholder="Paste a literature review, research paragraph, or AI-generated answer containing APA, IEEE, or Harvard citations..."
                className="w-full bg-transparent text-[15px] text-[#141514] placeholder:text-[#969A96] leading-relaxed outline-none resize-none py-1 border-b border-[#DEDED8] focus:border-[#141514] transition-colors"
              />
              <div className="flex items-center justify-between text-[11px] font-mono text-[#7A7E7B]">
                <span>{wordCount} words · {text.length} chars</span>
                <span>Ctrl+Enter to verify</span>
              </div>
            </div>
          ) : (
            <div
              onDragOver={(e) => {
                e.preventDefault()
                setDragging(true)
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault()
                setDragging(false)
                const file = e.dataTransfer.files?.[0]
                if (file && file.name.toLowerCase().endsWith('.pdf')) setSelectedFile(file)
              }}
              onClick={() => fileRef.current?.click()}
              className={`border-y py-16 text-center cursor-pointer transition-colors ${
                dragging ? 'border-[#3F584C] bg-[#EAEFE9]' : 'border-dashed border-[#C8CBC4] hover:border-[#141514]'
              }`}
            >
              <input
                ref={fileRef}
                type="file"
                accept=".pdf"
                className="hidden"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              />
              {selectedFile ? (
                <div className="space-y-1">
                  <div className="text-sm font-bold text-[#141514]">{selectedFile.name}</div>
                  <div className="text-xs font-mono text-[#6F7470]">{(selectedFile.size / 1024).toFixed(1)} KB</div>
                </div>
              ) : (
                <div className="space-y-1">
                  <div className="text-sm font-semibold text-[#141514]">Drop a PDF here or click to select</div>
                  <div className="text-xs text-[#6F7470]">Digital PDF up to 25 MB</div>
                </div>
              )}
            </div>
          )}

          {error && <div className="text-xs font-medium text-[#8E3227]">{error}</div>}

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-2">
            <label className="inline-flex items-center gap-2.5 text-xs text-[#555A56] cursor-pointer select-none">
              <input
                type="checkbox"
                checked={useLiveApis}
                onChange={(e) => setUseLiveApis(e.target.checked)}
                className="accent-[#141514]"
              />
              Query Crossref, OpenAlex and Semantic Scholar live
            </label>

            <button
              type="button"
              onClick={handleSubmit}
              disabled={inputMode === 'text' ? text.trim().length < 10 : !selectedFile}
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 bg-[#141514] text-[#F4F4F0] text-xs font-semibold tracking-wide hover:bg-[#3F584C] disabled:opacity-35 disabled:cursor-not-allowed transition-colors"
            >
              Verify citations
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Right open column: mode, threshold control + notes */}
        <div className="lg:col-span-4 lg:border-l lg:border-[#DEDED8] lg:pl-8 space-y-8">
          <div className="space-y-2.5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">
              Verification mode
            </div>
            <div className="flex gap-4 text-xs">
              <button
                type="button"
                onClick={() => setVerifyMode('claim_support')}
                className={
                  verifyMode === 'claim_support'
                    ? 'font-bold text-[#141514] underline underline-offset-4'
                    : 'text-[#6F7470] hover:text-[#141514]'
                }
              >
                Claim support
              </button>
              <button
                type="button"
                onClick={() => setVerifyMode('existence_only')}
                className={
                  verifyMode === 'existence_only'
                    ? 'font-bold text-[#141514] underline underline-offset-4'
                    : 'text-[#6F7470] hover:text-[#141514]'
                }
              >
                Existence only
              </button>
            </div>
          </div>

          <div className="hairline-t pt-6 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">
                Abstention threshold
              </span>
              <span className="font-mono text-sm font-semibold text-[#141514] tabular">
                {Math.round(threshold * 100)}%
              </span>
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
            <div className="flex justify-between text-[11px] text-[#7A7E7B]">
              <span>More answers</span>
              <span>{threshold >= 0.75 ? 'Strict' : threshold >= 0.55 ? 'Balanced' : 'Permissive'}</span>
              <span>More cautious</span>
            </div>
            <p className="text-xs text-[#5F6460] leading-relaxed pt-1">
              Claims with verdict confidence below {Math.round(threshold * 100)}% are abstained to Unverifiable rather than guessed.
            </p>
          </div>

          <div className="hairline-t pt-6 space-y-2">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Core principle</div>
            <p className="text-xs text-[#5F6460] leading-relaxed">
              A real citation is not necessarily a valid citation, and missing evidence is not proof of a false claim.
            </p>
          </div>
        </div>
      </div>

      {/* Editorial Sample Rows (no cards) */}
      <div className="hairline-t pt-8 space-y-4">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Sample inputs</div>
        <div className="divide-y divide-[#DEDED8] border-y border-[#DEDED8]">
          {samples.map((s) => (
            <div
              key={s.id}
              className="py-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="space-y-1 max-w-2xl">
                <h3 className="text-sm font-bold text-[#141514]">{s.title}</h3>
                <p className="text-xs text-[#5F6460] leading-relaxed">{s.description}</p>
              </div>
              <div className="flex items-center gap-4 shrink-0 text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => {
                    setInputMode('text')
                    setText(s.text)
                    window.scrollTo({ top: 0, behavior: 'smooth' })
                  }}
                  className="text-[#5F6460] hover:text-[#141514] transition-colors"
                >
                  Load text
                </button>
                <button
                  type="button"
                  onClick={() => onRunSample(s.id, false)}
                  className="inline-flex items-center gap-1 text-[#3F584C] hover:text-[#141514] transition-colors"
                >
                  Run demo
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
