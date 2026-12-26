"""OCR parser using Tesseract + Pillow for image resumes (PNG/JPG) and scanned PDF pages."""
from __future__ import annotations

import io
import shutil

import pytesseract
from PIL import Image

from app.models.schemas import DocumentMetadata
from app.parsers.base import (
    RawParseResult,
    clean_extracted_text,
    detect_skill_bars_hint,
    detect_unusual_bullets,
)


def is_tesseract_available() -> bool:
    return shutil.which("tesseract") is not None


def ocr_image(img: Image.Image) -> str:
    if not is_tesseract_available():
        return ""
    gray = img.convert("L")
    return pytesseract.image_to_string(gray, config="--oem 3 --psm 6")


def parse_image_bytes(content: bytes, filename: str, ext: str) -> RawParseResult:
    warnings: list[str] = [
        "Image-based resume detected. Many ATS systems cannot parse image files directly; export to DOCX or searchable PDF."
    ]
    ocr_used = False
    text = ""
    try:
        img = Image.open(io.BytesIO(content))
        if is_tesseract_available():
            text = ocr_image(img)
            ocr_used = True
        else:
            warnings.append("Tesseract OCR binary not installed on this machine; cannot extract text from image.")
    except Exception as exc:
        warnings.append(f"Image OCR failed: {exc}")

    cleaned = clean_extracted_text(text)
    if not cleaned:
        warnings.append("No readable text could be extracted from the uploaded image.")

    meta = DocumentMetadata(
        filename=filename,
        extension=ext,
        file_size_bytes=len(content),
        page_count=1,
        parser_used="tesseract-ocr" if ocr_used else "image-unparsed",
        ocr_used=ocr_used,
        has_images=True,
        is_image_only_pdf=False,
        unusual_bullets=detect_unusual_bullets(cleaned),
        has_skill_bars_hint=detect_skill_bars_hint(cleaned),
        warnings=warnings,
    )
    return RawParseResult(text=cleaned, metadata=meta, lines=cleaned.splitlines())
