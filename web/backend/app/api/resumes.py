"""Resume upload, parsing, editing, versioning, and deletion endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.api.deps import verify_access
from app.config import get_settings
from app.db import get_db
from app.models.schemas import ParsedResumeDocument, StructuredResume, utc_now_iso
from app.parsers.factory import parse_resume_to_document
from app.resume_builder.txt_generator import generate_txt
from app.security.file_validator import (
    FileValidationError,
    generate_storage_path,
    validate_file_upload,
)

router = APIRouter(prefix="/api/resumes", tags=["Resumes"], dependencies=[Depends(verify_access)])


class PasteResumeRequest(BaseModel):
    text: str
    label: str = "Master Resume"
    target_role: str = ""


class UpdateResumeRequest(BaseModel):
    label: str | None = None
    target_role: str | None = None
    structured: StructuredResume


class CloneVersionRequest(BaseModel):
    label: str
    target_role: str = ""


@router.post("/upload", response_model=ParsedResumeDocument)
async def upload_resume(
    file: UploadFile = File(...),
    label: str = Form(default="Master Resume"),
    target_role: str = Form(default=""),
):
    settings = get_settings()
    settings.ensure_dirs()
    content = await file.read()
    try:
        clean_name, ext = validate_file_upload(file.filename or "resume.txt", content, settings.max_upload_bytes)
    except FileValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Write temporarily under a UUID name inside uploads_dir, then parse & remove raw upload promptly
    tmp_path = generate_storage_path(settings.uploads_dir, ext)
    try:
        tmp_path.write_bytes(content)
        doc = parse_resume_to_document(
            content=content,
            filename=clean_name,
            ext=ext,
            label=label.strip() or clean_name,
            is_master=True,
            target_role=target_role.strip(),
        )
    finally:
        tmp_path.unlink(missing_ok=True)

    get_db().save_resume(doc.model_dump())
    return doc


@router.post("/paste", response_model=ParsedResumeDocument)
async def paste_resume(req: PasteResumeRequest):
    if not req.text or len(req.text.strip()) < 20:
        raise HTTPException(status_code=400, detail="Please provide at least 20 characters of resume text.")
    doc = parse_resume_to_document(
        content=req.text.encode("utf-8"),
        filename="pasted_resume.txt",
        ext=".txt",
        label=req.label.strip() or "Master Resume",
        is_master=True,
        target_role=req.target_role.strip(),
    )
    get_db().save_resume(doc.model_dump())
    return doc


@router.get("", response_model=list[ParsedResumeDocument])
async def list_resumes():
    return [ParsedResumeDocument.model_validate(r) for r in get_db().list_resumes()]


@router.get("/{resume_id}", response_model=ParsedResumeDocument)
async def get_resume(resume_id: str):
    row = get_db().get_resume(resume_id)
    if not row:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return ParsedResumeDocument.model_validate(row)


@router.put("/{resume_id}", response_model=ParsedResumeDocument)
async def update_resume(resume_id: str, req: UpdateResumeRequest):
    db = get_db()
    row = db.get_resume(resume_id)
    if not row:
        raise HTTPException(status_code=404, detail="Resume not found.")
    doc = ParsedResumeDocument.model_validate(row)
    doc.structured = req.structured
    if req.label is not None:
        doc.label = req.label.strip() or doc.label
    if req.target_role is not None:
        doc.target_role = req.target_role.strip()
    plain = generate_txt(doc.structured)
    doc.source_text = plain
    doc.plain_text_preview = plain
    doc.updated_at = utc_now_iso()
    db.save_resume(doc.model_dump())
    return doc


@router.post("/{resume_id}/versions", response_model=ParsedResumeDocument)
async def clone_version(resume_id: str, req: CloneVersionRequest):
    db = get_db()
    row = db.get_resume(resume_id)
    if not row:
        raise HTTPException(status_code=404, detail="Source resume not found.")
    parent = ParsedResumeDocument.model_validate(row)
    now = utc_now_iso()
    clone = parent.model_copy(deep=True)
    clone.id = str(uuid.uuid4())
    clone.is_master = False
    clone.parent_resume_id = parent.parent_resume_id or parent.id
    clone.label = req.label.strip() or f"{parent.label} (Tailored)"
    clone.target_role = req.target_role.strip() or parent.target_role
    clone.created_at = now
    clone.updated_at = now
    db.save_resume(clone.model_dump())
    return clone


@router.delete("/{resume_id}")
async def delete_resume(resume_id: str):
    if not get_db().delete_resume(resume_id):
        raise HTTPException(status_code=404, detail="Resume not found.")
    return {"deleted": True, "id": resume_id}
