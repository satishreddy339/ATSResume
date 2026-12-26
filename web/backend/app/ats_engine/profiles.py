"""13 ATS ecosystem compatibility profiles.

IMPORTANT: These represent conservative heuristic compatibility profiles derived from
widely observed resume-parsing practices — NOT proprietary vendor integrations,
endorsements, or guaranteed pass/fail simulations.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.models.schemas import ATSIssue, ATSProfileResult, DocumentMetadata, StructuredResume


@dataclass(frozen=True)
class ATSProfileSpec:
    id: str
    name: str
    prefers_docx: bool
    table_penalty: float
    column_penalty: float
    header_footer_penalty: float
    textbox_penalty: float
    image_penalty: float
    font_penalty: float
    date_format_penalty: float
    notes: list[str]


ATS_PROFILES: list[ATSProfileSpec] = [
    ATSProfileSpec("workday", "Workday", True, 18, 22, 18, 22, 12, 8, 12,
                   ["Sensitive to multi-column layouts, tables, and contact info in headers/footers.",
                    "Favors clean reverse-chronological DOCX with consistent Month YYYY dates."]),
    ATSProfileSpec("greenhouse", "Greenhouse", False, 10, 14, 10, 16, 8, 5, 6,
                   ["Handles clean text-based PDFs well; still struggles with decorative columns and text boxes."]),
    ATSProfileSpec("lever", "Lever", False, 10, 14, 10, 14, 8, 5, 6,
                   ["Preserves clean single-column PDF/DOCX well; unusual bullets may disrupt parsing."]),
    ATSProfileSpec("icims", "iCIMS", True, 18, 20, 16, 20, 12, 8, 10,
                   ["Strict plain-text extraction; tables and embedded images reduce field accuracy."]),
    ATSProfileSpec("smartrecruiters", "SmartRecruiters", True, 12, 16, 12, 16, 10, 6, 8,
                   ["Standard section headings improve automated experience and skills mapping."]),
    ATSProfileSpec("oracle_recruiting", "Oracle Recruiting Cloud", True, 20, 22, 18, 24, 14, 10, 12,
                   ["Conservative parser; strongly prefers single-column DOCX without tables or floating elements."]),
    ATSProfileSpec("sap_successfactors", "SAP SuccessFactors", True, 20, 24, 18, 24, 14, 10, 12,
                   ["Sensitive to multi-column templates, headers/footers, and non-standard date formats."]),
    ATSProfileSpec("taleo", "Taleo", True, 24, 28, 22, 26, 16, 12, 14,
                   ["Legacy parsing sensitivity: tables, columns, icons, and text boxes frequently break order."]),
    ATSProfileSpec("ashby", "Ashby", False, 8, 12, 8, 14, 6, 4, 5,
                   ["Modern parser handles clean PDF and DOCX; avoids misreads best with standard headings."]),
    ATSProfileSpec("jobvite", "Jobvite", True, 14, 18, 14, 18, 10, 7, 9,
                   ["Single-column layout and explicit job-title/company/date lines improve extraction."]),
    ATSProfileSpec("bamboohr", "BambooHR", True, 14, 16, 12, 18, 10, 6, 8,
                   ["Works reliably with simple DOCX/PDF; avoid graphical skill bars and embedded text."]),
    ATSProfileSpec("ukg", "UKG", True, 18, 20, 16, 20, 12, 8, 10,
                   ["Favors standard typography, clean headings, and consistent chronological date formatting."]),
    ATSProfileSpec("adp_recruiting", "ADP Recruiting", True, 20, 22, 18, 22, 12, 9, 12,
                   ["Sensitive to complex templates, tables, headers/footers, and non-searchable PDFs."]),
]


def evaluate_ats_profiles(
    metadata: DocumentMetadata,
    structured: StructuredResume,
    issues: list[ATSIssue],
) -> list[ATSProfileResult]:
    has_unusual_fonts = any(i.code == "FMT_UNUSUAL_FONT" for i in issues)
    has_inconsistent_dates = any(i.code == "FMT_INCONSISTENT_DATES" for i in issues)
    results: list[ATSProfileResult] = []

    for spec in ATS_PROFILES:
        score = 100.0
        key_issues: list[str] = []

        if metadata.is_encrypted:
            score = 0.0
            key_issues.append("Password-protected file cannot be parsed.")
        elif metadata.is_image_only_pdf and not metadata.ocr_used:
            score = 5.0
            key_issues.append("Image-only PDF has no extractable text layer.")
        else:
            if metadata.extension in {".png", ".jpg", ".jpeg"}:
                score -= 55.0
                key_issues.append("Image file format is unsupported by most automated resume parsers.")
            if metadata.has_tables:
                score -= spec.table_penalty
                key_issues.append("Tables may scramble reading order.")
            if metadata.has_multiple_columns:
                score -= spec.column_penalty
                key_issues.append("Multi-column layout risks interleaving unrelated lines.")
            if metadata.has_headers_footers:
                score -= spec.header_footer_penalty
                key_issues.append("Header/footer content may be dropped.")
            if metadata.has_text_boxes:
                score -= spec.textbox_penalty
                key_issues.append("Text boxes may be skipped completely.")
            if metadata.has_images:
                score -= spec.image_penalty
                key_issues.append("Embedded images/icons are ignored by text parsers.")
            if metadata.has_floating_elements:
                score -= 8.0
                key_issues.append("Floating anchored elements disrupt linear reading order.")
            if metadata.has_skill_bars_hint:
                score -= 10.0
                key_issues.append("Graphical skill-rating bars cannot be quantified as text.")
            if has_unusual_fonts:
                score -= spec.font_penalty
                key_issues.append("Non-standard fonts may produce encoding issues.")
            if has_inconsistent_dates:
                score -= spec.date_format_penalty
                key_issues.append("Inconsistent date formats weaken timeline extraction.")
            if not structured.contact.email:
                score -= 12.0
                key_issues.append("Email address not cleanly detected.")
            if not structured.experience:
                score -= 15.0
                key_issues.append("Work experience entries were not clearly structured.")
            if spec.prefers_docx and metadata.extension == ".rtf":
                score -= 4.0

        score = round(max(0.0, min(100.0, score)), 1)
        risk = "low" if score >= 82 else ("moderate" if score >= 62 else "high")
        results.append(
            ATSProfileResult(
                id=spec.id,
                name=spec.name,
                compatibility_score=score,
                risk_level=risk,
                parsing_notes=spec.notes,
                key_issues=key_issues,
            )
        )
    return results
