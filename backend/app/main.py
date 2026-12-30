from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response

from .config import CORS_ORIGINS
from .db import (
    apply_reviewer_override,
    compute_workspace_stats,
    delete_document,
    get_db_diagnostics,
    init_db,
    list_documents,
    load_report,
)
from .pipeline.orchestrator import verify_pdf, verify_text
from .pipeline.nli import nli_runtime_info
from .pipeline.report import export_csv, export_html, export_pdf
from .samples.sample_cases import SAMPLE_CASES
from .schemas import DocumentListItem, ReviewerOverrideRequest, VerificationReport, VerifyTextRequest


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="ClaimTrace API",
    description="Evidence-grounded scientific citation verification with calibrated abstention.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "ClaimTrace",
        "version": "0.1.0",
        "storage": get_db_diagnostics(),
        "nli": nli_runtime_info(),
    }


@app.get("/api/samples")
def get_samples() -> list[dict[str, Any]]:
    return SAMPLE_CASES


@app.get("/api/v1/stats")
def get_stats_endpoint() -> dict[str, Any]:
    return compute_workspace_stats()


@app.post("/api/v1/verify", response_model=VerificationReport)
async def verify_text_endpoint(req: VerifyTextRequest) -> VerificationReport:
    return await verify_text(
        text=req.text,
        filename=req.filename,
        input_type="text",
        abstention_threshold=req.abstention_threshold,
        use_live_apis=req.use_live_apis,
        mode=req.mode,
    )


@app.post("/api/v1/verify/sample/{sample_id}", response_model=VerificationReport)
async def verify_sample_endpoint(
    sample_id: str,
    abstention_threshold: float = Query(default=0.60, ge=0.0, le=1.0),
    use_live_apis: bool = Query(default=False),
) -> VerificationReport:
    sample = next((s for s in SAMPLE_CASES if s["id"] == sample_id), None)
    if not sample:
        raise HTTPException(status_code=404, detail=f"Sample '{sample_id}' not found.")
    return await verify_text(
        text=sample["text"],
        filename=f"{sample['title']}.txt",
        input_type="sample",
        abstention_threshold=abstention_threshold,
        use_live_apis=use_live_apis,
        mode="claim_support",
    )


@app.post("/api/v1/verify/pdf", response_model=VerificationReport)
async def verify_pdf_endpoint(
    file: UploadFile = File(...),
    abstention_threshold: float = Form(default=0.60),
    use_live_apis: bool = Form(default=True),
    mode: str = Form(default="claim_support"),
) -> VerificationReport:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    data = await file.read()
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")
    if len(data) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF exceeds the 25 MB MVP upload limit.")
    try:
        return await verify_pdf(
            file_bytes=data,
            filename=file.filename,
            abstention_threshold=max(0.0, min(1.0, abstention_threshold)),
            use_live_apis=use_live_apis,
            mode=mode,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse or verify PDF: {exc}") from exc


@app.get("/api/v1/documents", response_model=list[DocumentListItem])
def list_documents_endpoint(limit: int = Query(default=25, ge=1, le=100)) -> list[dict[str, Any]]:
    return list_documents(limit=limit)


@app.get("/api/v1/documents/{document_id}", response_model=VerificationReport)
def get_document_endpoint(document_id: str) -> dict[str, Any]:
    report = load_report(document_id)
    if not report:
        raise HTTPException(status_code=404, detail="Document report not found.")
    return report


@app.delete("/api/v1/documents/{document_id}")
def delete_document_endpoint(document_id: str) -> dict[str, Any]:
    removed = delete_document(document_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Document report not found.")
    return {"deleted": True, "document_id": document_id}


@app.post("/api/v1/documents/{document_id}/claims/{claim_id}/override", response_model=VerificationReport)
def override_claim_endpoint(
    document_id: str,
    claim_id: str,
    req: ReviewerOverrideRequest,
) -> dict[str, Any]:
    updated = apply_reviewer_override(
        document_id=document_id,
        claim_id=claim_id,
        reviewer_verdict=req.reviewer_verdict.value,
        reviewer_comment=req.reviewer_comment,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Document or claim not found.")
    return updated


@app.get("/api/v1/documents/{document_id}/export/{fmt}")
def export_report_endpoint(document_id: str, fmt: str) -> Response:
    report = load_report(document_id)
    if not report:
        raise HTTPException(status_code=404, detail="Document report not found.")
    fmt_lower = fmt.lower()
    if fmt_lower == "json":
        return JSONResponse(
            content=report,
            headers={"Content-Disposition": f'attachment; filename="claimtrace_{document_id}.json"'},
        )
    if fmt_lower == "csv":
        return PlainTextResponse(
            content=export_csv(report),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="claimtrace_{document_id}.csv"'},
        )
    if fmt_lower == "html":
        return HTMLResponse(
            content=export_html(report),
            headers={"Content-Disposition": f'attachment; filename="claimtrace_{document_id}.html"'},
        )
    if fmt_lower == "pdf":
        pdf_bytes = export_pdf(report)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="claimtrace_{document_id}.pdf"'},
        )
    raise HTTPException(status_code=400, detail="Unsupported export format. Use json, csv, html, or pdf.")
