import { ArrowRight } from 'lucide-react'

interface AboutViewProps {
  onStartVerify: () => void
}

const STEPS = [
  ['01', 'Document Input', 'Submit PDF documents, plain text, individual claims with references, or research excerpts.'],
  ['02', 'Claim Extraction', 'Identifies factual statements and associates each with its corresponding citation.'],
  ['03', 'Citation Verification', 'Queries Crossref, OpenAlex, and Semantic Scholar to check title, authors, year, DOI, venue, and abstract.'],
  ['04', 'Evidence Retrieval', 'Retrieves accessible abstracts, open-access full texts, relevant sections, and experimental results.'],
  ['05', 'Claim–Evidence Analysis', 'Evaluates semantic similarity, contextual relevance, numerical agreement, contradictions, and overgeneralization.'],
  ['06', 'Verification Classification', 'Assigns Supported, Partially Supported, Unsupported, or Unverifiable based on retrieved evidence.'],
  ['07', 'Explainable Report', 'Outputs claims, citations, evidence passages, confidence scores, explanations, and discrepancies.'],
]

const COMPARISON_ROWS = [
  ['Citation existence verification', 'Yes', 'Yes'],
  ['Metadata validation', 'Yes', 'Yes'],
  ['Fabricated reference detection', 'Yes', 'Yes'],
  ['Claim extraction', 'Generally no', 'Yes'],
  ['Evidence retrieval', 'Limited', 'Yes'],
  ['Claim–evidence comparison', 'Generally no', 'Yes'],
  ['Misinterpretation detection', 'Generally no', 'Intended capability'],
  ['Explainable classifications', 'Limited', 'Yes'],
]

export function AboutView({ onStartVerify }: AboutViewProps) {
  return (
    <div className="max-w-4xl space-y-12">
      <section className="space-y-4 hairline-b pb-10">
        <p className="text-xl sm:text-2xl font-bold text-[#141514] leading-snug">
          Do not just verify that a citation exists. Verify that it supports the claim.
        </p>
        <p className="text-sm text-[#4F5450] leading-relaxed">
          A reference can be real without making a claim true. ClaimTrace traces written statements back to their cited
          research sources and evaluates whether the accessible evidence actually supports them.
        </p>
        <button
          type="button"
          onClick={onStartVerify}
          className="inline-flex items-center gap-2 px-5 py-2.5 bg-[#141514] text-[#F4F4F0] text-xs font-semibold hover:bg-[#3F584C] transition-colors"
        >
          Start verifying
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </section>

      <section className="grid md:grid-cols-2 gap-10 hairline-b pb-10">
        <div className="space-y-2.5">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">The problem</div>
          <p className="text-sm text-[#3F4340] leading-relaxed">
            LLMs can fabricate convincing titles, authors, and venues. Even when a cited paper exists, it may contradict
            the claim, be taken out of context, overgeneralize findings, or contain mismatched metadata.
          </p>
        </div>
        <div className="space-y-2.5">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">The solution</div>
          <p className="text-sm text-[#3F4340] leading-relaxed">
            ClaimTrace combines NLP, semantic retrieval, academic metadata lookup, and evidence-grounded analysis to
            close the gap between citation verification and evidence verification.
          </p>
        </div>
      </section>

      <section className="space-y-3">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">How it works</div>
        <div className="divide-y divide-[#DEDED8] border-y border-[#DEDED8]">
          {STEPS.map(([num, title, desc]) => (
            <div key={num} className="py-4 grid sm:grid-cols-12 gap-2 text-xs">
              <span className="sm:col-span-1 font-mono text-[#7A7E7B]">{num}</span>
              <span className="sm:col-span-3 font-bold text-[#141514]">{title}</span>
              <span className="sm:col-span-8 text-[#5F6460] leading-relaxed">{desc}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-3">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Example</div>
        <blockquote className="border-l-2 border-[#3F584C] pl-4 text-sm font-semibold text-[#141514]">
          “BERT achieved 99.8% accuracy on the MultiNLI benchmark.”
        </blockquote>
        <p className="text-xs text-[#5F6460] leading-relaxed">
          The cited paper exists and is relevant to the benchmark, yet its reported MultiNLI accuracy is substantially
          lower than 99.8%. ClaimTrace classifies the claim as <strong className="text-[#8E3227]">Unsupported</strong> due
          to the numerical discrepancy.
        </p>
      </section>

      <section className="space-y-3">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">
          Traditional citation checking vs. ClaimTrace
        </div>
        <table className="w-full text-xs">
          <thead>
            <tr className="text-left text-[11px] font-semibold uppercase tracking-wider text-[#7A7E7B] hairline-b">
              <th className="py-2 pr-4">Capability</th>
              <th className="py-2 pr-4">Traditional</th>
              <th className="py-2">ClaimTrace</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#DEDED8]">
            {COMPARISON_ROWS.map(([cap, trad, ct]) => (
              <tr key={cap}>
                <td className="py-2.5 pr-4 font-semibold text-[#141514]">{cap}</td>
                <td className="py-2.5 pr-4 text-[#6F7470]">{trad}</td>
                <td className="py-2.5 font-semibold text-[#2F463B]">{ct}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="hairline-t pt-8 space-y-2">
        <div className="text-[11px] font-semibold uppercase tracking-wider text-[#6F7470]">Limitations</div>
        <ul className="space-y-1 text-xs text-[#5F6460] list-disc list-inside">
          <li>Full-text evidence may not be accessible for every paper.</li>
          <li>A genuine citation is not classified as fabricated solely because it cannot be retrieved.</li>
          <li>Confidence scores represent model estimates, not guaranteed probabilities.</li>
          <li>Automated verification assists researchers rather than replacing expert judgment.</li>
        </ul>
      </section>
    </div>
  )
}
