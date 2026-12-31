# ClaimTrace

### Evidence-Grounded Citation Verification

*Don't just verify that a citation exists. Verify that it supports the claim.*

## The Problem

Research papers, academic articles, reports, and AI-generated content increasingly contain references that appear credible but may not actually be reliable.

With the growing use of Large Language Models (LLMs), fabricated citations have become a significant concern. AI systems can generate convincing paper titles, realistic author names, publication details, and even seemingly valid references to research that does not exist.

However, **fake citations are only one part of the problem.**

Even when a cited research paper genuinely exists, it may:

- Not support the claim made by the author.
- Contain different findings from those described.
- Be taken out of context.
- Be incorrectly interpreted or exaggerated.
- Support only a portion of the claim.
- Have incorrect authors, publication years, or DOI information.

Traditional citation-checking tools primarily focus on whether a reference exists and whether its bibliographic information is correct. They generally do not establish whether the referenced research actually provides evidence for the associated claim.

This creates a gap between **citation verification and evidence verification.**

A reference can be real without making a claim true.

## The Solution

**ClaimTrace** is an AI-powered research verification platform designed to trace written claims back to their cited sources and evaluate whether those sources genuinely support them.

Rather than treating citations as simple references, ClaimTrace treats them as evidence that needs to be examined.

It combines Natural Language Processing (NLP), semantic similarity, academic metadata retrieval, and evidence-grounded claim analysis to identify fabricated references, misleading citations, and unsupported statements.

The objective is to make research more transparent, trustworthy, and verifiable.

## How It Works

### 1. Document Input

Users can submit research content through:

- PDF documents
- Plain text
- Individual claims with references
- Research excerpts

### 2. Claim Extraction

The system identifies factual statements within the submitted content and associates them with their corresponding citations.

For example:

> Low-Rank Adaptation reduces the number of trainable parameters in large language models.

ClaimTrace identifies the statement and extracts the reference intended to support it.

### 3. Citation Verification

ClaimTrace retrieves and compares bibliographic information from academic databases such as:

- Crossref
- OpenAlex
- Semantic Scholar

It checks available information, including:

- Paper title
- Author names
- Publication year
- DOI
- Publication venue
- Abstract
- Source availability

This helps identify potentially fabricated, incomplete, or incorrectly attributed references.

### 4. Evidence Retrieval

Once the referenced paper is identified, ClaimTrace retrieves available research content and identifies passages relevant to the associated claim.

Depending on accessibility, evidence may come from:

- Abstracts
- Open-access full texts
- Relevant sections
- Research findings
- Reported experimental results

### 5. Claim–Evidence Analysis

The extracted claim is compared with the retrieved evidence to determine whether the cited research supports the author's statement.

The system considers:

- Semantic similarity
- Contextual relevance
- Factual consistency
- Numerical agreement
- Contradictory information
- Overgeneralization

### 6. Verification Classification

Each claim is assigned an evidence-based classification.

| Status | Meaning |
|---|---|
| **Supported** | The retrieved evidence directly supports the claim. |
| **Partially Supported** | The evidence supports only part of the claim or requires additional context. |
| **Unsupported** | The cited evidence does not substantiate the claim or contradicts it. |
| **Unverifiable** | Sufficient evidence is unavailable to reach a reliable conclusion. |

### 7. Explainable Verification Report

Instead of providing only a binary result, ClaimTrace generates an interpretable verification report containing:

- Original claim
- Associated citation
- Citation verification status
- Retrieved evidence
- Evidence source
- Claim classification
- Confidence score
- Explanation of the decision
- Potential discrepancies

## Example

**Submitted claim:**

> BERT achieved 99.8% accuracy on the MultiNLI benchmark.

**Cited paper:**

BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding.

**ClaimTrace analysis:**

| Parameter | Result |
|---|---|
| Citation exists | Yes |
| Citation relevance | Relevant |
| Claim status | Unsupported |
| Evidence | The paper reports a MultiNLI accuracy substantially lower than 99.8%. |
| Discrepancy | Incorrect numerical claim |

**Explanation:** The cited paper is genuine and relevant to the benchmark. However, the reported experimental results do not support the accuracy stated in the submitted claim.

This demonstrates why verifying the existence of a citation alone is insufficient.

## Key Features

- **Fake citation detection** — Identify potentially fabricated academic references.
- **Bibliographic verification** — Validate available citation metadata.
- **Automated claim extraction** — Identify factual statements associated with references.
- **Evidence-grounded analysis** — Compare claims against retrieved research evidence.
- **Semantic verification** — Evaluate contextual meaning rather than relying solely on keyword matching.
- **Numerical discrepancy detection** — Identify mismatched statistics and experimental results.
- **Partial-support detection** — Recognize claims that exaggerate or generalize research findings.
- **Explainable results** — Provide evidence-backed reasoning for classifications.
- **Confidence scoring** — Indicate the system's confidence in its assessment.
- **Document-level reporting** — Summarize verification results across submitted content (PDF, JSON, CSV, HTML).

## What Makes ClaimTrace Different?

