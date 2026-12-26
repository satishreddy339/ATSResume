"""PDF parser using PyMuPDF (pymupdf) + pdfplumber with layout analysis and Tesseract OCR fallback."""
from __future__ import annotations

import io

import pdfplumber
import pymupdf
from PIL import Image

from app.models.schemas import DocumentMetadata
from app.parsers.base import (
    RawParseResult,
    clean_extracted_text,
    detect_skill_bars_hint,
    detect_unusual_bullets,
)
from app.parsers.ocr_parser import is_tesseract_available, ocr_image


def _detect_multi_column_blocks(page: pymupdf.Page) -> bool:
    """Heuristic: detect side-by-side non-trivial text columns on a PDF page."""
    width = page.rect.width or 612.0
    mid = width * 0.5
    blocks = page.get_text("blocks")
    left_blocks = 0
    right_blocks = 0
    left_y_ranges: list[tuple[float, float]] = []
    right_y_ranges: list[tuple[float, float]] = []

    for b in blocks:
        if len(b) < 7 or b[6] != 0:  # type 0 = text
            continue
        x0, y0, x1, y1, text = b[0], b[1], b[2], b[3], (b[4] or "").strip()
        if len(text) < 20:
            continue
        block_width = x1 - x0
        if block_width > width * 0.65:
            continue
        if x1 < mid + 25:
            left_blocks += 1
            left_y_ranges.append((y0, y1))
        elif x0 > mid - 45:
            right_blocks += 1
            right_y_ranges.append((y0, y1))

    if left_blocks >= 2 and right_blocks >= 2:
        # Check vertical overlap confirming side-by-side columns
        overlaps = 0
        for ly0, ly1 in left_y_ranges:
            for ry0, ry1 in right_y_ranges:
                if min(ly1, ry1) - max(ly0, ry0) > 15:
                    overlaps += 1
        return overlaps >= 1
    return False


def parse_pdf_bytes(content: bytes, filename: str) -> RawParseResult:
    warnings: list[str] = []
    fonts_used: set[str] = set()
    has_images = False
    has_tables = False
    has_multiple_columns = False
    has_headers_footers = False
    is_encrypted = False
    ocr_used = False
    page_texts: list[str] = []

    try:
        doc = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        meta = DocumentMetadata(
            filename=filename,
            extension=".pdf",
            file_size_bytes=len(content),
            page_count=0,
            parser_used="pymupdf",
            warnings=[f"Failed to open PDF: {exc}"],
        )
        return RawParseResult(text="", metadata=meta, lines=[])

    if doc.is_encrypted:
        is_encrypted = True
        if not doc.authenticate(""):
            doc.close()
            warnings.append("PDF is password-protected and cannot be parsed by ATS systems.")
            meta = DocumentMetadata(
                filename=filename,
                extension=".pdf",
                file_size_bytes=len(content),
                page_count=0,
                parser_used="pymupdf",
                is_encrypted=True,
                warnings=warnings,
            )
            return RawParseResult(text="", metadata=meta, lines=[])

    page_count = len(doc)
    for page_idx, page in enumerate(doc):
        txt = page.get_text("text") or ""
        page_texts.append(txt)

        if page.get_images(full=True):
            has_images = True

        # Inspect fonts
        for f in page.get_fonts(full=True):
            if len(f) >= 4 and f[3]:
                fonts_used.add(str(f[3]))

        # Multi-column heuristic
        if _detect_multi_column_blocks(page):
            has_multiple_columns = True

        # Header/footer zone heuristic (top 6% or bottom 6% containing non-trivial text)
        h = page.rect.height or 792.0
        for b in page.get_text("blocks"):
            if len(b) >= 7 and b[6] == 0:
                y0, y1, btxt = b[1], b[3], (b[4] or "").strip()
                if btxt and page_count >= 1 and (y1 < h * 0.055 or y0 > h * 0.945):
                    has_headers_footers = True

    combined_text = clean_extracted_text("\n\n".join(page_texts))
    is_image_only_pdf = len(combined_text) < 40 and page_count > 0

    if is_image_only_pdf:
        warnings.append("PDF appears to be image-only or scanned without a searchable text layer.")
        if is_tesseract_available():
            ocr_pages: list[str] = []
            for page in doc:
                pix = page.get_pixmap(dpi=200)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_pages.append(ocr_image(img))
            ocr_text = clean_extracted_text("\n\n".join(ocr_pages))
            if ocr_text:
                combined_text = ocr_text
                ocr_used = True
                warnings.append("Applied Tesseract OCR fallback to extract text from scanned PDF.")
        else:
            warnings.append("Tesseract OCR is not available to read this scanned PDF.")

    doc.close()

    # Use pdfplumber to check for drawn tables
    if not is_encrypted and not is_image_only_pdf:
        try:
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for p in pdf.pages[:5]:
                    tables = p.extract_tables() or []
                    non_empty = [t for t in tables if len(t) >= 2 and any(any(c for c in r) for r in t)]
                    if non_empty:
                        has_tables = True
                        break
        except Exception:
            pass

    if has_tables:
        warnings.append("Table layout detected in PDF; tables can scramble ATS reading order.")
    if has_multiple_columns:
        warnings.append("Multi-column PDF layout detected; text extraction order may interleave columns.")
    if has_images and not is_image_only_pdf:
        warnings.append("Embedded image(s)/graphics detected in PDF; ensure no text is trapped inside images.")
    if has_headers_footers:
        warnings.append("Content detected in PDF page header/footer margins.")

    meta = DocumentMetadata(
        filename=filename,
        extension=".pdf",
        file_size_bytes=len(content),
        page_count=page_count,
        parser_used="pymupdf+pdfplumber" + ("+tesseract" if ocr_used else ""),
        ocr_used=ocr_used,
        has_tables=has_tables,
        has_multiple_columns=has_multiple_columns,
        has_images=has_images,
        has_headers_footers=has_headers_footers,
        has_skill_bars_hint=detect_skill_bars_hint(combined_text),
        is_image_only_pdf=is_image_only_pdf,
        is_encrypted=is_encrypted,
        fonts_used=sorted(fonts_used)[:25],
        unusual_bullets=detect_unusual_bullets(combined_text),
        encoding="utf-8",
        warnings=warnings,
    )
    return RawParseResult(text=combined_text, metadata=meta, lines=combined_text.splitlines())
