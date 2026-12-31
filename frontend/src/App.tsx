import { useEffect, useState } from 'react'
import {
  deleteDocument,
  fetchDocument,
  fetchDocuments,
  fetchSamples,
  fetchWorkspaceStats,
  overrideClaimVerdict,
  verifyPdf,
  verifySample,
  verifyText,
} from './api'
import type { DocumentListItem, SampleCase, SupportVerdict, VerificationReport, VerifiedClaim, WorkspaceStats } from './types'
import { Sidebar, TopHeader, type NavTab } from './components/Navbar'
import { LandingInput } from './components/LandingInput'
import { AnalysisProgress } from './components/AnalysisProgress'
import { ResultsDashboard } from './components/ResultsDashboard'
import { ClaimDetail } from './components/ClaimDetail'
import { BenchmarkView } from './components/BenchmarkView'
import { DeveloperView } from './components/DeveloperView'
import { HistoryView } from './components/HistoryView'
import { AboutView } from './components/AboutView'

export default function App() {
  const [tab, setTab] = useState<NavTab>('verify')
  const [samples, setSamples] = useState<SampleCase[]>([])
  const [history, setHistory] = useState<DocumentListItem[]>([])
  const [stats, setStats] = useState<WorkspaceStats | null>(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [report, setReport] = useState<VerificationReport | null>(null)
  const [selectedClaim, setSelectedClaim] = useState<VerifiedClaim | null>(null)
  const [threshold, setThreshold] = useState(0.6)
  const [loadingLabel, setLoadingLabel] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetchSamples().then(setSamples).catch(() => {})
    fetchDocuments().then(setHistory).catch(() => {})
    fetchWorkspaceStats().then(setStats).catch(() => {})
  }, [])

  const refreshHistory = () => {
    fetchDocuments().then(setHistory).catch(() => {})
    fetchWorkspaceStats().then(setStats).catch(() => {})
  }

  const handleVerifyText = async (text: string, useLiveApis: boolean, mode: 'claim_support' | 'existence_only') => {
    setError(null)
    setLoadingLabel('Analyzing pasted text')
    try {
      const r = await verifyText({ text, filename: 'Pasted Text', abstention_threshold: threshold, use_live_apis: useLiveApis, mode })
      setReport(r)
      setSelectedClaim(null)
      setTab('results')
      refreshHistory()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Verification failed.')
    } finally {
      setLoadingLabel(null)
    }
  }

  const handleVerifyPdf = async (file: File, useLiveApis: boolean, mode: 'claim_support' | 'existence_only') => {
    setError(null)
    setLoadingLabel(`Parsing & verifying ${file.name}`)
    try {
      const r = await verifyPdf(file, threshold, useLiveApis, mode)
      setReport(r)
      setSelectedClaim(null)
      setTab('results')
      refreshHistory()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'PDF verification failed.')
    } finally {
      setLoadingLabel(null)
    }
  }

  const handleDeleteHistory = async (documentId: string) => {
    await deleteDocument(documentId)
    if (report?.document_id === documentId) {
      setReport(null)
      setSelectedClaim(null)
    }
    refreshHistory()
  }

  const handleRunSample = async (sampleId: string, useLiveApis: boolean) => {
    setError(null)
    setLoadingLabel('Running sample verification workflow')
    try {
      const r = await verifySample(sampleId, threshold, useLiveApis)
      setReport(r)
      setSelectedClaim(null)
      setTab('results')
      refreshHistory()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Sample verification failed.')
    } finally {
      setLoadingLabel(null)
    }
  }

  const handleOpenHistory = async (documentId: string) => {
    setError(null)
    setLoadingLabel('Loading report')
    try {
      const r = await fetchDocument(documentId)
      setReport(r)
      setThreshold(r.abstention_threshold)
      setSelectedClaim(null)
      setTab('results')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load document.')
    } finally {
      setLoadingLabel(null)
    }
  }

  const handleOverride = async (claimId: string, verdict: SupportVerdict, comment: string) => {
    if (!report) return
    const updated = await overrideClaimVerdict(report.document_id, claimId, verdict, comment)
    setReport(updated)
    const updatedClaim = updated.claims.find((c) => c.claim_id === claimId) || null
    setSelectedClaim(updatedClaim)
    refreshHistory()
  }

  const effectiveVerdict = (claim: VerifiedClaim): SupportVerdict => {
    if (claim.raw_verdict === 'unverifiable') return 'unverifiable'
    if (claim.verdict_confidence < threshold) return 'unverifiable'
    return claim.raw_verdict
  }

  const headerCopy: Record<NavTab, { title: string; subtitle: string }> = {
    verify: {
      title: 'ClaimTrace',
      subtitle: 'Don’t just verify that a citation exists — verify that it supports the claim.',
    },
    results: {
      title: report ? report.filename : 'Verification Results',
      subtitle: 'Explore claim support, retrieved evidence passages, and reference integrity.',
    },
    history: {
      title: 'Verification History',
      subtitle: 'Previously analyzed documents saved in your local workspace.',
    },
    benchmark: {
      title: 'Benchmark & Evaluation',
      subtitle: 'Risk–coverage trade-offs and planned architecture comparisons.',
    },
    developer: {
      title: 'API & MCP Gate',
      subtitle: 'Integrate ClaimTrace into autonomous AI workflows and research tools.',
    },
    about: {
      title: 'About ClaimTrace',
      subtitle: 'Evidence-grounded citation verification — trace the claim, trust the evidence.',
    },
  }

  const currentHeader = selectedClaim
    ? { title: `Claim ${selectedClaim.claim_id}`, subtitle: 'Side-by-side evidence provenance, attributes, and reviewer override.' }
    : headerCopy[tab]

  return (
    <div className="min-h-screen flex bg-[var(--ct-bg)] text-[var(--ct-ink)]">
      <Sidebar
        activeTab={tab}
        hasReport={!!report}
        onTabChange={(next) => {
          setSelectedClaim(null)
          setTab(next)
          if (next === 'history' || next === 'benchmark' || next === 'verify') refreshHistory()
        }}
      />

      <div className="flex min-h-screen min-w-0 flex-1 flex-col"><div className="mx-auto flex min-h-screen w-full max-w-[1600px] flex-1 flex-col px-5 sm:px-8 xl:px-12">
        <TopHeader
          activeTab={tab}
          hasReport={!!report}
          title={currentHeader.title}
          subtitle={currentHeader.subtitle}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          onTabChange={(next) => {
            setSelectedClaim(null)
            setTab(next)
            if (next === 'history' || next === 'benchmark' || next === 'verify') refreshHistory()
          }}
        />

        <main className="min-w-0 flex-1 py-7 sm:py-9">
          {loadingLabel ? (
            <AnalysisProgress label={loadingLabel} />
          ) : tab === 'verify' ? (
            <LandingInput
              samples={samples}
              stats={stats}
              threshold={threshold}
              onThresholdChange={setThreshold}
              onVerifyText={handleVerifyText}
              onVerifyPdf={handleVerifyPdf}
              onRunSample={handleRunSample}
              onOpenHistory={() => {
                refreshHistory()
                setTab('history')
              }}
              error={error}
            />
          ) : tab === 'results' && report ? (
            selectedClaim ? (
              <ClaimDetail
                claim={selectedClaim}
                references={report.references}
                effectiveVerdict={effectiveVerdict(selectedClaim)}
                threshold={threshold}
                onBack={() => setSelectedClaim(null)}
                onOverride={handleOverride}
              />
            ) : (
              <ResultsDashboard
                report={report}
                threshold={threshold}
                searchQuery={searchQuery}
                onClearSearch={() => setSearchQuery('')}
                onThresholdChange={setThreshold}
                onSelectClaim={setSelectedClaim}
              />
            )
          ) : tab === 'history' ? (
            <HistoryView items={history} onOpen={handleOpenHistory} onDelete={handleDeleteHistory} />
          ) : tab === 'benchmark' ? (
            <BenchmarkView stats={stats} onStartVerify={() => setTab('verify')} />
          ) : tab === 'about' ? (
            <AboutView onStartVerify={() => setTab('verify')} />
          ) : (
            <DeveloperView />
          )}
        </main>

        <footer className="flex flex-col gap-2 border-t border-[var(--ct-line)] py-5 text-[10px] text-[var(--ct-muted)] sm:flex-row sm:items-center sm:justify-between">
          <span>
            <strong className="font-semibold text-[var(--ct-ink)]">ClaimTrace</strong> · Evidence-grounded citation verification
          </span>
          <span>Trace the claim. Trust the evidence.</span>
        </footer>
      </div></div>
    </div>
  )
}
