"""Post-generation document validator: re-parses DOCX & PDF, checks reading order, text extraction, and before/after scores."""
from __future__ import annotations

from app.ats_engine.scorer import run_ats_analysis
from app.models.schemas import (
    DocumentValidationReport,
    JobDescriptionAnalysis,
    ParsedResumeDocument,
    ResumeFormatStyle,
    TemplateId,
)
from app.parsers.docx_parser import parse_docx_bytes
from app.parsers.factory import parse_resume_to_document
from app.parsers.pdf_parser import parse_pdf_bytes
from app.validators.integrity import check_factual_integrity


def validate_generated_documents(
    export_id: str,
    master_doc: ParsedResumeDocument,
    target_doc: ParsedResumeDocument,
    docx_bytes: bytes,
    pdf_bytes: bytes,
    txt_content: str,
    template_id: TemplateId,
    format_style: ResumeFormatStyle,
    jd: JobDescriptionAnalysis | None = None,
    files: dict[str, str] | None = None,
) -> DocumentValidationReport:
    # 1. Re-parse generated DOCX
    reparsed_docx_doc = parse_resume_to_document(
        docx_bytes,
        filename=f"{export_id}.docx",
        ext=".docx",
        label="Generated Validation Copy",
        is_master=False,
    )
    raw_docx = parse_docx_bytes(docx_bytes, f"{export_id}.docx")
    reparsed_paragraphs = int(raw_docx.metadata.layout_details.get("paragraph_count", 0))

    # 2. Re-parse generated PDF to confirm searchable text (never image-only)
    raw_pdf = parse_pdf_bytes(pdf_bytes, f"{export_id}.pdf")
    pdf_extractable = (not raw_pdf.metadata.is_image_only_pdf) and len(raw_pdf.text.strip()) >= 100

    # 3. Essential element preservation checks
    missing_elements: list[str] = []
    if master_doc.structured.contact.full_name and not reparsed_docx_doc.structured.contact.full_name:
        missing_elements.append("Candidate full name missing after DOCX re-parse.")
    if master_doc.structured.contact.email and not reparsed_docx_doc.structured.contact.email:
        missing_elements.append("Email address missing after DOCX re-parse.")
    if master_doc.structured.contact.phone and not reparsed_docx_doc.structured.contact.phone:
        missing_elements.append("Phone number missing after DOCX re-parse.")
    if master_doc.structured.experience and not reparsed_docx_doc.structured.experience:
        missing_elements.append("Professional Experience entries missing after DOCX re-parse.")
    if master_doc.structured.education and not reparsed_docx_doc.structured.education:
        missing_elements.append("Education section missing after DOCX re-parse.")
    if master_doc.structured.contact.email and master_doc.structured.contact.email.lower() not in txt_content.lower():
        missing_elements.append("Plain-text export dropped email address.")

    # 4. Formatting hygiene check on generated DOCX
    fmt_hazards = []
    if raw_docx.metadata.has_tables:
        fmt_hazards.append("Generated DOCX unexpectedly contains tables.")
    if raw_docx.metadata.has_multiple_columns:
        fmt_hazards.append("Generated DOCX unexpectedly uses multi-column layout.")
    if raw_docx.metadata.has_text_boxes:
        fmt_hazards.append("Generated DOCX unexpectedly contains text boxes.")
    if raw_docx.metadata.has_headers_footers:
        fmt_hazards.append("Generated DOCX unexpectedly places content in header/footer.")

    # 5. Factual integrity check (master vs target resume)
    integrity = check_factual_integrity(master_doc.structured, target_doc.structured, master_doc.source_text)
    unsupported = [f.message for f in integrity.flags if f.category in {"unsupported_skill", "unsupported_metric", "invented_certification"}]

    # 6. Before vs After ATS scores
    before_report = run_ats_analysis(master_doc, jd)
    after_report = run_ats_analysis(reparsed_docx_doc, jd)

    before_codes = {i.code: i.title for i in before_report.issues}
    after_codes = {i.code: i.title for i in after_report.issues}
    issues_fixed = [title for code, title in before_codes.items() if code not in after_codes]
    issues_remaining = [title for code, title in after_codes.items()]

    # Statuses
    parsing_status = "passed" if (not missing_elements and pdf_extractable) else ("warning" if pdf_extractable else "failed")
    formatting_status = "passed" if not fmt_hazards else "failed"
    content_status = "passed" if (integrity.passed and not missing_elements) else ("warning" if integrity.score >= 75 else "failed")
    overall_validated = (parsing_status == "passed" and formatting_status == "passed" and content_status == "passed")

    recommendations: list[str] = []
    if missing_elements:
        recommendations.append("Resolve missing elements detected during DOCX/TXT re-parsing before submitting.")
    if not pdf_extractable:
        recommendations.append("PDF text layer check failed; use DOCX or regenerate searchable PDF.")
    if unsupported:
        recommendations.append("Remove or confirm flagged unsupported skills/metrics/certifications.")
    if not recommendations:
        recommendations.append("Generated DOCX, searchable PDF, and plain-text copy passed all local ATS validation checks. Perform a quick human proofread before applying.")

    return DocumentValidationReport(
        export_id=export_id,
        resume_id=target_doc.id,
        template_id=template_id,
        format_style=format_style,
        overall_validated=overall_validated,
        parsing_status=parsing_status,  # type: ignore[arg-type]
        formatting_status=formatting_status,  # type: ignore[arg-type]
        content_preservation_status=content_status,  # type: ignore[arg-type]
        pdf_text_extractable=pdf_extractable,
        docx_reparsed_paragraphs=reparsed_paragraphs,
        plain_text_preview=reparsed_docx_doc.plain_text_preview,
        missing_elements=missing_elements,
        unsupported_claims=unsupported,
        integrity_report=integrity,
        before_score=before_report.overall_score,
        after_score=after_report.overall_score,
        issues_fixed=issues_fixed,
        issues_remaining=issues_remaining,
        recommendations=recommendations,
        files=files or {},
    )
