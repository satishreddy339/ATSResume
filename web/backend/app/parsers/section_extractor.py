"""Deterministic structured resume section & entity extractor (runs 100% offline)."""
from __future__ import annotations

import re
from datetime import datetime

from app.models.schemas import (
    ContactInfo,
    EducationItem,
    ExperienceItem,
    ProjectItem,
    SkillCategory,
    StructuredResume,
)

# Canonical section header patterns
SECTION_PATTERNS: dict[str, list[str]] = {
    "summary": [
        "professional summary", "summary", "executive summary", "career summary",
        "profile", "objective", "career objective", "about me", "professional profile",
        "career profile", "professional snapshot", "overview", "professional overview",
        "profile summary", "brief summary",
    ],
    "skills": [
        "technical skills", "skills", "core competencies", "key skills",
        "technologies", "tech stack", "skills & expertise", "areas of expertise",
        "competencies", "tools & technologies", "technical expertise", "skill set",
        "core skills", "skills summary", "tools & platforms", "technical stack",
        "it skills", "technical proficiencies", "key technologies", "expertise",
    ],
    "experience": [
        "professional experience", "work experience", "experience", "employment history",
        "work history", "career history", "relevant experience", "employment details",
        "experience summary", "professional background", "career experience",
    ],
    "projects": [
        "projects", "key projects", "selected projects", "technical projects",
        "notable projects", "project experience", "major projects", "academic projects",
    ],
    "education": [
        "education", "academic background", "academics", "qualifications",
        "educational qualifications", "academic qualifications", "educational background",
        "education & training", "degrees",
    ],
    "certifications": [
        "certifications", "certificates", "licenses & certifications", "credentials",
        "professional certifications", "licenses", "certifications & training",
        "technical certifications", "courses & certifications",
    ],
    "achievements": [
        "achievements", "accomplishments", "awards", "honors & awards",
        "awards & recognition", "key achievements", "recognition", "honors",
        "notable achievements", "awards and achievements",
    ],
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{2,5}\)?[\s\-]?)?\d{3,5}[\s\-]\d{4,5}|\+\d{10,13}")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_]+/?", re.IGNORECASE)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9\-_]+/?", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s|;,]+", re.IGNORECASE)

DATE_RANGE_RE = re.compile(
    r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{1,2}/\d{4}|\b(?:19|20)\d{2}\b)"
    r"\s*(?:[-–—]|to)\s*"
    r"(Present|Current|Now|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{1,2}/\d{4}|\b(?:19|20)\d{2}\b)",
    re.IGNORECASE,
)

BULLET_PREFIX_RE = re.compile(r"^\s*(?:[•\-*–—·▪▸►➤➢✓✔★☆◆◇■□●○◉◎→⇒❖✦✧]|\d+\.)\s+")

MONTH_MAP = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12,
}


def _match_heading(line: str) -> tuple[str | None, str]:
    clean = re.sub(r"[:\s\-–—_|]+$", "", line.strip()).strip()
    if not clean or len(clean) > 48:
        return None, ""
    lower = clean.lower()
    # Strip leading numbering like "1. Experience"
    lower = re.sub(r"^\d+[\.\)]\s*", "", lower)
    for canonical, aliases in SECTION_PATTERNS.items():
        if lower in aliases:
            return canonical, clean
    return None, ""


def _parse_contact(header_lines: list[str], full_text: str) -> ContactInfo:
    block = "\n".join(header_lines[:10]) if header_lines else full_text[:600]
    contact = ContactInfo()

    email_m = EMAIL_RE.search(block) or EMAIL_RE.search(full_text)
    if email_m:
        contact.email = email_m.group(0)

    phone_m = PHONE_RE.search(block) or PHONE_RE.search(full_text)
    if phone_m:
        contact.phone = phone_m.group(0).strip()

    li_m = LINKEDIN_RE.search(block) or LINKEDIN_RE.search(full_text)
    if li_m:
        contact.linkedin = li_m.group(0)

    gh_m = GITHUB_RE.search(block) or GITHUB_RE.search(full_text)
    if gh_m:
        contact.github = gh_m.group(0)

    for ln in header_lines[:6]:
        s = ln.strip()
        if not s:
            continue
        if EMAIL_RE.search(s) or LINKEDIN_RE.search(s) or GITHUB_RE.search(s) or URL_RE.search(s):
            # Look for location inside pipe-separated contact line
            parts = [p.strip() for p in re.split(r"[|•·]", s) if p.strip()]
            for p in parts:
                if not EMAIL_RE.search(p) and not PHONE_RE.search(p) and not LINKEDIN_RE.search(p) and not GITHUB_RE.search(p):
                    if not contact.location and 2 < len(p) <= 50 and not re.search(r"\d{4}", p):
                        contact.location = p
            continue
        if not contact.full_name and 2 <= len(s.split()) <= 5 and len(s) <= 55:
            if not re.search(r"\d", s) and not _match_heading(s)[0]:
                contact.full_name = s.title() if s.isupper() else s
        elif not contact.location and re.search(r",|\bIndia\b|\bUSA\b|\bUK\b|\bCanada\b|\bGermany\b|\bSingapore\b|\bRemote\b", s, re.IGNORECASE):
            parts = [p.strip() for p in re.split(r"[|•·]", s) if p.strip()]
            for p in parts:
                if not PHONE_RE.search(p) and not EMAIL_RE.search(p) and len(p) <= 50:
                    contact.location = p
                    break

    return contact


