"""Conservative single-column DOCX resume generator using python-docx.

Guaranteed NO tables, NO text boxes, NO images, NO floating elements, and NO contact info in headers/footers.
"""
from __future__ import annotations

import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from app.ai_providers.orchestrator import categorize_skills_deterministic
from app.models.schemas import ResumeFormatStyle, StructuredResume, TemplateId
from app.resume_builder.templates import TEMPLATES


def _hex_to_rgb(hex_color: str) -> RGBColor:
    h = hex_color.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _add_bottom_border(paragraph, color_hex: str) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), color_hex.lstrip("#"))
    pBdr.append(bottom)
    pPr.append(pBdr)


def _set_run_font(run, font_name: str, size_pt: float, bold: bool = False, italic: bool = False, color: RGBColor | None = None):
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color


def generate_docx_bytes(
    structured: StructuredResume,
    template_id: TemplateId = TemplateId.MINIMAL_ATS,
    format_style: ResumeFormatStyle = ResumeFormatStyle.CHRONOLOGICAL,
) -> bytes:
    spec = TEMPLATES.get(template_id, TEMPLATES[TemplateId.MINIMAL_ATS])
    doc = Document()

    accent = _hex_to_rgb(spec.accent_hex)
    body_color = RGBColor(0x1F, 0x29, 0x37)
    muted_color = RGBColor(0x4B, 0x55, 0x63)

    # Set margins and default style (strictly 1 column, empty header/footer)
    for section in doc.sections:
        section.top_margin = Inches(spec.margin_in)
        section.bottom_margin = Inches(spec.margin_in)
        section.left_margin = Inches(spec.margin_in)
        section.right_margin = Inches(spec.margin_in)
        section.different_first_page_header_footer = False

    normal_style = doc.styles["Normal"]
    normal_style.font.name = spec.font_docx
    normal_style.font.size = Pt(spec.body_size_pt)
    normal_style.font.color.rgb = body_color

    def add_section_heading(title: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        text = title.upper() if spec.uppercase_headings else title
        r = p.add_run(text)
        _set_run_font(r, spec.font_docx, spec.heading_size_pt, bold=True, color=accent)
        if spec.section_rule:
            _add_bottom_border(p, spec.accent_hex)

    def add_bullet(text: str) -> None:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.22)
        p.paragraph_format.first_line_indent = Inches(-0.14)
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1.8)
        p.paragraph_format.line_spacing = 1.12
        rb = p.add_run("• ")
        _set_run_font(rb, spec.font_docx, spec.body_size_pt, bold=True, color=accent)
        rt = p.add_run(text.strip())
        _set_run_font(rt, spec.font_docx, spec.body_size_pt, color=body_color)

    # ---- Contact block (plain paragraphs in main body, NEVER in header!) ----
    c = structured.contact
    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    name_p.paragraph_format.space_before = Pt(0)
    name_p.paragraph_format.space_after = Pt(2)
    rn = name_p.add_run(c.full_name or "Candidate Name")
    _set_run_font(rn, spec.font_docx, spec.name_size_pt, bold=True, color=accent)

    contact_parts = [p for p in [c.location, c.phone, c.email, c.linkedin, c.github, c.portfolio] if p]
    if contact_parts:
        cp = doc.add_paragraph()
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(6)
        rc = cp.add_run(" | ".join(contact_parts))
        _set_run_font(rc, spec.font_docx, max(8.75, spec.body_size_pt - 0.75), color=muted_color)

    def render_summary():
        if structured.summary:
            add_section_heading("Professional Summary")
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.15
            r = p.add_run(structured.summary.strip())
            _set_run_font(r, spec.font_docx, spec.body_size_pt, color=body_color)

    def render_skills():
        cats = structured.categorized_skills
        if not cats and structured.skills:
            cats = categorize_skills_deterministic(structured.skills)
        if cats:
            add_section_heading("Technical Skills")
            for cat in cats:
                if not cat.skills:
                    continue
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.12
                rl = p.add_run(f"{cat.category}: ")
                _set_run_font(rl, spec.font_docx, spec.body_size_pt, bold=True, color=body_color)
                rv = p.add_run(", ".join(cat.skills))
                _set_run_font(rv, spec.font_docx, spec.body_size_pt, color=body_color)

    def render_experience():
        if structured.experience:
            add_section_heading("Professional Experience")
            for exp in structured.experience:
                hp = doc.add_paragraph()
                hp.paragraph_format.space_before = Pt(6)
                hp.paragraph_format.space_after = Pt(1.5)
                hp.paragraph_format.keep_with_next = True
                header_segs = [s for s in [exp.title, exp.company, exp.location] if s]
                r_title = hp.add_run(" | ".join(header_segs))
                _set_run_font(r_title, spec.font_docx, spec.body_size_pt + 0.25, bold=True, color=accent)
                if exp.dates_raw:
                    r_dates = hp.add_run(f" | {exp.dates_raw}")
                    _set_run_font(r_dates, spec.font_docx, spec.body_size_pt - 0.25, italic=True, color=muted_color)
                for b in exp.bullets:
                    add_bullet(b)

    def render_projects():
        if structured.projects:
            add_section_heading("Projects")
            for proj in structured.projects:
                pp = doc.add_paragraph()
                pp.paragraph_format.space_before = Pt(4)
                pp.paragraph_format.space_after = Pt(1)
                pp.paragraph_format.keep_with_next = True
                rp = pp.add_run(proj.name)
                _set_run_font(rp, spec.font_docx, spec.body_size_pt, bold=True, color=accent)
                if proj.description:
                    pd = doc.add_paragraph()
                    pd.paragraph_format.space_after = Pt(1)
                    rd = pd.add_run(proj.description)
                    _set_run_font(rd, spec.font_docx, spec.body_size_pt, color=body_color)
                for b in proj.bullets:
                    add_bullet(b)

    def render_education():
        if structured.education:
            add_section_heading("Education")
            for ed in structured.education:
                ep = doc.add_paragraph()
                ep.paragraph_format.space_before = Pt(2)
                ep.paragraph_format.space_after = Pt(2)
                segs = [s for s in [ed.degree, ed.institution, ed.dates_raw] if s]
                re_ = ep.add_run(" | ".join(segs))
                _set_run_font(re_, spec.font_docx, spec.body_size_pt, color=body_color)

    def render_certifications():
        if structured.certifications:
            add_section_heading("Certifications")
            for cert in structured.certifications:
                add_bullet(cert)

    def render_achievements():
        if structured.achievements:
            add_section_heading("Achievements")
            for ach in structured.achievements:
                add_bullet(ach)

    # Order sections according to selected resume format style
    render_summary()
    if format_style == ResumeFormatStyle.FUNCTIONAL:
        render_skills()
        render_projects()
        render_achievements()
        render_experience()
    elif format_style == ResumeFormatStyle.COMBINATION:
        render_skills()
        render_experience()
        render_projects()
        render_achievements()
    else:  # Default reverse-chronological
        render_skills()
        render_experience()
        render_projects()
        render_education()
        render_certifications()
        render_achievements()
        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()

    render_education()
    render_certifications()
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
