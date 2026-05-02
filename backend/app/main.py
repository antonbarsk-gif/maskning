from __future__ import annotations

import asyncio
import threading
from pathlib import Path

from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.anonymization.text_preview import build_text_preview
from app.audit.audit_service import AuditService
from app.config import APP_TOKEN, DISCLAIMER
from app.document_service import DocumentService
from app.models import ExportResult, Finding, FindingUpdate, ManualFindingCreate
from app.redaction.pdf_redactor import PdfRedactor
from app.redaction.verification import verify_removed
from app.storage.file_store import FileStore

app = FastAPI(title="Lokal maskeringstjänst", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

store = FileStore()
audit = AuditService()
audit.init_db()
documents = DocumentService(store)
redactor = PdfRedactor()


def require_local_token(x_local_token: str | None = Header(default=None), local_token: str | None = Query(default=None)) -> None:
    if (x_local_token or local_token) != APP_TOKEN:
        raise HTTPException(status_code=401, detail="Lokal åtkomsttoken saknas eller är fel.")


@app.get("/api/health")
def health():
    return {"ok": True, "disclaimer": DISCLAIMER}


async def run_deep_analysis_job(document_id: str) -> None:
    try:
        meta = await documents.run_deep_analysis(document_id)
        audit.log(document_id, "DEEP_ANALYSIS_COMPLETED", {"status": meta.get("status"), "warnings": meta.get("warnings", [])})
    except Exception as exc:
        meta = store.read_json(document_id, "meta.json", {})
        meta["status"] = "FAST_READY"
        warnings = list(meta.get("warnings", []))
        warnings.append(f"Fördjupad analys misslyckades: {type(exc).__name__}.")
        meta["warnings"] = list(dict.fromkeys(warnings))
        store.write_json(document_id, "meta.json", meta)
        audit.log(document_id, "DEEP_ANALYSIS_FAILED", {"error_type": type(exc).__name__})


def start_deep_analysis_thread(document_id: str) -> None:
    thread = threading.Thread(target=lambda: asyncio.run(run_deep_analysis_job(document_id)), daemon=True)
    thread.start()


@app.post("/api/documents", dependencies=[Depends(require_local_token)])
async def upload_document(file: UploadFile = File(...)):
    try:
        content = await file.read()
        summary = await documents.ingest(file.filename or "document.pdf", content)
        audit.log(summary.id, "DOCUMENT_UPLOADED", {"filename": summary.filename, "pages": summary.pages})
        audit.log(summary.id, "FAST_ANALYSIS_COMPLETED", {"warnings": summary.warnings})
        start_deep_analysis_thread(summary.id)
        return summary
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/documents/{document_id}", dependencies=[Depends(require_local_token)])
def get_document(document_id: str):
    return documents.summary(document_id)


@app.get("/api/documents/{document_id}/pages", dependencies=[Depends(require_local_token)])
def get_pages(document_id: str):
    return store.read_json(document_id, "pages.json", [])


@app.get("/api/documents/{document_id}/pages/{page}/image", dependencies=[Depends(require_local_token)])
def get_page_image(document_id: str, page: int):
    image = store.path(document_id) / "pages" / f"{page}.png"
    if not image.exists():
        raise HTTPException(status_code=404, detail="Sidan saknas.")
    return FileResponse(image)


@app.get("/api/documents/{document_id}/findings", dependencies=[Depends(require_local_token)])
def get_findings(document_id: str):
    return store.read_json(document_id, "findings.json", [])


@app.patch("/api/documents/{document_id}/findings/{finding_id}", dependencies=[Depends(require_local_token)])
def update_finding(document_id: str, finding_id: str, update: FindingUpdate):
    findings = [Finding.model_validate(f) for f in store.read_json(document_id, "findings.json", [])]
    for finding in findings:
        if finding.id == finding_id:
            before = finding.model_dump(mode="json")
            if update.status is not None:
                finding.status = update.status
            if update.category is not None:
                finding.category = update.category
            if update.reason is not None:
                finding.reason = update.reason
            audit.log(document_id, "FINDING_UPDATED", {"finding_id": finding_id, "before": before, "after": finding.model_dump(mode="json")})
            store.write_json(document_id, "findings.json", [f.model_dump(mode="json") for f in findings])
            return finding
    raise HTTPException(status_code=404, detail="Träffen saknas.")


@app.post("/api/documents/{document_id}/findings/manual", dependencies=[Depends(require_local_token)])
def create_manual_finding(document_id: str, body: ManualFindingCreate):
    import uuid

    findings = [Finding.model_validate(f) for f in store.read_json(document_id, "findings.json", [])]
    finding = Finding(
        id=str(uuid.uuid4()),
        document_id=document_id,
        page=body.page,
        text="",
        category=body.category,
        sensitivity=body.sensitivity,
        confidence=1.0,
        reason=body.reason,
        recommended_action="MASK",
        source="manual",
        status="MANUAL",
        rects=[body.rect],
    )
    findings.append(finding)
    store.write_json(document_id, "findings.json", [f.model_dump(mode="json") for f in findings])
    audit.log(document_id, "MANUAL_REDACTION_ADDED", {"finding_id": finding.id, "page": body.page, "category": body.category})
    return finding


@app.post("/api/documents/{document_id}/export", response_model=ExportResult, dependencies=[Depends(require_local_token)])
def export_document(document_id: str):
    findings = [Finding.model_validate(f) for f in store.read_json(document_id, "findings.json", [])]
    approved = [f for f in findings if f.status in {"APPROVED", "MANUAL"} and f.rects]
    if not approved:
        raise HTTPException(status_code=400, detail="Det finns inga godkända maskeringar med position.")
    doc_dir = store.path(document_id)
    output = doc_dir / "exports" / "redacted.pdf"
    redactor.redact(doc_dir / "work.pdf", output, approved)
    ok, remaining = verify_removed(output, approved)
    audit.log(document_id, "PDF_EXPORTED", {"approved_redactions": len(approved), "verification_passed": ok, "remaining_terms_count": len(remaining)})
    return ExportResult(export_path=str(output), verification_passed=ok, removed_terms_checked=len([f for f in approved if f.text]), remaining_terms=remaining, audit_events=len(audit.list_for_document(document_id)))


@app.get("/api/documents/{document_id}/export", dependencies=[Depends(require_local_token)])
def download_export(document_id: str):
    output = store.path(document_id) / "exports" / "redacted.pdf"
    if not output.exists():
        raise HTTPException(status_code=404, detail="Export saknas.")
    return FileResponse(output, filename="maskerad.pdf", media_type="application/pdf")


@app.get("/api/documents/{document_id}/audit", dependencies=[Depends(require_local_token)])
def get_audit(document_id: str):
    return audit.list_for_document(document_id)


@app.get("/api/documents/{document_id}/text-preview", dependencies=[Depends(require_local_token)])
def get_text_preview(document_id: str, strategy: str = Query(default="redact"), scope: str = Query(default="all")):
    if strategy not in {"redact", "annotate", "hash"}:
        raise HTTPException(status_code=400, detail="Ogiltig strategi. Använd redact, annotate eller hash.")
    pages = store.read_json(document_id, "pages.json", [])
    findings = [Finding.model_validate(f) for f in store.read_json(document_id, "findings.json", [])]
    if scope == "approved":
        findings = [f for f in findings if f.status in {"APPROVED", "MANUAL"}]
    else:
        findings = [f for f in findings if f.status != "REJECTED"]
    return {
        "strategy": strategy,
        "scope": scope,
        "pages": [
            {
                "page": page["page"],
                "text": build_text_preview(page["text"], [f for f in findings if f.page == page["page"]], strategy=strategy, salt=document_id),
            }
            for page in pages
        ],
    }