Traditional citation verification asks:

> Does this research paper exist?

ClaimTrace goes further:

> Does this research paper actually support what the author claims?

| Capability | Traditional citation checking | ClaimTrace |
|---|---|---|
| Citation existence verification | Yes | Yes |
| Metadata validation | Yes | Yes |
| Fabricated reference detection | Yes | Yes |
| Claim extraction | Generally no | Yes |
| Evidence retrieval | Limited | Yes |
| Claim–evidence comparison | Generally no | Yes |
| Misinterpretation detection | Generally no | Intended capability |
| Explainable classifications | Limited | Yes |

## Intended Applications

- Academic research
- Research paper reviewing
- AI-generated content verification
- Literature review validation
- Scientific writing
- Journalism and fact-checking
- Educational institutions
- Research integrity assessment
- LLM hallucination evaluation

## Future Scope

- Browser extension for real-time citation verification.
- Integration with AI writing assistants.
- Batch verification of multiple research documents.
- Research integrity dashboards.
- Citation relationship visualization.
- Multilingual claim verification.
- REST API for external applications.
- MCP integration for AI agents.
- Benchmark datasets for claim–citation verification.
- Advanced contradiction and hallucination detection.

## Limitations

- Full-text evidence may not be accessible for every paper.
- A genuine citation cannot be classified as fabricated merely because it cannot be retrieved.
- Confidence scores represent model estimates, not guaranteed probabilities of correctness.
- Semantic similarity alone does not establish factual support.
- Automated verification should assist researchers rather than replace expert judgment.

## Vision

ClaimTrace aims to bridge the gap between information generation and evidence-backed knowledge.

As AI makes generating information increasingly easy, verifying that information becomes equally important.

**ClaimTrace is built around a simple principle: every claim deserves traceable evidence.**

---

## Local NLI Development Evaluation

ClaimTrace includes a small, hand-authored NLI development set and a local evaluation command. It is intended to make model changes measurable and to expose obvious class-confusion patterns during development.

Install the optional dependencies and enable the model as described below, then run from the `backend` directory:

```powershell
python -m app.evaluation
```

To save a machine-readable report:

```powershell
python -m app.evaluation --output evaluation/reports/latest.json
```

The report includes accuracy, per-class precision/recall/F1, macro averages, a confusion matrix, and each example's predicted label and scores.

**Important:** the included fixtures are a small development aid, not an independently annotated or held-out scientific benchmark. This command evaluates three-way NLI on supplied evidence/claim pairs only; it does not evaluate citation resolution, retrieval quality, structured safeguards, or end-to-end ClaimTrace verdicts. Do not use its scores as research-grade performance claims. A larger expert-annotated benchmark is still required.

## Frontend redesign direction

The planned redesign is documented in [docs/FRONTEND_DESIGN_DIRECTION.md](docs/FRONTEND_DESIGN_DIRECTION.md). The goal is a modern evidence-review workspace built around split panes, an evidence canvas, a contextual inspector, timelines and compact ledgers—not a grid of generic cards.

## Quick Start (Local MVP)

### 1. Backend (FastAPI + SQLite)

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI docs: http://127.0.0.1:8000/docs

### Optional: Enable the DeBERTa NLI model

The default installation stays lightweight and uses ClaimTrace's structured heuristic fallback. To enable the real Natural Language Inference cross-encoder, install the optional ML dependencies from the `backend` directory:

```powershell
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-nli.txt
$env:CLAIMTRACE_NLI_ENABLED = "true"
$env:CLAIMTRACE_NLI_DEVICE = "cpu"
python -m uvicorn app.main:app --reload --port 8000
```

The first eligible verification downloads [`cross-encoder/nli-deberta-v3-small`](https://huggingface.co/cross-encoder/nli-deberta-v3-small) from Hugging Face and caches it locally. The model card documents the three output classes and the SNLI/MultiNLI training data. Check `http://127.0.0.1:8000/api/health` and inspect the `nli.enabled`, `nli.loaded`, and `nli.load_error` fields.

Useful configuration:
- `CLAIMTRACE_NLI_ENABLED`: enable or disable model inference (default: `false`).
- `CLAIMTRACE_NLI_MODEL`: model identifier (default: `cross-encoder/nli-deberta-v3-small`).
- `CLAIMTRACE_NLI_DEVICE`: `cpu`, `cuda`, `mps`, or `auto` (default: `cpu`).
- `CLAIMTRACE_NLI_MAX_LENGTH`: maximum token length for each passage/claim pair (default: `384`).

The model is trained on general-domain SNLI and MultiNLI, not specifically on scientific citation claims. Its scores are not calibrated probabilities and should be evaluated on a labeled ClaimTrace benchmark before being used for research conclusions. If model loading or inference fails, ClaimTrace records the fallback method and uses the structured heuristic verifier rather than treating the claim as verified.

### 2. Frontend (React + TypeScript + Vite + Tailwind)

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173

### 3. Run Tests

```powershell
cd backend
python -m pytest -v
```

---

**ClaimTrace — Trace the claim. Trust the evidence.**
