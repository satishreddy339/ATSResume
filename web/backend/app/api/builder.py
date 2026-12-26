"""Resume generation, template listing, validation report, and safe download endpoints."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.api.deps import verify_access
from app.config import get_settings
from app.db import get_db
from app.models.schemas import (
    DocumentValidationReport,
    JobDescriptionAnalysis,
    ParsedResumeDocument,
    ResumeFormatStyle,
    TemplateId,
)
from app.resume_builder.orchestrator import build_and_validate_resume
from app.resume_builder.templates import list_templates
from app.security.file_validator import FileValidationError, safe_resolve_within

router = APIRouter(prefix="/api/builder", tags=["Resume Builder & Export"], dependencies=[Depends(verify_access)])


class BuildRequest(BaseModel):
    resume_id: str
    master_resume_id: str | None = None
    job_id: str | None = None
    template_id: TemplateId = TemplateId.MINIMAL_ATS
    format_style: ResumeFormatStyle = ResumeFormatStyle.CHRONOLOGICAL


@router.get("/templates")
async def get_templates():
    return list_templates()


@router.post("/generate", response_model=DocumentValidationReport)
async def generate_resume(req: BuildRequest):
    db = get_db()
    target_row = db.get_resume(req.resume_id)
    if not target_row:
        raise HTTPException(status_code=404, detail="Resume not found.")
    target_doc = ParsedResumeDocument.model_validate(target_row)

    master_id = req.master_resume_id or target_doc.parent_resume_id or target_doc.id
    master_row = db.get_resume(master_id) or target_row
    master_doc = ParsedResumeDocument.model_validate(master_row)

    jd = None
    if req.job_id:
        j_row = db.get_job(req.job_id)
        if j_row:
            jd = JobDescriptionAnalysis.model_validate(j_row)

    return build_and_validate_resume(
        master_doc=master_doc,
        target_doc=target_doc,
        template_id=req.template_id,
        format_style=req.format_style,
        jd=jd,
    )


@router.get("/exports")
async def list_exports(resume_id: str | None = None):
    return get_db().list_exports(resume_id)


@router.get("/exports/{export_id}")
async def get_export(export_id: str):
    row = get_db().get_export(export_id)
    if not row:
        raise HTTPException(status_code=404, detail="Export not found.")
    return row


@router.get("/exports/{export_id}/download/{fmt}")
async def download_export(export_id: str, fmt: str):
    if fmt not in {"docx", "pdf", "txt"}:
        raise HTTPException(status_code=400, detail="Format must be docx, pdf, or txt.")
    row = get_db().get_export(export_id)
    if not row:
        raise HTTPException(status_code=404, detail="Export not found.")
    raw_path = row.get(f"{fmt}_path")
    if not raw_path:
        raise HTTPException(status_code=404, detail="Requested file format not available.")

    try:
        resolved = safe_resolve_within(get_settings().exports_dir, Path(raw_path))
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not resolved.exists():
        raise HTTPException(status_code=404, detail="File has expired or been deleted.")

    media = {
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pdf": "application/pdf",
        "txt": "text/plain; charset=utf-8",
    }[fmt]
    return FileResponse(
        path=str(resolved),
        media_type=media,
        filename=f"ATS_Resume_{export_id[:8]}.{fmt}",
    )
