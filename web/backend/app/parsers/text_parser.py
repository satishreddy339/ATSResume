"""Plain-text resume parser with encoding detection."""
from __future__ import annotations

import chardet

from app.models.schemas import DocumentMetadata
from app.parsers.base import (
    RawParseResult,
    clean_extracted_text,
    detect_skill_bars_hint,
    detect_unusual_bullets,
)


def parse_txt_bytes(content: bytes, filename: str) -> RawParseResult:
    detected = chardet.detect(content) or {}
    encoding = detected.get("encoding") or "utf-8"
    warnings: list[str] = []
    try:
        text = content.decode(encoding)
    except (UnicodeDecodeError, LookupError):
        text = content.decode("utf-8", errors="replace")
        warnings.append(f"Encoding '{encoding}' fallback to UTF-8 with replacement characters.")
        encoding = "utf-8-replaced"

    cleaned = clean_extracted_text(text)
    if encoding.lower() not in {"utf-8", "ascii"}:
        warnings.append(f"Non-UTF-8 encoding detected ({encoding}); convert to UTF-8 for maximum ATS safety.")

    meta = DocumentMetadata(
        filename=filename,
        extension=".txt",
        file_size_bytes=len(content),
        page_count=1,
        parser_used="plain-text",
        ocr_used=False,
        encoding=encoding,
        unusual_bullets=detect_unusual_bullets(cleaned),
        has_skill_bars_hint=detect_skill_bars_hint(cleaned),
        warnings=warnings,
    )
    return RawParseResult(text=cleaned, metadata=meta, lines=cleaned.splitlines())
