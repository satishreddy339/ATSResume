"""RTF resume parser using striprtf."""
from __future__ import annotations

from striprtf.striprtf import rtf_to_text

from app.models.schemas import DocumentMetadata
from app.parsers.base import (
    RawParseResult,
    clean_extracted_text,
    detect_skill_bars_hint,
    detect_unusual_bullets,
)


def parse_rtf_bytes(content: bytes, filename: str) -> RawParseResult:
    warnings: list[str] = []
    try:
        raw_rtf = content.decode("utf-8", errors="replace")
        text = rtf_to_text(raw_rtf, errors="ignore")
    except Exception as exc:
        text = ""
        warnings.append(f"RTF parsing encountered an error: {exc}")

    cleaned = clean_extracted_text(text)
    meta = DocumentMetadata(
        filename=filename,
        extension=".rtf",
        file_size_bytes=len(content),
        page_count=1,
        parser_used="striprtf",
        encoding="rtf",
        unusual_bullets=detect_unusual_bullets(cleaned),
        has_skill_bars_hint=detect_skill_bars_hint(cleaned),
        warnings=warnings,
    )
    return RawParseResult(text=cleaned, metadata=meta, lines=cleaned.splitlines())
