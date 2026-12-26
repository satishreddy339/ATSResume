"""5 conservative, ATS-validated single-column resume templates."""
from __future__ import annotations

from dataclasses import dataclass

from app.models.schemas import TemplateId


@dataclass(frozen=True)
class ResumeTemplateSpec:
    id: TemplateId
    name: str
    description: str
    font_docx: str
    font_pdf: str
    name_size_pt: float
    heading_size_pt: float
    body_size_pt: float
    accent_hex: str          # Dark, high-contrast, grayscale-safe accent
    uppercase_headings: bool
    margin_in: float
    section_rule: bool
    best_for: str


TEMPLATES: dict[TemplateId, ResumeTemplateSpec] = {
    TemplateId.MINIMAL_ATS: ResumeTemplateSpec(
        id=TemplateId.MINIMAL_ATS,
        name="Minimal ATS",
        description="Ultra-clean single-column layout with maximum parser reliability across all 13 ATS ecosystems.",
        font_docx="Calibri",
        font_pdf="Helvetica",
        name_size_pt=16.0,
        heading_size_pt=11.0,
        body_size_pt=10.0,
        accent_hex="#111827",
        uppercase_headings=True,
        margin_in=0.65,
        section_rule=True,
        best_for="All roles & strict enterprise ATS (Workday, Taleo, Oracle)",
    ),
    TemplateId.PROFESSIONAL_CORPORATE: ResumeTemplateSpec(
        id=TemplateId.PROFESSIONAL_CORPORATE,
        name="Professional Corporate",
        description="Balanced corporate styling with subtle slate-navy headings and crisp spacing.",
        font_docx="Arial",
        font_pdf="Helvetica",
        name_size_pt=16.5,
        heading_size_pt=11.0,
        body_size_pt=10.0,
        accent_hex="#1E3A5F",
        uppercase_headings=True,
        margin_in=0.7,
        section_rule=True,
        best_for="Banking, FinTech, Enterprise & Consulting",
    ),
    TemplateId.SENIOR_TECHNICAL: ResumeTemplateSpec(
        id=TemplateId.SENIOR_TECHNICAL,
        name="Senior Technical Professional",
        description="Technical hierarchy emphasizing categorized skills and architecture/platform delivery bullets.",
        font_docx="Calibri",
        font_pdf="Helvetica",
        name_size_pt=16.0,
        heading_size_pt=11.0,
        body_size_pt=9.75,
        accent_hex="#0F4C5C",
        uppercase_headings=True,
        margin_in=0.6,
        section_rule=True,
        best_for="Cloud Architects, DevOps, SRE, Platform & AI Infrastructure",
    ),
    TemplateId.ENGINEERING_LEADERSHIP: ResumeTemplateSpec(
        id=TemplateId.ENGINEERING_LEADERSHIP,
        name="Engineering Leadership",
        description="Georgia serif editorial tone designed for Staff, Principal, and Engineering Managers.",
        font_docx="Georgia",
        font_pdf="Times-Roman",
        name_size_pt=17.0,
        heading_size_pt=11.5,
        body_size_pt=10.0,
        accent_hex="#1F2937",
        uppercase_headings=False,
        margin_in=0.72,
        section_rule=True,
        best_for="Engineering Managers, Staff/Principal Engineers, Architects",
    ),
    TemplateId.EXECUTIVE: ResumeTemplateSpec(
        id=TemplateId.EXECUTIVE,
        name="Executive",
        description="Refined serif layout with generous whitespace and commanding title styling (100% single-column).",
        font_docx="Georgia",
        font_pdf="Times-Roman",
        name_size_pt=18.0,
        heading_size_pt=11.5,
        body_size_pt=10.25,
        accent_hex="#18181B",
        uppercase_headings=True,
        margin_in=0.75,
        section_rule=True,
        best_for="Directors, VPs, Heads of Platform/Cloud",
    ),
}


def list_templates() -> list[dict]:
    return [
        {
            "id": t.id.value,
            "name": t.name,
            "description": t.description,
            "font": t.font_docx,
            "best_for": t.best_for,
            "is_default": t.id == TemplateId.MINIMAL_ATS,
        }
        for t in TEMPLATES.values()
    ]