def _split_skills(text: str) -> tuple[list[str], list[SkillCategory]]:
    all_skills: list[str] = []
    seen: set[str] = set()
    categories: list[SkillCategory] = []

    for raw_line in text.splitlines():
        line = BULLET_PREFIX_RE.sub("", raw_line.strip())
        if not line:
            continue
        cat_name = "Other Technical Skills"
        skills_part = line
        if ":" in line:
            left, right = line.split(":", 1)
            if 1 < len(left.strip()) <= 45 and right.strip():
                cat_name = left.strip()
                skills_part = right.strip()

        # Split by comma or pipe outside parentheses
        tokens = [t.strip().strip(".;") for t in re.split(r"[,;|](?![^()]*\))", skills_part)]
        cat_items: list[str] = []
        for tok in tokens:
            if not tok or len(tok) > 65:
                continue
            # Also extract items inside parentheses like "AWS (EKS, IAM, VPC)" -> keep both parent & items cleanly
            paren_m = re.match(r"^([^(]+)\(([^)]+)\)$", tok)
            if paren_m:
                base = paren_m.group(1).strip()
                inners = [i.strip() for i in paren_m.group(2).split(",") if i.strip()]
                for cand in [base, *inners]:
                    if cand and cand.lower() not in seen:
                        seen.add(cand.lower())
                        all_skills.append(cand)
                        cat_items.append(cand)
            else:
                if tok.lower() not in seen:
                    seen.add(tok.lower())
                    all_skills.append(tok)
                    cat_items.append(tok)

        if cat_items:
            categories.append(SkillCategory(category=cat_name, skills=cat_items))

    return all_skills, categories


