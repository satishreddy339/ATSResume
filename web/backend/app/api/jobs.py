"""Job Description upload, paste, analysis, and management endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.api.deps import verify_access
from app.ats_engine.jd_analyzer import analyze_job_description
from app.config import get_settings
from app.db import get_db
from app.models.schemas import JobDescriptionAnalysis
from app.parsers.factory import parse_document_bytes
from app.security.file_validator import ALLOWED_JD_EXTENSIONS, FileValidationError, validate_file_upload

router = APIRouter(prefix="/api/jobs", tags=["Job Descriptions"], dependencies=[Depends(verify_access)])


class PasteJobRequest(BaseModel):
    text: str
    title: str = ""
    company: str = ""


@router.post("/paste", response_model=JobDescriptionAnalysis)
async def paste_job(req: PasteJobRequest):
    if not req.text or len(req.text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Please provide a valid job description.")
    jd = analyze_job_description(req.text.strip(), title=req.title.strip(), company=req.company.strip())
    get_db().save_job(jd.model_dump())
    return jd


@router.post("/upload", response_model=JobDescriptionAnalysis)
async def upload_job(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    company: str = Form(default=""),
):
    content = await file.read()
    try:
        clean_name, ext = validate_file_upload(
            file.filename or "jd.txt",
            content,
            get_settings().max_upload_bytes,
            allowed_exts=ALLOWED_JD_EXTENSIONS,
        )
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    parsed = parse_document_bytes(content, clean_name, ext)
    if len(parsed.text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Could not extract enough text from job description document.")
    jd = analyze_job_description(parsed.text, title=title.strip(), company=company.strip())
    get_db().save_job(jd.model_dump())
    return jd


@router.get("", response_model=list[JobDescriptionAnalysis])
async def list_jobs():
    return [JobDescriptionAnalysis.model_validate(j) for j in get_db().list_jobs()]


@router.get("/{job_id}", response_model=JobDescriptionAnalysis)
async def get_job(job_id: str):
    row = get_db().get_job(job_id)
    if not row:
        raise HTTPException(status_code=404, detail="Job description not found.")
    return JobDescriptionAnalysis.model_validate(row)


@router.delete("/{job_id}")
async def delete_job(job_id: str):
    if not get_db().delete_job(job_id):
        raise HTTPException(status_code=404, detail="Job description not found.")
    return {"deleted": True, "id": job_id}
