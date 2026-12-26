"""Parser factory dispatching bytes to the right parser and building ParsedResumeDocument."""
from __future__ import annotations

import uuid

from app.models.schemas import ParsedResumeDocument, utc_now_iso
from app.parsers.base import RawParseResult
from app.parsers.docx_parser import parse_docx_bytes
from app.parsers.ocr_parser import parse_image_bytes
from app.parsers.pdf_parser import parse_pdf_bytes
from app.parsers.rtf_parser import parse_rtf_bytes
from app.parsers.section_extractor import extract_structured_resume
from app.parsers.text_parser import parse_txt_bytes


def parse_document_bytes(content: bytes, filename: str, ext: str) -> RawParseResult:
    ext_l = ext.lower()
    if ext_l == ".pdf":
        return parse_pdf_bytes(content, filename)
    if ext_l == ".docx":
        return parse_docx_bytes(content, filename)
    if ext_l == ".rtf":
        return parse_rtf_bytes(content, filename)
    if ext_l in {".png", ".jpg", ".jpeg"}:
        return parse_image_bytes(content, filename, ext_l)
    return parse_txt_bytes(content, filename)


def parse_resume_to_document(
    content: bytes,
    filename: str,
    ext: str,
    label: str = "Master Resume",
    is_master: bool = True,
    target_role: str = "",
) -> ParsedResumeDocument:
    raw = parse_document_bytes(content, filename, ext)
    structured = extract_structured_resume(raw.text)
    now = utc_now_iso()
    return ParsedResumeDocument(
        id=str(uuid.uuid4()),
        label=label,
        is_master=is_master,
        parent_resume_id=None,
        target_role=target_role,
        source_text=raw.text,
        plain_text_preview=raw.text,
        structured=structured,
        metadata=raw.metadata,
        created_at=now,
        updated_at=now,
    )
