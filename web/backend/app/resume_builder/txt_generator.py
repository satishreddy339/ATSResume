"""Plain-text resume representation for ATS parsing validation."""
from __future__ import annotations

from app.ai_providers.orchestrator import categorize_skills_deterministic
from app.models.schemas import ResumeFormatStyle, StructuredResume


def generate_txt(
    structured: StructuredResume,
    format_style: ResumeFormatStyle = ResumeFormatStyle.CHRONOLOGICAL,
) -> str:
    lines: list[str] = []
    c = structured.contact
    lines.append(c.full_name or "Candidate Name")
    contact_parts = [p for p in [c.location, c.phone, c.email, c.linkedin, c.github, c.portfolio] if p]
    if contact_parts:
        lines.append(" | ".join(contact_parts))
    lines.append("")

    def add_summary():
        if structured.summary:
            lines.append("PROFESSIONAL SUMMARY")
            lines.append(structured.summary.strip())
            lines.append("")

    def add_skills():
        cats = structured.categorized_skills or (categorize_skills_deterministic(structured.skills) if structured.skills else [])
        if cats:
            lines.append("TECHNICAL SKILLS")
            for cat in cats:
                if cat.skills:
                    lines.append(f"{cat.category}: {', '.join(cat.skills)}")
            lines.append("")

    def add_experience():
        if structured.experience:
            lines.append("PROFESSIONAL EXPERIENCE")
            for exp in structured.experience:
                segs = [s for s in [exp.title, exp.company, exp.location, exp.dates_raw] if s]
                lines.append(" | ".join(segs))
                for b in exp.bullets:
                    lines.append(f"- {b.strip()}")
                lines.append("")

    def add_projects():
        if structured.projects:
            lines.append("PROJECTS")
            for proj in structured.projects:
                lines.append(proj.name)
                if proj.description:
                    lines.append(proj.description)
                for b in proj.bullets:
                    lines.append(f"- {b.strip()}")
                lines.append("")

    def add_education():
        if structured.education:
            lines.append("EDUCATION")
            for ed in structured.education:
                segs = [s for s in [ed.degree, ed.institution, ed.dates_raw] if s]
                lines.append(" | ".join(segs))
            lines.append("")

    def add_certifications():
        if structured.certifications:
            lines.append("CERTIFICATIONS")
            for cert in structured.certifications:
                lines.append(f"- {cert.strip()}")
            lines.append("")

    def add_achievements():
        if structured.achievements:
            lines.append("ACHIEVEMENTS")
            for ach in structured.achievements:
                lines.append(f"- {ach.strip()}")
            lines.append("")

    add_summary()
    if format_style == ResumeFormatStyle.FUNCTIONAL:
        add_skills(); add_projects(); add_achievements(); add_experience(); add_education(); add_certifications()
    elif format_style == ResumeFormatStyle.COMBINATION:
        add_skills(); add_experience(); add_projects(); add_achievements(); add_education(); add_certifications()
    else:
        add_skills(); add_experience(); add_projects(); add_education(); add_certifications(); add_achievements()

    return "\n".join(lines).strip() + "\n"
