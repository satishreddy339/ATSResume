"""Orchestrates DOCX, searchable PDF, TXT generation, persistence, and post-generation validation."""
from __future__ import annotations

import uuid

from app.config import get_settings
from app.db import get_db
from app.models.schemas import (
    DocumentValidationReport,
    JobDescriptionAnalysis,
    ParsedResumeDocument,
    ResumeFormatStyle,
    TemplateId,
)
from app.resume_builder.docx_generator import generate_docx_bytes
from app.resume_builder.pdf_generator import generate_pdf_bytes
from app.resume_builder.txt_generator import generate_txt
from app.security.file_validator import safe_resolve_within
from app.validators.document_validator import validate_generated_documents


def build_and_validate_resume(
    master_doc: ParsedResumeDocument,
    target_doc: ParsedResumeDocument,
    template_id: TemplateId = TemplateId.MINIMAL_ATS,
    format_style: ResumeFormatStyle = ResumeFormatStyle.CHRONOLOGICAL,
    jd: JobDescriptionAnalysis | None = None,
) -> DocumentValidationReport:
    settings = get_settings()
    settings.ensure_dirs()
    export_id = uuid.uuid4().hex

    docx_bytes = generate_docx_bytes(target_doc.structured, template_id, format_style)
    pdf_bytes = generate_pdf_bytes(target_doc.structured, template_id, format_style)
    txt_content = generate_txt(target_doc.structured, format_style)

    docx_path = safe_resolve_within(settings.exports_dir, settings.exports_dir / f"{export_id}.docx")
    pdf_path = safe_resolve_within(settings.exports_dir, settings.exports_dir / f"{export_id}.pdf")
    txt_path = safe_resolve_within(settings.exports_dir, settings.exports_dir / f"{export_id}.txt")

    docx_path.write_bytes(docx_bytes)
    pdf_path.write_bytes(pdf_bytes)
    txt_path.write_text(txt_content, encoding="utf-8")

    files = {
        "docx": f"/api/builder/exports/{export_id}/download/docx",
        "pdf": f"/api/builder/exports/{export_id}/download/pdf",
        "txt": f"/api/builder/exports/{export_id}/download/txt",
    }

    report = validate_generated_documents(
        export_id=export_id,
        master_doc=master_doc,
        target_doc=target_doc,
        docx_bytes=docx_bytes,
        pdf_bytes=pdf_bytes,
        txt_content=txt_content,
        template_id=template_id,
        format_style=format_style,
        jd=jd,
        files=files,
    )

    get_db().save_export(
        export_id=export_id,
        resume_id=target_doc.id,
        template_id=template_id.value,
        format_style=format_style.value,
        paths={"docx": str(docx_path), "pdf": str(pdf_path), "txt": str(txt_path)},
        validation=report.model_dump(),
    )
    return report
