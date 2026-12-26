"""Factual Integrity Engine comparing original master resume vs generated/edited resume."""
from __future__ import annotations

import re

from app.ats_engine.jd_analyzer import TECH_TAXONOMY
from app.models.schemas import IntegrityFlag, IntegrityReport, IssueSeverity, StructuredResume

METRIC_NUMBER_RE = re.compile(r"(?:\$\s*\d+(?:[.,]\d+)?\s*[KMB]?|\b\d+(?:\.\d+)?\s*%|\b\d+(?:\.\d+)?x\b)", re.IGNORECASE)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip()).lower()


def _flatten_resume_text(r: StructuredResume) -> str:
    parts = [r.summary, " ".join(r.skills), " ".join(r.certifications), " ".join(r.achievements)]
    for e in r.experience:
        parts.extend([e.title, e.company, e.dates_raw, " ".join(e.bullets)])
    for p in r.projects:
        parts.extend([p.name, p.description, " ".join(p.bullets)])
    for ed in r.education:
        parts.extend([ed.degree, ed.institution, ed.dates_raw])
    return "\n".join(parts)


def check_factual_integrity(
    original: StructuredResume,
    candidate: StructuredResume,
    original_source_text: str = "",
) -> IntegrityReport:
    flags: list[IntegrityFlag] = []
    orig_blob = (original_source_text + "\n" + _flatten_resume_text(original)).lower()
    cand_blob = _flatten_resume_text(candidate)

    # 1. Experience count / removed roles
    if len(candidate.experience) < len(original.experience):
        flags.append(IntegrityFlag(
            severity=IssueSeverity.HIGH,
            category="removed_experience",
            field="experience",
            original_value=f"{len(original.experience)} roles",
            new_value=f"{len(candidate.experience)} roles",
            message=f"Generated resume has fewer roles ({len(candidate.experience)}) than master resume ({len(original.experience)}).",
        ))

    # 2. Check companies, job titles, and employment dates
    for idx, orig_exp in enumerate(original.experience):
        if idx >= len(candidate.experience):
            flags.append(IntegrityFlag(
                severity=IssueSeverity.HIGH,
                category="removed_experience",
                field=f"experience[{idx}]",
                original_value=f"{orig_exp.title} | {orig_exp.company}",
                message=f"Original role '{orig_exp.title}' at '{orig_exp.company}' is missing.",
            ))
            continue
        new_exp = candidate.experience[idx]
        if orig_exp.company and _norm(orig_exp.company) != _norm(new_exp.company):
            flags.append(IntegrityFlag(
                severity=IssueSeverity.CRITICAL,
                category="changed_company",
                field=f"experience[{idx}].company",
                original_value=orig_exp.company,
                new_value=new_exp.company,
                message=f"Company name changed from '{orig_exp.company}' to '{new_exp.company}'.",
            ))
        if orig_exp.title and _norm(orig_exp.title) != _norm(new_exp.title):
            flags.append(IntegrityFlag(
                severity=IssueSeverity.HIGH,
                category="changed_title",
                field=f"experience[{idx}].title",
                original_value=orig_exp.title,
                new_value=new_exp.title,
                message=f"Job title changed from '{orig_exp.title}' to '{new_exp.title}'. Verify explicit user approval.",
            ))
        if orig_exp.dates_raw and _norm(orig_exp.dates_raw) != _norm(new_exp.dates_raw):
            flags.append(IntegrityFlag(
                severity=IssueSeverity.CRITICAL,
                category="changed_dates",
                field=f"experience[{idx}].dates_raw",
                original_value=orig_exp.dates_raw,
                new_value=new_exp.dates_raw,
                message=f"Employment dates altered from '{orig_exp.dates_raw}' to '{new_exp.dates_raw}'.",
            ))

    # 3. Check education integrity
    orig_edu_set = {_norm(f"{e.degree} {e.institution}") for e in original.education}
    for ed in candidate.education:
        key = _norm(f"{ed.degree} {ed.institution}")
        if key and original.education and key not in orig_edu_set:
            # Check loose match on institution + degree core words
            if _norm(ed.institution) not in orig_blob:
                flags.append(IntegrityFlag(
                    severity=IssueSeverity.CRITICAL,
                    category="altered_education",
                    field="education",
                    new_value=f"{ed.degree} | {ed.institution}",
                    message=f"Education entry '{ed.degree} | {ed.institution}' was not found in the original resume.",
                ))

    # 4. Invented certifications
    orig_certs_low = {_norm(c) for c in original.certifications}
    for cert in candidate.certifications:
        if _norm(cert) not in orig_certs_low and _norm(cert) not in orig_blob:
            flags.append(IntegrityFlag(
                severity=IssueSeverity.CRITICAL,
                category="invented_certification",
                field="certifications",
                new_value=cert,
                message=f"Certification '{cert}' does not appear in the original master resume.",
            ))

    # 5. Unsupported metrics / percentages / dollar savings
    orig_metrics = {m.group(0).lower().replace(" ", "") for m in METRIC_NUMBER_RE.finditer(original_source_text + " " + _flatten_resume_text(original))}
    for m in METRIC_NUMBER_RE.finditer(cand_blob):
        val = m.group(0)
        norm_val = val.lower().replace(" ", "")
        if norm_val not in orig_metrics:
            flags.append(IntegrityFlag(
                severity=IssueSeverity.CRITICAL,
                category="unsupported_metric",
                field="experience/summary",
                new_value=val,
                message=f"Potential fabricated metric '{val}' was not present in your original resume.",
            ))

    # 6. Unsupported technical skills added from taxonomy
    cand_low = cand_blob.lower()
    for _, terms in TECH_TAXONOMY.items():
        for term in terms:
            if len(term) <= 2:
                continue
            pat = r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])"
            if re.search(pat, cand_low, re.I) and not re.search(pat, orig_blob, re.I):
                flags.append(IntegrityFlag(
                    severity=IssueSeverity.HIGH,
                    category="unsupported_skill",
                    field="skills/content",
                    new_value=term,
                    message=f"Technology/keyword '{term}' appears in generated content but NOT in the original resume.",
                ))

    critical_count = sum(1 for f in flags if f.severity == IssueSeverity.CRITICAL)
    high_count = sum(1 for f in flags if f.severity == IssueSeverity.HIGH)
    score = max(0.0, 100.0 - critical_count * 25.0 - high_count * 12.0)
    passed = critical_count == 0 and high_count == 0

    summary = (
        "All factual integrity checks passed: companies, titles, dates, education, certifications, skills, and metrics match the master resume."
        if passed
        else f"Flagged {len(flags)} factual integrity item(s) ({critical_count} critical, {high_count} high). Review before exporting."
    )
    return IntegrityReport(passed=passed, score=round(score, 1), flags=flags[:40], summary=summary)
