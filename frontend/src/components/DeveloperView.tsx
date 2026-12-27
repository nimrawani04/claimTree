import { ArrowRight } from 'lucide-react'

const VERIFY_CURL = `curl -X POST http://127.0.0.1:8000/api/v1/verify \\
  -H "Content-Type: application/json" \\
  -d '{
    "text": "BERT achieves 95.8% on the GLUE benchmark (Devlin et al., 2019).",
    "abstention_threshold": 0.60,
    "use_live_apis": true,
    "mode": "claim_support"
  }'`

const MCP_TOOLS = [
  ['verify_reference(title, authors, year, doi)', 'Validates bibliographic existence and metadata discrepancies across Crossref, OpenAlex, and Semantic Scholar.'],
  ['verify_claim(claim, paper_identifier)', 'Retrieves relevant passages and returns supported / partially_supported / unsupported / unverifiable with provenance.'],
  ['verify_document(document_id)', 'Runs extraction, resolution, evidence retrieval, and calibrated abstention across a document.'],
]

export function DeveloperView() {
  return (
    <div className="space-y-12 max-w-4xl">
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">POST /api/v1/verify</div>
          <a
            href="http://127.0.0.1:8000/docs"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-xs font-semibold text-[#3F584C] hover:text-[#141514]"
          >
            OpenAPI docs
            <ArrowRight className="w-3.5 h-3.5" />
          </a>
        </div>
        <pre className="bg-[#141514] text-[#F4F4F0] p-5 text-xs font-mono overflow-x-auto leading-relaxed">
          {VERIFY_CURL}
        </pre>
      </div>

      <div className="space-y-3">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Planned MCP tools</div>
        <div className="divide-y divide-[#DEDED8] border-y border-[#DEDED8]">
          {MCP_TOOLS.map(([name, desc]) => (
            <div key={name} className="py-4 space-y-1">
              <div className="font-mono text-xs font-semibold text-[#141514]">{name}</div>
              <div className="text-xs text-[#5F6460]">{desc}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-3">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Endpoints</div>
        <div className="divide-y divide-[#DEDED8] border-y border-[#DEDED8] text-xs font-mono">
          {[
            ['POST', '/api/v1/verify', 'Verify pasted text'],
            ['POST', '/api/v1/verify/pdf', 'Upload and verify PDF'],
            ['GET', '/api/v1/stats', 'Live SQLite workspace analytics'],
            ['GET', '/api/v1/documents/{id}/export/{fmt}', 'Export PDF, JSON, CSV, or HTML'],
          ].map(([method, path, desc]) => (
            <div key={path} className="py-3 grid sm:grid-cols-12 gap-2">
              <span className="sm:col-span-2 font-semibold text-[#3F584C]">{method}</span>
              <span className="sm:col-span-5 text-[#141514]">{path}</span>
              <span className="sm:col-span-5 font-sans text-[#5F6460]">{desc}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
