"""ATS parsing simulator, plain-text diagnostics, and achievement quality analyzer."""
from __future__ import annotations

import re

from app.models.schemas import DocumentMetadata, ParsingSimulation, StructuredResume

PASSIVE_PREFIX_RE = re.compile(
    r"^(?:responsible for|duties included|worked on|helped with|assisted in|involved in|tasked with)\b",
    re.IGNORECASE,
)
STRONG_ACTION_VERBS = {
    "architected", "automated", "built", "configured", "consolidated", "created",
    "delivered", "deployed", "designed", "developed", "engineered", "evaluated",
    "implemented", "integrated", "led", "maintained", "managed", "migrated",
    "modernized", "optimized", "orchestrated", "reduced", "secured", "standardized",
    "streamlined", "supported", "resolved", "established", "executed",
}
METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?%|\$\d+[\d,.]*[KMB]?|\b\d+\s*(?:ms|sec|min|hours|days|clusters|services|accounts|regions|environments|users|teams)\b", re.I)


def build_parsing_simulation(
    structured: StructuredResume,
    metadata: DocumentMetadata,
    plain_text: str,
) -> ParsingSimulation:
    plain_issues: list[str] = []

    if metadata.has_multiple_columns:
        plain_issues.append("Multi-column layout may interleave left and right column lines in plain text.")
    if metadata.has_tables:
        plain_issues.append("Table contents were flattened using '|' separators; verify reading order.")
    if metadata.has_headers_footers:
        plain_issues.append("Header/footer snippets appear separately from body content.")
    if not structured.contact.email:
        plain_issues.append("Contact email missing from extracted plain text.")
    if "\ufffd" in plain_text:
        plain_issues.append("Broken/replacement Unicode characters () detected.")
    if metadata.unusual_bullets:
        plain_issues.append(f"Decorative bullets detected: {' '.join(metadata.unusual_bullets)}.")

    reading_status = "ok"
    if metadata.is_encrypted or (metadata.is_image_only_pdf and not metadata.ocr_used):
        reading_status = "broken"
    elif metadata.has_multiple_columns or metadata.has_text_boxes or metadata.has_tables:
        reading_status = "warning"

    return ParsingSimulation(
        name=structured.contact.full_name,
        email=structured.contact.email,
        phone=structured.contact.phone,
        location=structured.contact.location,
        summary_found=bool(structured.summary),
        experience_entries_count=len(structured.experience),
        companies=[e.company for e in structured.experience if e.company],
        job_titles=[e.title for e in structured.experience if e.title],
        dates_detected=[e.dates_raw for e in structured.experience if e.dates_raw],
        skills_count=len(structured.skills),
        certifications_count=len(structured.certifications),
        education_count=len(structured.education),
        projects_count=len(structured.projects),
        reading_order_status=reading_status,  # type: ignore[arg-type]
        plain_text_issues=plain_issues,
        extracted_sections={
            "headings": structured.detected_headings,
            "estimated_years_experience": structured.estimated_years_experience,
            "has_linkedin": bool(structured.contact.linkedin),
            "has_github": bool(structured.contact.github),
        },
    )


def evaluate_achievements(structured: StructuredResume) -> tuple[list[dict[str, str]], float]:
    """Identify passive phrasing, missing outcomes, weak bullets, and return achievement score."""
    findings: list[dict[str, str]] = []
    bullets: list[tuple[str, str]] = []
    for exp in structured.experience:
        label = f"{exp.title} @ {exp.company}".strip(" @")
        for b in exp.bullets:
            bullets.append((label, b))

    if not bullets:
        return [{"location": "Experience", "type": "missing", "bullet": "", "recommendation": "Add concise achievement-oriented bullet points under each role."}], 35.0

    strong_start = 0
    passive_count = 0
    metric_count = 0
    too_short = 0
    seen_starts: dict[str, int] = {}

    for label, b in bullets:
        words = b.split()
        first = re.sub(r"[^a-zA-Z]", "", words[0]).lower() if words else ""
        seen_starts[first] = seen_starts.get(first, 0) + 1

        if PASSIVE_PREFIX_RE.search(b):
            passive_count += 1
            findings.append({
                "location": label,
                "type": "passive_phrasing",
                "bullet": b,
                "recommendation": "Replace passive lead-in ('Responsible for...', 'Assisted in...') with a strong action verb and clarify the outcome without inventing numbers.",
            })
        elif first in STRONG_ACTION_VERBS:
            strong_start += 1

        if METRIC_RE.search(b):
            metric_count += 1

        if len(words) < 8:
            too_short += 1
            findings.append({
                "location": label,
                "type": "too_brief",
                "bullet": b,
                "recommendation": "Expand with the specific technology used, operational scope, and verified result.",
            })
        elif len(words) > 42:
            findings.append({
                "location": label,
                "type": "too_long",
                "bullet": b,
                "recommendation": "Split or tighten this bullet under 2 lines for recruiter readability.",
            })

    for verb, cnt in seen_starts.items():
        if verb and cnt >= 4:
            findings.append({
                "location": "Experience",
                "type": "repetitive_verb",
                "bullet": f"Bullet starter '{verb}' repeated {cnt} times",
                "recommendation": f"Vary action verbs instead of repeating '{verb}'.",
            })

    n = len(bullets)
    action_ratio = strong_start / n
    metric_ratio = metric_count / n
    passive_penalty = (passive_count / n) * 28.0
    short_penalty = (too_short / n) * 15.0

    # Balanced score: never punishes candidates unfairly for honest absence of synthetic metrics
    score = 48.0 + (action_ratio * 32.0) + min(22.0, metric_ratio * 45.0) - passive_penalty - short_penalty
    return findings[:25], round(max(15.0, min(100.0, score)), 1)
