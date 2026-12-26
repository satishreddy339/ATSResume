"""DOCX parser inspecting OOXML structure for ATS layout risks (tables, text boxes, headers/footers, images, columns, fonts)."""
from __future__ import annotations

import io
import zipfile
from xml.etree import ElementTree as ET

from docx import Document

from app.models.schemas import DocumentMetadata
from app.parsers.base import (
    RawParseResult,
    clean_extracted_text,
    detect_skill_bars_hint,
    detect_unusual_bullets,
)

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
WP_NS = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"


def parse_docx_bytes(content: bytes, filename: str) -> RawParseResult:
    doc = Document(io.BytesIO(content))
    warnings: list[str] = []
    paragraphs_text: list[str] = []
    fonts_used: set[str] = set()

    for p in doc.paragraphs:
        txt = p.text.strip()
        if txt:
            paragraphs_text.append(txt)
        for run in p.runs:
            if run.font and run.font.name:
                fonts_used.add(run.font.name)

    has_tables = len(doc.tables) > 0
    table_text_lines: list[str] = []
    if has_tables:
        warnings.append(f"Detected {len(doc.tables)} table(s) in DOCX body; some legacy ATS parsers misread tables.")
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip().replace("\n", " ") for c in row.cells if c.text.strip()]
                # deduplicate merged cells repeating same value
                dedup: list[str] = []
                for c in cells:
                    if not dedup or dedup[-1] != c:
                        dedup.append(c)
                if dedup:
                    table_text_lines.append(" | ".join(dedup))

    # Check headers and footers
    header_footer_lines: list[str] = []
    has_headers_footers = False
    has_multiple_columns = False
    for section in doc.sections:
        # Check OOXML cols element
        sect_pr = section._sectPr
        for cols in sect_pr.findall(f"{W_NS}cols"):
            num = cols.attrib.get(f"{W_NS}num")
            if num and num.isdigit() and int(num) > 1:
                has_multiple_columns = True

        for hf in (section.header, section.footer):
            if hf:
                hf_text = " ".join(p.text.strip() for p in hf.paragraphs if p.text.strip())
                if hf_text:
                    has_headers_footers = True
                    header_footer_lines.append(hf_text)

    if has_headers_footers:
        warnings.append("Content detected in DOCX header/footer. Do not place contact info inside headers or footers.")
    if has_multiple_columns:
        warnings.append("Multi-column DOCX section layout detected; reading order may break in ATS parsers.")

    # Deep OOXML inspection for text boxes, floating drawings, images, and theme fonts
    has_text_boxes = False
    has_floating_elements = False
    has_images = False
    textbox_lines: list[str] = []
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = zf.namelist()
            if any(n.startswith("word/media/") for n in names):
                has_images = True
                warnings.append("Embedded image(s)/media detected in DOCX; images are ignored by text ATS parsers.")
            if "word/document.xml" in names:
                xml_bytes = zf.read("word/document.xml")
                root = ET.fromstring(xml_bytes)
                # Text boxes: w:txbxContent or v:textbox
                for elem in root.iter():
                    tag = elem.tag
                    if tag.endswith("txbxContent") or tag.endswith("textbox"):
                        has_text_boxes = True
                        tb_text = "".join(elem.itertext()).strip()
                        if tb_text:
                            textbox_lines.append(tb_text)
                    if tag == f"{WP_NS}anchor":
                        has_floating_elements = True
                    if tag == f"{W_NS}rFonts":
                        for attr in (f"{W_NS}ascii", f"{W_NS}hAnsi"):
                            if attr in elem.attrib:
                                fonts_used.add(elem.attrib[attr])
    except Exception:
        pass

    if has_text_boxes:
        warnings.append("Text box(es) detected in DOCX; many ATS parsers skip or scramble text boxes.")
    if has_floating_elements:
        warnings.append("Floating anchored elements detected in DOCX; keep elements inline.")

    # Combine body paragraphs, table lines, textbox lines (header/footer appended last so ATS warnings stay clear)
    combined_parts = []
    if header_footer_lines:
        # Include for visibility while flagging header/footer warning
        combined_parts.extend(header_footer_lines)
    combined_parts.extend(paragraphs_text)
    combined_parts.extend(table_text_lines)
    combined_parts.extend(textbox_lines)

    cleaned = clean_extracted_text("\n".join(combined_parts))
    page_estimate = max(1, (len(cleaned) // 3200) + 1)

    meta = DocumentMetadata(
        filename=filename,
        extension=".docx",
        file_size_bytes=len(content),
        page_count=page_estimate,
        parser_used="python-docx+ooxml",
        ocr_used=False,
        has_tables=has_tables,
        has_multiple_columns=has_multiple_columns,
        has_images=has_images,
        has_text_boxes=has_text_boxes,
        has_headers_footers=has_headers_footers,
        has_floating_elements=has_floating_elements,
        has_skill_bars_hint=detect_skill_bars_hint(cleaned),
        fonts_used=sorted(fonts_used)[:20],
        unusual_bullets=detect_unusual_bullets(cleaned),
        encoding="utf-8",
        warnings=warnings,
        layout_details={
            "table_count": len(doc.tables),
            "paragraph_count": len(doc.paragraphs),
            "header_footer_snippets": header_footer_lines[:5],
            "textbox_count": len(textbox_lines),
        },
    )
    return RawParseResult(text=cleaned, metadata=meta, lines=cleaned.splitlines())
