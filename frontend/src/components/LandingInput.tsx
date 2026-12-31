import { useRef, useState } from 'react'
import {
  ArrowRight,
  BookOpen,
  Check,
  FileText,
  FileUp,
  History,
  Info,
  Layers3,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  UploadCloud,
  X,
} from 'lucide-react'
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
  const [fileError, setFileError] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const wordCount = text.trim() ? text.trim().split(/\s+/).length : 0
  const totalClaims = stats?.total_claims ?? 0
  const totalRefs = stats?.total_references ?? 0
  const verifiedRefs = stats?.verified_references ?? 0
  const verifiedPct = totalRefs > 0 ? Math.round((verifiedRefs / totalRefs) * 100) : null
  const totalDocs = stats?.total_documents ?? 0

  const acceptFile = (file?: File) => {
    if (!file) return
    const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
    if (!isPdf) {
      setFileError('Please choose a PDF document.')
      setSelectedFile(null)
      return
    }
    setFileError(null)
    setSelectedFile(file)
  }

  const handleSubmit = () => {
    if (inputMode === 'text') {
      if (text.trim().length < 10) return
      onVerifyText(text.trim(), useLiveApis, verifyMode)
    } else if (selectedFile) {
      onVerifyPdf(selectedFile, useLiveApis, verifyMode)
    }
  }

  const canSubmit = inputMode === 'text' ? text.trim().length >= 10 : !!selectedFile

  return (
    <div className="ct-enter space-y-9 sm:space-y-11">
      <section className="flex flex-col gap-6 xl:flex-row xl:items-end xl:justify-between">
        <div className="max-w-3xl">
          <div className="mb-3 inline-flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-[var(--ct-accent)]">
            <Sparkles className="h-3.5 w-3.5" />
            Evidence intelligence workspace
          </div>
          <h2 className="max-w-3xl text-[32px] font-semibold leading-[1.08] tracking-[-0.055em] text-[var(--ct-ink)] sm:text-[42px]">
            Trace the claim.
            <span className="block text-[var(--ct-accent)]">Trust the evidence.</span>
          </h2>
          <p className="mt-4 max-w-2xl text-[13px] leading-[1.8] text-[var(--ct-muted-strong)] sm:text-[14px]">
            Check whether a cited publication actually supports the statement it is attached to. Start with a research excerpt or a complete PDF.
          </p>
        </div>

        <div className="grid grid-cols-3 gap-0 border-y border-[var(--ct-line)] py-3 xl:min-w-[390px]">
          <div className="pr-3">
            <div className="text-[9px] font-semibold uppercase tracking-[0.12em] text-[var(--ct-muted)]">Claims reviewed</div>
            <div className="mt-1 text-[22px] font-semibold tracking-[-0.04em] text-[var(--ct-ink)] tabular">{totalClaims}</div>
          </div>
          <div className="border-l border-[var(--ct-line)] px-3">
            <div className="text-[9px] font-semibold uppercase tracking-[0.12em] text-[var(--ct-muted)]">Refs verified</div>
            <div className="mt-1 text-[22px] font-semibold tracking-[-0.04em] text-[var(--ct-ink)] tabular">
              {verifiedPct === null ? '—' : `${verifiedPct}%`}
            </div>
          </div>
          <button
            type="button"
            onClick={onOpenHistory}
            className="border-l border-[var(--ct-line)] px-3 text-left transition-colors hover:bg-[var(--ct-hover)]"
            aria-label={`Open ${totalDocs} saved reports`}
          >
            <div className="text-[9px] font-semibold uppercase tracking-[0.12em] text-[var(--ct-muted)]">Saved reports</div>
            <div className="mt-1 flex items-center gap-1.5 text-[22px] font-semibold tracking-[-0.04em] text-[var(--ct-ink)] tabular">
              {totalDocs}<History className="h-3.5 w-3.5 text-[var(--ct-muted)]" />
            </div>
          </button>
        </div>
      </section>

      <section aria-label="New verification" className="overflow-hidden rounded-2xl border border-[var(--ct-line)] bg-[var(--ct-panel)] shadow-[0_18px_60px_rgba(28,43,35,0.045)]">
        <div className="grid min-w-0 xl:grid-cols-[minmax(0,1fr)_330px]">
          <div className="min-w-0 p-5 sm:p-7 lg:p-9">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--ct-line)] pb-4">
              <div>
                <div className="text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">New analysis</div>
                <div className="mt-1 text-[14px] font-semibold text-[var(--ct-ink)]">Add your research content</div>
              </div>
              <div className="inline-flex rounded-xl bg-[var(--ct-soft)] p-1" role="tablist" aria-label="Input type">
                <button
                  type="button"
                  role="tab"
                  aria-selected={inputMode === 'text'}
                  onClick={() => setInputMode('text')}
                  className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-[11px] font-semibold transition-all ${
                    inputMode === 'text' ? 'bg-white text-[var(--ct-ink)] shadow-sm' : 'text-[var(--ct-muted-strong)] hover:text-[var(--ct-ink)]'
                  }`}
                >
                  <FileText className="h-3.5 w-3.5" /> Paste text
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={inputMode === 'pdf'}
                  onClick={() => setInputMode('pdf')}
                  className={`inline-flex items-center gap-2 rounded-lg px-3 py-2 text-[11px] font-semibold transition-all ${
                    inputMode === 'pdf' ? 'bg-white text-[var(--ct-ink)] shadow-sm' : 'text-[var(--ct-muted-strong)] hover:text-[var(--ct-ink)]'
                  }`}
                >
                  <FileUp className="h-3.5 w-3.5" /> Upload PDF
                </button>
              </div>
            </div>

            {inputMode === 'text' ? (
              <div className="pt-5">
                <div className="mb-3 flex items-center justify-between gap-3">
                  <label htmlFor="claimtrace-research-input" className="text-[11px] font-semibold text-[var(--ct-ink)]">
                    Research excerpt
                  </label>
                  {text.length > 0 && (
                    <button
                      type="button"
                      onClick={() => setText('')}
                      className="inline-flex items-center gap-1 text-[10px] font-semibold text-[var(--ct-muted)] transition-colors hover:text-[var(--ct-ink)]"
                    >
                      <X className="h-3 w-3" /> Clear text
                    </button>
                  )}
                </div>
                <div className="rounded-xl border border-[var(--ct-line)] bg-[var(--ct-editor)] transition-colors focus-within:border-[var(--ct-accent)] focus-within:ring-4 focus-within:ring-[var(--ct-accent-soft)]">
                  <textarea
                    id="claimtrace-research-input"
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    onKeyDown={(e) => {
                      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && text.trim().length >= 10) {
                        e.preventDefault()
                        handleSubmit()
                      }
                    }}
                    rows={12}
                    spellCheck
                    placeholder="Paste a paragraph from your paper, literature review, or AI-generated response. Include its citations so ClaimTrace can trace each claim back to its source..."
                    className="min-h-[255px] w-full resize-y bg-transparent px-4 py-4 text-[13px] leading-[1.9] text-[var(--ct-ink)] outline-none placeholder:text-[var(--ct-placeholder)] sm:px-5 sm:py-5"
                    aria-describedby="claimtrace-input-help"
                  />
                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--ct-line)] px-4 py-2.5 text-[10px] text-[var(--ct-muted)] sm:px-5">
                    <span id="claimtrace-input-help">APA · IEEE · Harvard citations supported by the extractor</span>
                    <span className="font-mono tabular">{wordCount} words · {text.length} characters</span>
                  </div>
                </div>
                <div className="mt-3 flex items-center gap-2 text-[10px] leading-relaxed text-[var(--ct-muted)]">
                  <Info className="h-3.5 w-3.5 shrink-0" />
                  More surrounding context helps the verifier interpret the claim and its citation.
                </div>
              </div>
            ) : (
              <div className="pt-5">
                <input
                  ref={fileRef}
                  type="file"
                  accept="application/pdf,.pdf"
                  className="sr-only"
                  onChange={(e) => acceptFile(e.target.files?.[0])}
                  aria-label="Choose a PDF file"
                />
                <button
                  type="button"
                  onClick={() => fileRef.current?.click()}
                  onDragOver={(e) => {
                    e.preventDefault()
                    setDragging(true)
                  }}
                  onDragLeave={(e) => {
                    e.preventDefault()
                    setDragging(false)
                  }}
                  onDrop={(e) => {
                    e.preventDefault()
                    setDragging(false)
                    acceptFile(e.dataTransfer.files?.[0])
                  }}
                  className={`flex min-h-[300px] w-full flex-col items-center justify-center rounded-xl border border-dashed px-6 py-10 text-center transition-all ${
                    dragging
                      ? 'border-[var(--ct-accent)] bg-[var(--ct-accent-soft)]'
                      : 'border-[var(--ct-line-strong)] bg-[var(--ct-editor)] hover:border-[var(--ct-accent)] hover:bg-[var(--ct-hover)]'
                  }`}
                >
                  {selectedFile ? (
                    <>
                      <span className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-[var(--ct-accent-soft)] text-[var(--ct-accent)]">
                        <FileText className="h-6 w-6" />
                      </span>
                      <span className="max-w-full truncate text-[14px] font-semibold text-[var(--ct-ink)]">{selectedFile.name}</span>
                      <span className="mt-1 text-[11px] text-[var(--ct-muted)]">{(selectedFile.size / 1024 / 1024).toFixed(2)} MB · PDF selected</span>
                      <span className="mt-4 text-[10px] font-semibold text-[var(--ct-accent)]">Choose a different file</span>
                    </>
                  ) : (
                    <>
                      <span className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-white text-[var(--ct-accent)] shadow-sm">
                        <UploadCloud className="h-6 w-6" />
                      </span>
                      <span className="text-[14px] font-semibold text-[var(--ct-ink)]">Drop your research PDF here</span>
                      <span className="mt-1 text-[11px] text-[var(--ct-muted)]">or browse files from your device</span>
                      <span className="mt-4 rounded-lg border border-[var(--ct-line)] bg-white px-3 py-2 text-[10px] font-semibold text-[var(--ct-ink)]">Select PDF</span>
                    </>
                  )}
                </button>
                {selectedFile && (
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedFile(null)
                      if (fileRef.current) fileRef.current.value = ''
                    }}
                    className="mt-3 inline-flex items-center gap-1.5 text-[10px] font-semibold text-[var(--ct-muted)] hover:text-[var(--ct-danger)]"
                  >
                    <X className="h-3 w-3" /> Remove file
                  </button>
                )}
                {fileError && <p role="alert" className="mt-3 text-[11px] font-medium text-[var(--ct-danger)]">{fileError}</p>}
              </div>
            )}

            {(error || fileError) && (
              <div role="alert" className="mt-4 rounded-lg border border-[var(--ct-danger-line)] bg-[var(--ct-danger-soft)] px-3 py-2.5 text-[11px] font-medium text-[var(--ct-danger)]">
                {error || fileError}
              </div>
            )}

            <div className="mt-6 flex flex-col gap-4 border-t border-[var(--ct-line)] pt-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-2.5 text-[10px] leading-relaxed text-[var(--ct-muted-strong)]">
                <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[var(--ct-accent)]" />
                <span>Run evidence checks against retrieved academic sources. Missing evidence is not proof of a false claim.</span>
              </div>
              <button
                type="button"
                onClick={handleSubmit}
                disabled={!canSubmit}
                className="inline-flex min-h-11 shrink-0 items-center justify-center gap-2 rounded-xl bg-[var(--ct-accent)] px-5 text-[11px] font-semibold text-white shadow-[0_5px_16px_rgba(33,73,59,0.18)] transition-all hover:-translate-y-0.5 hover:bg-[var(--ct-accent-hover)] disabled:translate-y-0 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Start verification <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
            <p className="mt-2 text-right text-[9px] text-[var(--ct-muted)]">Tip: press Ctrl/⌘ + Enter to run text analysis</p>
          </div>

          <aside className="border-t border-[var(--ct-line)] bg-[var(--ct-inspector)] p-5 sm:p-7 xl:border-l xl:border-t-0 lg:p-7">
            <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Analysis controls
            </div>

            <div className="mt-6">
              <div className="text-[12px] font-semibold text-[var(--ct-ink)]">Verification goal</div>
              <p className="mt-1 text-[10px] leading-relaxed text-[var(--ct-muted)]">Choose what ClaimTrace should evaluate.</p>
              <div className="mt-3 grid grid-cols-2 rounded-xl border border-[var(--ct-line)] bg-white p-1">
                <button
                  type="button"
                  aria-pressed={verifyMode === 'claim_support'}
                  onClick={() => setVerifyMode('claim_support')}
                  className={`rounded-lg px-2 py-2.5 text-[10px] font-semibold transition-all ${
                    verifyMode === 'claim_support' ? 'bg-[var(--ct-active)] text-[var(--ct-ink)] shadow-sm' : 'text-[var(--ct-muted)] hover:text-[var(--ct-ink)]'
                  }`}
                >
                  Claim support
                </button>
                <button
                  type="button"
                  aria-pressed={verifyMode === 'existence_only'}
                  onClick={() => setVerifyMode('existence_only')}
                  className={`rounded-lg px-2 py-2.5 text-[10px] font-semibold transition-all ${
                    verifyMode === 'existence_only' ? 'bg-[var(--ct-active)] text-[var(--ct-ink)] shadow-sm' : 'text-[var(--ct-muted)] hover:text-[var(--ct-ink)]'
                  }`}
                >
                  Citation only
                </button>
              </div>
              <p className="mt-2 text-[10px] leading-relaxed text-[var(--ct-muted)]">
                {verifyMode === 'claim_support'
                  ? 'Checks whether retrieved passages support the statements linked to each citation.'
                  : 'Checks whether references can be resolved and their bibliographic details matched.'}
              </p>
            </div>

            <div className="my-6 border-t border-[var(--ct-line)]" />

            <div>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-[12px] font-semibold text-[var(--ct-ink)]">Academic source lookup</div>
                  <p className="mt-1 text-[10px] leading-relaxed text-[var(--ct-muted)]">Query Crossref, OpenAlex and Semantic Scholar.</p>
                </div>
                <button
                  type="button"
                  role="switch"
                  aria-checked={useLiveApis}
                  aria-label="Use live academic source APIs"
                  onClick={() => setUseLiveApis((value) => !value)}
                  className={`relative mt-0.5 h-5 w-9 shrink-0 rounded-full transition-colors ${useLiveApis ? 'bg-[var(--ct-accent)]' : 'bg-[var(--ct-switch-off)]'}`}
                >
                  <span className={`absolute top-0.5 h-4 w-4 rounded-full bg-white shadow-sm transition-transform ${useLiveApis ? 'translate-x-[18px]' : 'translate-x-0.5'}`} />
                </button>
              </div>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {['Crossref', 'OpenAlex', 'Semantic Scholar'].map((source) => (
                  <span key={source} className="rounded-md border border-[var(--ct-line)] bg-white px-2 py-1 text-[9px] font-medium text-[var(--ct-muted-strong)]">
                    {source}
                  </span>
                ))}
              </div>
              <p className="mt-2 text-[10px] text-[var(--ct-muted)]">{useLiveApis ? 'Live academic metadata lookup is enabled.' : 'Offline mode uses the local curated corpus where available.'}</p>
            </div>

            <div className="my-6 border-t border-[var(--ct-line)]" />

            <div>
              <div className="flex items-center justify-between gap-2">
                <div className="text-[12px] font-semibold text-[var(--ct-ink)]">Abstention threshold</div>
                <span className="font-mono text-[12px] font-semibold text-[var(--ct-accent)] tabular">{Math.round(threshold * 100)}%</span>
              </div>
              <p className="mt-1 text-[10px] leading-relaxed text-[var(--ct-muted)]">How cautious should the final classification be?</p>
              <input
                type="range"
                min={0.3}
                max={0.95}
                step={0.05}
                value={threshold}
                onChange={(e) => onThresholdChange(parseFloat(e.target.value))}
                aria-label="Abstention confidence threshold"
                className="ct-range mt-4 w-full"
                style={{ '--range-progress': `${((threshold - 0.3) / 0.65) * 100}%` } as React.CSSProperties}
              />
              <div className="mt-1 flex justify-between text-[9px] text-[var(--ct-muted)]">
                <span>More verdicts</span>
                <span>More cautious</span>
              </div>
              <div className="mt-3 flex items-start gap-2 rounded-lg bg-white/80 px-3 py-2.5 text-[10px] leading-relaxed text-[var(--ct-muted-strong)]">
                <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--ct-accent)]" />
                Scores below this threshold are shown as Unverifiable rather than forcing a verdict.
              </div>
            </div>

            <div className="mt-6 border-t border-[var(--ct-line)] pt-5">
              <div className="flex items-center gap-2 text-[10px] font-semibold text-[var(--ct-ink)]">
                <Layers3 className="h-3.5 w-3.5 text-[var(--ct-accent)]" />
                What happens next
              </div>
              <ol className="mt-3 space-y-3">
                {[
                  'Extract claims and citation links',
                  'Resolve publications and metadata',
                  'Retrieve passages from available sources',
                  'Compare claims with evidence',
                ].map((item, index) => (
                  <li key={item} className="flex items-start gap-2.5 text-[10px] leading-relaxed text-[var(--ct-muted-strong)]">
                    <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full border border-[var(--ct-line-strong)] font-mono text-[8px] text-[var(--ct-accent)]">{index + 1}</span>
                    {item}
                  </li>
                ))}
              </ol>
            </div>
          </aside>
        </div>
      </section>

      {samples.length > 0 && (
        <section className="space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <div className="flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-[var(--ct-muted)]">
                <BookOpen className="h-3.5 w-3.5" /> Try a prepared example
              </div>
              <h3 className="mt-1.5 text-[16px] font-semibold tracking-[-0.03em] text-[var(--ct-ink)]">Explore a sample verification</h3>
            </div>
            <span className="text-[10px] text-[var(--ct-muted)]">Uses the built-in demonstration corpus</span>
          </div>
          <div className="divide-y divide-[var(--ct-line)] border-y border-[var(--ct-line)]">
            {samples.map((sample, index) => (
              <div key={sample.id} className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex min-w-0 items-start gap-3">
                  <span className="mt-0.5 font-mono text-[10px] text-[var(--ct-muted)]">0{index + 1}</span>
                  <div className="min-w-0">
                    <div className="text-[12px] font-semibold text-[var(--ct-ink)]">{sample.title}</div>
                    <p className="mt-1 max-w-2xl text-[10px] leading-relaxed text-[var(--ct-muted-strong)]">{sample.description}</p>
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-4 pl-6 text-[10px] font-semibold sm:pl-0">
                  <button
                    type="button"
                    onClick={() => {
                      setInputMode('text')
                      setText(sample.text)
                      setFileError(null)
                    }}
                    className="text-[var(--ct-muted-strong)] transition-colors hover:text-[var(--ct-ink)]"
                  >
                    Load into editor
                  </button>
                  <button
                    type="button"
                    onClick={() => onRunSample(sample.id, false)}
                    className="inline-flex items-center gap-1.5 text-[var(--ct-accent)] transition-colors hover:text-[var(--ct-accent-hover)]"
                  >
                    Run demo <ArrowRight className="h-3 w-3" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      <div className="flex items-start gap-2 border-t border-[var(--ct-line)] pt-4 text-[10px] leading-relaxed text-[var(--ct-muted)]">
        <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        ClaimTrace supports researcher review; automated classifications are not a substitute for expert judgement.
      </div>
    </div>
  )
}