def _parse_date_to_month_year(raw: str) -> tuple[int, int] | None:
    s = raw.strip().lower()
    if s in {"present", "current", "now"}:
        now = datetime.now()
        return now.year, now.month
    m = re.match(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+(\d{4})", s)
    if m:
        return int(m.group(2)), MONTH_MAP.get(m.group(1), 1)
    m2 = re.match(r"(\d{1,2})/(\d{4})", s)
    if m2:
        return int(m2.group(2)), min(12, max(1, int(m2.group(1))))
    m3 = re.match(r"((?:19|20)\d{2})", s)
    if m3:
        return int(m3.group(1)), 1
    return None


def _parse_experience(text: str) -> tuple[list[ExperienceItem], float | None]:
    items: list[ExperienceItem] = []
    current: ExperienceItem | None = None
    total_months_ranges: list[tuple[int, int]] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        is_bullet = bool(BULLET_PREFIX_RE.match(raw_line))
        date_m = DATE_RANGE_RE.search(line)

        if not is_bullet and date_m and (len(line) <= 130 or "|" in line):
            if current:
                items.append(current)
            dates_raw = date_m.group(0).strip()
            start_str, end_str = date_m.group(1).strip(), date_m.group(2).strip()
            sm = _parse_date_to_month_year(start_str)
            em = _parse_date_to_month_year(end_str)
            if sm and em:
                s_idx = sm[0] * 12 + sm[1]
                e_idx = em[0] * 12 + em[1]
                if e_idx >= s_idx:
                    total_months_ranges.append((s_idx, e_idx))

            # Remove date segment to parse title & company
            leftover = (line[:date_m.start()] + line[date_m.end():]).strip(" |–—-,")
            parts = [p.strip() for p in re.split(r"\s*[|•]\s*|\s+at\s+", leftover) if p.strip()]
            title = parts[0] if parts else ""
            company = parts[1] if len(parts) >= 2 else ""
            location = parts[2] if len(parts) >= 3 else ""
            current = ExperienceItem(
                title=title,
                company=company,
                location=location,
                start_date=start_str,
                end_date=end_str,
                dates_raw=dates_raw,
            )
            continue

        if is_bullet:
            bullet_txt = BULLET_PREFIX_RE.sub("", line).strip()
            if current is None:
                current = ExperienceItem(title="Unspecified Role", company="")
            if bullet_txt:
                current.bullets.append(bullet_txt)
        elif current is not None and not current.company and len(line) <= 90 and not line.endswith("."):
            current.company = line
        elif current is not None and len(line) > 35:
            # Wrapped bullet continuation or un-bulleted responsibility line
            if current.bullets and line[0].islower():
                current.bullets[-1] = f"{current.bullets[-1]} {line}"
            else:
                current.bullets.append(line)
        else:
            # Possible standalone header line before a date line
            if current is not None and current.bullets:
                items.append(current)
                current = None
            parts = [p.strip() for p in re.split(r"\s*[|•]\s*", line) if p.strip()]
            if parts:
                current = ExperienceItem(
                    title=parts[0],
                    company=parts[1] if len(parts) >= 2 else "",
                    location=parts[2] if len(parts) >= 3 else "",
                )

    if current:
        items.append(current)

    # Merge overlapping date intervals to estimate total years of experience
    est_years: float | None = None
    if total_months_ranges:
        sorted_r = sorted(total_months_ranges)
        merged: list[tuple[int, int]] = [sorted_r[0]]
        for s, e in sorted_r[1:]:
            ps, pe = merged[-1]
            if s <= pe:
                merged[-1] = (ps, max(pe, e))
            else:
                merged.append((s, e))
        total_m = sum(e - s + 1 for s, e in merged)
        est_years = round(total_m / 12.0, 1)

    return items, est_years


def _parse_education(text: str) -> list[EducationItem]:
    items: list[EducationItem] = []
    for raw_line in text.splitlines():
        line = BULLET_PREFIX_RE.sub("", raw_line.strip())
        if not line:
            continue
        date_m = DATE_RANGE_RE.search(line) or re.search(r"\b(?:19|20)\d{2}\b", line)
        dates_raw = date_m.group(0).strip() if date_m else ""
        cleaned = line.replace(dates_raw, "").strip(" |,-–—") if dates_raw else line
        parts = [p.strip() for p in re.split(r"\s*[|•]\s*", cleaned) if p.strip()]
        if not parts:
            continue
        degree = parts[0]
        institution = parts[1] if len(parts) >= 2 else ""
        items.append(EducationItem(degree=degree, institution=institution, dates_raw=dates_raw))
    return items


def _parse_projects(text: str) -> list[ProjectItem]:
    projects: list[ProjectItem] = []
    current: ProjectItem | None = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if BULLET_PREFIX_RE.match(raw_line):
            b = BULLET_PREFIX_RE.sub("", line).strip()
            if current is None:
                current = ProjectItem(name="Project")
            current.bullets.append(b)
        else:
            if current:
                projects.append(current)
            current = ProjectItem(name=line)
    if current:
        projects.append(current)
    return projects


def _parse_simple_list(text: str) -> list[str]:
    out: list[str] = []
    for raw_line in text.splitlines():
        line = BULLET_PREFIX_RE.sub("", raw_line.strip()).strip()
        if line:
            out.append(line)
    return out


def extract_structured_resume(text: str) -> StructuredResume:
    lines = text.splitlines()
    header_lines: list[str] = []
    sections: dict[str, list[str]] = {}
    detected_headings: list[str] = []
    current_section: str | None = None

    for line in lines:
        canonical, original_heading = _match_heading(line)
        if canonical:
            current_section = canonical
            detected_headings.append(original_heading)
            sections.setdefault(canonical, [])
            continue
        if current_section is None:
            header_lines.append(line)
        else:
            sections[current_section].append(line)

    raw_sections = {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}
    contact = _parse_contact(header_lines, text)
    summary = " ".join(l.strip() for l in sections.get("summary", []) if l.strip())
    skills, categorized = _split_skills(raw_sections.get("skills", ""))
    # Fallback: if no explicit Skills heading parsed, extract ONLY technologies literally present in text
    if not skills and text.strip():
        from app.ats_engine.jd_analyzer import TECH_TAXONOMY
        seen_fb: set[str] = set()
        fb_cats: list[SkillCategory] = []
        for cat_name, terms in TECH_TAXONOMY.items():
            matched: list[str] = []
            for term in terms:
                pat = r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])"
                if re.search(pat, text, re.IGNORECASE) and term.lower() not in seen_fb:
                    seen_fb.add(term.lower())
                    skills.append(term)
                    matched.append(term)
            if matched:
                fb_cats.append(SkillCategory(category=cat_name, skills=matched))
        if fb_cats:
            categorized = fb_cats

    experience, est_years = _parse_experience(raw_sections.get("experience", ""))
    projects = _parse_projects(raw_sections.get("projects", ""))
    education = _parse_education(raw_sections.get("education", ""))
    certifications = _parse_simple_list(raw_sections.get("certifications", ""))
    achievements = _parse_simple_list(raw_sections.get("achievements", ""))

    # Fallback: check summary for explicit years of experience mention
    if est_years is None:
        ym = re.search(r"(\d+(?:\.\d+)?)\+?\s*years?\s+(?:of\s+)?experience", text, re.IGNORECASE)
        if ym:
            try:
                est_years = float(ym.group(1))
            except ValueError:
                pass

    return StructuredResume(
        contact=contact,
        summary=summary,
        skills=skills,
        categorized_skills=categorized,
        experience=experience,
        projects=projects,
        education=education,
        certifications=certifications,
        achievements=achievements,
        detected_headings=detected_headings,
        raw_sections=raw_sections,
        estimated_years_experience=est_years,
    )
