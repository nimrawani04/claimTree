import type { DocumentListItem, SampleCase, SupportVerdict, VerificationReport, WorkspaceStats } from './types'

const API_BASE = import.meta.env.VITE_API_URL || ''

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const err = await res.json()
      if (err?.detail) msg = String(err.detail)
    } catch {
      // ignore
    }
    throw new Error(msg)
  }
  return res.json() as Promise<T>
}

export async function fetchSamples(): Promise<SampleCase[]> {
  const res = await fetch(`${API_BASE}/api/samples`)
  return handleJson<SampleCase[]>(res)
}

export async function fetchDocuments(): Promise<DocumentListItem[]> {
  const res = await fetch(`${API_BASE}/api/v1/documents`)
  return handleJson<DocumentListItem[]>(res)
}

export async function fetchWorkspaceStats(): Promise<WorkspaceStats> {
  const res = await fetch(`${API_BASE}/api/v1/stats`)
  return handleJson<WorkspaceStats>(res)
}

export async function fetchDocument(documentId: string): Promise<VerificationReport> {
  const res = await fetch(`${API_BASE}/api/v1/documents/${encodeURIComponent(documentId)}`)
  return handleJson<VerificationReport>(res)
}

export async function deleteDocument(documentId: string): Promise<{ deleted: boolean; document_id: string }> {
  const res = await fetch(`${API_BASE}/api/v1/documents/${encodeURIComponent(documentId)}`, {
    method: 'DELETE',
  })
  return handleJson<{ deleted: boolean; document_id: string }>(res)
}

export async function verifyText(payload: {
  text: string
  filename?: string
  abstention_threshold: number
  use_live_apis: boolean
  mode?: 'existence_only' | 'claim_support'
}): Promise<VerificationReport> {
  const res = await fetch(`${API_BASE}/api/v1/verify`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  return handleJson<VerificationReport>(res)
}

export async function verifySample(
  sampleId: string,
  abstentionThreshold = 0.6,
  useLiveApis = false,
): Promise<VerificationReport> {
  const params = new URLSearchParams({
    abstention_threshold: String(abstentionThreshold),
    use_live_apis: String(useLiveApis),
  })
  const res = await fetch(`${API_BASE}/api/v1/verify/sample/${encodeURIComponent(sampleId)}?${params.toString()}`, {
    method: 'POST',
  })
  return handleJson<VerificationReport>(res)
}

export async function verifyPdf(
  file: File,
  abstentionThreshold = 0.6,
  useLiveApis = true,
  mode: 'existence_only' | 'claim_support' = 'claim_support',
): Promise<VerificationReport> {
  const fd = new FormData()
  fd.append('file', file)
  fd.append('abstention_threshold', String(abstentionThreshold))
  fd.append('use_live_apis', String(useLiveApis))
  fd.append('mode', mode)
  const res = await fetch(`${API_BASE}/api/v1/verify/pdf`, {
    method: 'POST',
    body: fd,
  })
  return handleJson<VerificationReport>(res)
}

export async function overrideClaimVerdict(
  documentId: string,
  claimId: string,
  reviewerVerdict: SupportVerdict,
  reviewerComment: string,
): Promise<VerificationReport> {
  const res = await fetch(
    `${API_BASE}/api/v1/documents/${encodeURIComponent(documentId)}/claims/${encodeURIComponent(claimId)}/override`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        reviewer_verdict: reviewerVerdict,
        reviewer_comment: reviewerComment,
      }),
    },
  )
  return handleJson<VerificationReport>(res)
}

export function getExportUrl(documentId: string, fmt: 'pdf' | 'json' | 'csv' | 'html'): string {
  return `${API_BASE}/api/v1/documents/${encodeURIComponent(documentId)}/export/${fmt}`
}
