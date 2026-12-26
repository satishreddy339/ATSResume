"""Searchable, text-based single-column PDF resume generator using ReportLab.

Never renders image-only PDFs; every glyph is embedded selectable text in strict linear reading order.
"""
from __future__ import annotations

import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from app.ai_providers.orchestrator import categorize_skills_deterministic
from app.models.schemas import ResumeFormatStyle, StructuredResume, TemplateId
from app.resume_builder.templates import TEMPLATES


def _bold_font(base: str) -> str:
    if base.startswith("Times"):
        return "Times-Bold"
    return "Helvetica-Bold"


def _italic_font(base: str) -> str:
    if base.startswith("Times"):
        return "Times-Italic"
    return "Helvetica-Oblique"


def generate_pdf_bytes(
    structured: StructuredResume,
    template_id: TemplateId = TemplateId.MINIMAL_ATS,
    format_style: ResumeFormatStyle = ResumeFormatStyle.CHRONOLOGICAL,
) -> bytes:
    spec = TEMPLATES.get(template_id, TEMPLATES[TemplateId.MINIMAL_ATS])
    buf = io.BytesIO()
    margin = spec.margin_in * inch

    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin * 0.9,
        bottomMargin=margin * 0.9,
        title=f"{structured.contact.full_name or 'Resume'} - ATS Resume",
        author=structured.contact.full_name or "ATSResume",
    )

    accent = colors.HexColor(spec.accent_hex)
    body_c = colors.HexColor("#1F2937")
    muted_c = colors.HexColor("#4B5563")
    font_reg = spec.font_pdf
    font_b = _bold_font(font_reg)
    font_i = _italic_font(font_reg)

    st_name = ParagraphStyle("Name", fontName=font_b, fontSize=spec.name_size_pt, leading=spec.name_size_pt + 3, textColor=accent, spaceAfter=2)
    st_contact = ParagraphStyle("Contact", fontName=font_reg, fontSize=max(8.5, spec.body_size_pt - 1.0), leading=spec.body_size_pt + 2, textColor=muted_c, spaceAfter=6)
    st_heading = ParagraphStyle("Heading", fontName=font_b, fontSize=spec.heading_size_pt, leading=spec.heading_size_pt + 3, textColor=accent, spaceBefore=9, spaceAfter=2, keepWithNext=True)
    st_body = ParagraphStyle("Body", fontName=font_reg, fontSize=spec.body_size_pt, leading=spec.body_size_pt + 3.2, textColor=body_c, spaceAfter=3)
    st_role = ParagraphStyle("Role", fontName=font_b, fontSize=spec.body_size_pt + 0.2, leading=spec.body_size_pt + 3.2, textColor=accent, spaceBefore=5, spaceAfter=1.5, keepWithNext=True)
    st_bullet = ParagraphStyle("Bullet", fontName=font_reg, fontSize=spec.body_size_pt, leading=spec.body_size_pt + 3.0, leftIndent=14, firstLineIndent=-8, textColor=body_c, spaceAfter=1.8)

    story = []

    def add_heading(title: str):
        label = title.upper() if spec.uppercase_headings else title
        story.append(Paragraph(escape(label), st_heading))
        if spec.section_rule:
            story.append(HRFlowable(width="100%", thickness=0.75, color=accent, spaceBefore=0, spaceAfter=4))

    def add_bullet(text: str):
        story.append(Paragraph(f"&bull; {escape(text.strip())}", st_bullet))

    # Contact info inside body flow
    c = structured.contact
    story.append(Paragraph(escape(c.full_name or "Candidate Name"), st_name))
    contact_parts = [p for p in [c.location, c.phone, c.email, c.linkedin, c.github, c.portfolio] if p]
    if contact_parts:
        story.append(Paragraph(escape(" | ".join(contact_parts)), st_contact))

    def add_summary():
        if structured.summary:
            add_heading("Professional Summary")
            story.append(Paragraph(escape(structured.summary.strip()), st_body))

    def add_skills():
        cats = structured.categorized_skills or (categorize_skills_deterministic(structured.skills) if structured.skills else [])
        if cats:
            add_heading("Technical Skills")
            for cat in cats:
                if cat.skills:
                    html = f"<b>{escape(cat.category)}:</b> {escape(', '.join(cat.skills))}"
                    story.append(Paragraph(html, st_body))

    def add_experience():
        if structured.experience:
            add_heading("Professional Experience")
            for exp in structured.experience:
                segs = [s for s in [exp.title, exp.company, exp.location] if s]
                header = escape(" | ".join(segs))
                if exp.dates_raw:
                    header += f" | <font name='{font_i}' color='#4B5563'>{escape(exp.dates_raw)}</font>"
                story.append(Paragraph(header, st_role))
                for b in exp.bullets:
                    add_bullet(b)

    def add_projects():
        if structured.projects:
            add_heading("Projects")
            for proj in structured.projects:
                story.append(Paragraph(escape(proj.name), st_role))
                if proj.description:
                    story.append(Paragraph(escape(proj.description), st_body))
                for b in proj.bullets:
                    add_bullet(b)

    def add_education():
        if structured.education:
            add_heading("Education")
            for ed in structured.education:
                segs = [s for s in [ed.degree, ed.institution, ed.dates_raw] if s]
                story.append(Paragraph(escape(" | ".join(segs)), st_body))

    def add_certifications():
        if structured.certifications:
            add_heading("Certifications")
            for cert in structured.certifications:
                add_bullet(cert)

    def add_achievements():
        if structured.achievements:
            add_heading("Achievements")
            for ach in structured.achievements:
                add_bullet(ach)

    add_summary()
    if format_style == ResumeFormatStyle.FUNCTIONAL:
        add_skills()
        add_projects()
        add_achievements()
        add_experience()
        add_education()
        add_certifications()
    elif format_style == ResumeFormatStyle.COMBINATION:
        add_skills()
        add_experience()
        add_projects()
        add_achievements()
        add_education()
        add_certifications()
    else:
        add_skills()
        add_experience()
        add_projects()
        add_education()
        add_certifications()
        add_achievements()

    story.append(Spacer(1, 4))
    doc.build(story)
    return buf.getvalue()
