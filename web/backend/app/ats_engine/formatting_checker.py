"""Formatting compatibility checker covering 20+ ATS document hazards."""
from __future__ import annotations

import re

from app.models.schemas import ATSIssue, DocumentMetadata, IssueSeverity, StructuredResume
from app.parsers.base import is_standard_font

STRICT_ECOSYSTEMS = ["Workday", "Taleo", "Oracle Recruiting Cloud", "SAP SuccessFactors", "ADP Recruiting"]
ALL_ECOSYSTEMS = ["Workday", "Greenhouse", "Lever", "iCIMS", "SmartRecruiters", "Taleo", "Oracle Recruiting Cloud", "SAP SuccessFactors"]


def _classify_date_style(d: str) -> str:
    s = d.strip()
    if re.match(r"^(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}", s, re.I):
        return "month_year"
    if re.match(r"^\d{1,2}/\d{4}", s):
        return "numeric_mm_yyyy"
    if re.match(r"^(?:19|20)\d{2}", s):
        return "year_only"
    return "other"


def check_formatting(
    text: str,
    metadata: DocumentMetadata,
    structured: StructuredResume,
) -> tuple[list[ATSIssue], float]:
    """Return (issues, formatting_score_0_100)."""
    issues: list[ATSIssue] = []
    score = 100.0

    if metadata.is_encrypted:
        issues.append(ATSIssue(
            code="FMT_ENCRYPTED",
            category="encoding",
            severity=IssueSeverity.CRITICAL,
            title="Password-Protected Document",
            description="The uploaded file is encrypted and requires a password to extract text.",
            recommendation="Remove password protection and re-upload an unlocked DOCX or text-based PDF.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        return issues, 0.0

    if metadata.is_image_only_pdf:
        issues.append(ATSIssue(
            code="FMT_IMAGE_ONLY_PDF",
            category="parsing",
            severity=IssueSeverity.CRITICAL,
            title="Image-Only / Scanned PDF",
            description="The PDF has little or no embedded searchable text layer. OCR fallback was attempted." if metadata.ocr_used else "The PDF contains only images without selectable text.",
            recommendation="Rebuild and export as DOCX or a searchable, text-based PDF generated from text rather than scanned images.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 40 if not metadata.ocr_used else 22

    if metadata.extension in {".png", ".jpg", ".jpeg"}:
        issues.append(ATSIssue(
            code="FMT_IMAGE_FILE",
            category="formatting",
            severity=IssueSeverity.CRITICAL,
            title="Image Resume Upload",
            description="Most ATS portals do not accept JPG/PNG resumes or cannot parse text inside images.",
            recommendation="Use the reconstructed DOCX or searchable PDF export instead of an image file.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 45

    if metadata.has_multiple_columns:
        issues.append(ATSIssue(
            code="FMT_MULTI_COLUMN",
            category="formatting",
            severity=IssueSeverity.HIGH,
            title="Multiple Columns Detected",
            description="Side-by-side columns frequently cause parsers to read across columns horizontally, mixing dates, skills, and bullet points.",
            recommendation="Convert to a clean single-column top-to-bottom layout.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 20

    if metadata.has_tables:
        issues.append(ATSIssue(
            code="FMT_TABLES",
            category="formatting",
            severity=IssueSeverity.HIGH,
            title="Tables Used in Layout",
            description="Layout tables can scramble reading order or hide fields inside nested table cells.",
            recommendation="Replace layout tables with standard paragraphs, tab stops, or clean inline separators (e.g., '|').",
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 16

    if metadata.has_text_boxes:
        issues.append(ATSIssue(
            code="FMT_TEXT_BOXES",
            category="formatting",
            severity=IssueSeverity.HIGH,
            title="Text Boxes Detected",
            description="Many ATS parsers skip floating text boxes or extract them out of order at the end of the file.",
            recommendation="Move all text out of text boxes into standard body paragraphs.",
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 18

    if metadata.has_headers_footers:
        issues.append(ATSIssue(
            code="FMT_HEADERS_FOOTERS",
            category="formatting",
            severity=IssueSeverity.MEDIUM,
            title="Content in Document Headers/Footers",
            description="Some parsers completely ignore Word/PDF header and footer regions, potentially dropping your name or contact info.",
            recommendation="Place your name, phone, email, location, and links in the main document body at the top of page 1.",
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 12

    if metadata.has_floating_elements:
        issues.append(ATSIssue(
            code="FMT_FLOATING_ELEMENTS",
            category="formatting",
            severity=IssueSeverity.MEDIUM,
            title="Floating / Anchored Elements",
            description="Anchored shapes, callouts, or floating frames can break sequential text extraction.",
            recommendation="Keep all content strictly inline in the primary document flow.",
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 10

    if metadata.has_images and not metadata.is_image_only_pdf and metadata.extension not in {".png", ".jpg", ".jpeg"}:
        issues.append(ATSIssue(
            code="FMT_IMAGES_GRAPHICS",
            category="formatting",
            severity=IssueSeverity.MEDIUM,
            title="Embedded Images, Icons, or Graphics",
            description="Headshots, contact icons, logos, or decorative graphics are ignored and can interfere with text flow.",
            recommendation="Remove decorative images and icons; use plain text labels for Email, Phone, LinkedIn, and GitHub.",
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 9

    if metadata.has_skill_bars_hint:
        issues.append(ATSIssue(
            code="FMT_SKILL_BARS",
            category="formatting",
            severity=IssueSeverity.MEDIUM,
            title="Skill-Rating Bars / Visual Indicators Detected",
            description="Unicode blocks or star ratings convey no reliable meaning to ATS keyword parsers.",
            recommendation="Replace visual rating bars with categorized text skills and contextual proof in experience bullets.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 10

    non_standard_fonts = [f for f in metadata.fonts_used if not is_standard_font(f)]
    if non_standard_fonts:
        issues.append(ATSIssue(
            code="FMT_UNUSUAL_FONT",
            category="formatting",
            severity=IssueSeverity.LOW,
            title="Unusual or Non-Standard Fonts",
            description=f"Detected non-standard font(s): {', '.join(non_standard_fonts[:5])}.",
            recommendation="Use universally safe fonts such as Calibri, Arial, Helvetica, Georgia, or Liberation Sans.",
            affected_element=", ".join(non_standard_fonts[:5]),
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 6

    if metadata.unusual_bullets:
        issues.append(ATSIssue(
            code="FMT_UNUSUAL_BULLETS",
            category="encoding",
            severity=IssueSeverity.LOW,
            title="Unusual Bullet Characters",
            description=f"Detected decorative bullet symbol(s): {' '.join(metadata.unusual_bullets)}. Some parsers render them as garbled characters.",
            recommendation="Use simple standard bullets (• or '-') consistently.",
            affected_element=" ".join(metadata.unusual_bullets),
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 5

    if metadata.encoding.lower() not in {"utf-8", "ascii", "rtf"}:
        issues.append(ATSIssue(
            code="FMT_ENCODING",
            category="encoding",
            severity=IssueSeverity.MEDIUM,
            title="Non-UTF-8 Document Encoding",
            description=f"Detected encoding '{metadata.encoding}'.",
            recommendation="Save or export documents using UTF-8 encoding to prevent broken characters.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 8

    # Broken/replacement characters
    if "\ufffd" in text:
        issues.append(ATSIssue(
            code="FMT_BROKEN_CHARS",
            category="encoding",
            severity=IssueSeverity.MEDIUM,
            title="Unrecognized / Replacement Characters Found",
            description="Text extraction produced Unicode replacement glyphs (), indicating font or encoding issues.",
            recommendation="Re-generate the document from clean UTF-8 source text with standard fonts.",
            ats_ecosystems_impacted=ALL_ECOSYSTEMS,
        ))
        score -= 10

    # Check date format consistency across experience entries
    date_styles = {_classify_date_style(e.start_date) for e in structured.experience if e.start_date}
    date_styles.discard("other")
    if len(date_styles) > 1:
        issues.append(ATSIssue(
            code="FMT_INCONSISTENT_DATES",
            category="formatting",
            severity=IssueSeverity.LOW,
            title="Inconsistent Employment Date Formats",
            description="Mixed date styles detected (e.g., 'Jan 2022' alongside '03/2019' or year-only dates).",
            recommendation="Standardize all dates to 'Mon YYYY - Mon YYYY' (e.g., 'Jan 2022 - Present').",
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 6

    # Check length / page count sanity
    if metadata.page_count > 4:
        issues.append(ATSIssue(
            code="FMT_EXCESS_LENGTH",
            category="formatting",
            severity=IssueSeverity.LOW,
            title="Very Long Resume Length",
            description=f"Estimated {metadata.page_count} pages. Senior candidates typically target 2 pages (or 3 max for extensive histories).",
            recommendation="Tighten repetitive bullets and prioritize recent, role-relevant accomplishments.",
            ats_ecosystems_impacted=[],
        ))
        score -= 4

    # Check non-standard section headings
    non_standard_headings = []
    standard_set = {
        "professional summary", "summary", "technical skills", "skills",
        "professional experience", "work experience", "experience", "employment history",
        "projects", "education", "certifications", "achievements", "accomplishments",
        "licenses & certifications", "key projects", "core competencies",
    }
    for h in structured.detected_headings:
        if h.lower() not in standard_set:
            non_standard_headings.append(h)
    if non_standard_headings:
        issues.append(ATSIssue(
            code="FMT_NON_STANDARD_HEADINGS",
            category="formatting",
            severity=IssueSeverity.LOW,
            title="Non-Standard Section Headings",
            description=f"Detected less-common heading(s): {', '.join(non_standard_headings)}.",
            recommendation="Use canonical headings: Professional Summary, Technical Skills, Professional Experience, Projects, Education, Certifications, Achievements.",
            ats_ecosystems_impacted=STRICT_ECOSYSTEMS,
        ))
        score -= 4

    return issues, round(max(0.0, min(100.0, score)), 1)
