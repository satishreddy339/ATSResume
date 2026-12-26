"""Transparent weighted ATS scoring engine orchestrator."""
from __future__ import annotations

import uuid

from app.ats_engine.formatting_checker import check_formatting
from app.ats_engine.keyword_engine import build_keyword_and_matrix
from app.ats_engine.parsing_checker import check_parsing
from app.ats_engine.profiles import evaluate_ats_profiles
from app.ats_engine.simulator import build_parsing_simulation, evaluate_achievements
from app.models.schemas import (
    ATSAnalysisReport,
    JobDescriptionAnalysis,
    ParsedResumeDocument,
    ScoreDimension,
    ScoringWeights,
    utc_now_iso,
)


def _normalize_weights(w: ScoringWeights) -> ScoringWeights:
    total = w.parsing + w.formatting + w.keywords + w.skills + w.experience + w.achievements + w.readability
    if total <= 0:
        return ScoringWeights()
    return ScoringWeights(
        parsing=round(w.parsing / total, 4),
        formatting=round(w.formatting / total, 4),
        keywords=round(w.keywords / total, 4),
        skills=round(w.skills / total, 4),
        experience=round(w.experience / total, 4),
        achievements=round(w.achievements / total, 4),
        readability=round(w.readability / total, 4),
    )


def _compute_experience_relevance(doc: ParsedResumeDocument, jd: JobDescriptionAnalysis | None) -> tuple[float, str]:
    exp_years = doc.structured.estimated_years_experience
    if not jd:
        if doc.structured.experience:
            return 78.0, f"Detected {len(doc.structured.experience)} experience role(s)" + (f" (~{exp_years} yrs)." if exp_years else ".")
        return 30.0, "No structured experience entries detected."

    score = 65.0
    notes: list[str] = []
    if jd.min_years_experience and exp_years is not None:
        if exp_years >= jd.min_years_experience:
            score += 22.0
            notes.append(f"Estimated {exp_years} yrs meets {jd.min_years_experience}+ yr target.")
        elif exp_years >= jd.min_years_experience * 0.8:
            score += 12.0
            notes.append(f"Estimated {exp_years} yrs is close to {jd.min_years_experience}+ yr target.")
        else:
            score -= 10.0
            notes.append(f"Estimated {exp_years} yrs is below {jd.min_years_experience}+ yr target.")
    elif exp_years is not None:
        score += 15.0
        notes.append(f"Estimated {exp_years} yrs experience.")

    # Check domain/role term overlap in job titles & experience text
    title_words = {w.lower() for w in jd.title.split() if len(w) > 3 and w.lower() not in {"with", "from", "and", "the", "for"}}
    exp_blob = " ".join(
        f"{e.title} {e.company} " + " ".join(e.bullets) for e in doc.structured.experience
    ).lower()
    if title_words:
        hits = sum(1 for w in title_words if w in exp_blob)
        overlap = hits / len(title_words)
        score += overlap * 13.0
        notes.append(f"Role-title overlap: {hits}/{len(title_words)} key terms in experience.")

    return round(max(10.0, min(100.0, score)), 1), " ".join(notes) or "Experience evaluated against JD."


def _compute_readability(doc: ParsedResumeDocument) -> tuple[float, str]:
    text = doc.source_text or ""
    score = 88.0
    notes: list[str] = []
    if not doc.structured.summary:
        score -= 10.0
        notes.append("Missing summary.")
    bullets = [b for e in doc.structured.experience for b in e.bullets]
    if bullets:
        avg_words = sum(len(b.split()) for b in bullets) / len(bullets)
        if avg_words > 34:
            score -= 12.0
            notes.append(f"Average bullet length is high ({avg_words:.0f} words).")
        elif 10 <= avg_words <= 28:
            score += 6.0
            notes.append(f"Crisp average bullet length ({avg_words:.0f} words).")
    if doc.structured.categorized_skills:
        score += 4.0
        notes.append("Skills are grouped into categories.")
    if doc.metadata.has_multiple_columns or doc.metadata.has_tables:
        score -= 10.0
        notes.append("Complex layout lowers rapid recruiter scannability.")
    if len(text) < 500:
        score -= 18.0
        notes.append("Very sparse content.")
    return round(max(10.0, min(100.0, score)), 1), " ".join(notes) or "Readable structure and length."


def run_ats_analysis(
    doc: ParsedResumeDocument,
    jd: JobDescriptionAnalysis | None = None,
    weights: ScoringWeights | None = None,
) -> ATSAnalysisReport:
    w = _normalize_weights(weights or ScoringWeights())

    fmt_issues, fmt_score = check_formatting(doc.source_text, doc.metadata, doc.structured)
    parse_issues, parse_score = check_parsing(doc.structured, doc.source_text)
    all_issues = parse_issues + fmt_issues

    profiles = evaluate_ats_profiles(doc.metadata, doc.structured, all_issues)
    sim = build_parsing_simulation(doc.structured, doc.metadata, doc.plain_text_preview)
    ach_findings, ach_score = evaluate_achievements(doc.structured)

    density = None
    matrix = []
    if jd is not None:
        density, matrix, kw_score, sk_score = build_keyword_and_matrix(doc.structured, doc.source_text, jd)
    else:
        kw_score = 50.0
        sk_score = min(100.0, 40.0 + len(doc.structured.skills) * 2.5) if doc.structured.skills else 25.0

    exp_score, exp_note = _compute_experience_relevance(doc, jd)
    read_score, read_note = _compute_readability(doc)

    dimensions = [
        ScoreDimension(
            key="parsing",
            label="ATS Parsing Compatibility",
            score=parse_score,
            weight=w.parsing,
            weighted_contribution=round(parse_score * w.parsing, 2),
            explanation=f"Evaluated contact extraction, headings, experience, dates, skills, and education ({len(parse_issues)} issue(s)).",
            confidence="high" if not doc.metadata.ocr_used else "medium",
        ),
        ScoreDimension(
            key="formatting",
            label="Formatting Compatibility",
            score=fmt_score,
            weight=w.formatting,
            weighted_contribution=round(fmt_score * w.formatting, 2),
            explanation=f"Inspected columns, tables, text boxes, headers/footers, images, fonts, bullets, and encoding ({len(fmt_issues)} issue(s)).",
            confidence="high",
        ),
        ScoreDimension(
            key="keywords",
            label="Keyword Alignment",
            score=kw_score,
            weight=w.keywords,
            weighted_contribution=round(kw_score * w.keywords, 2),
            explanation=(
                f"Matched {density.matched_count}/{density.total_jd_keywords} JD keywords ({density.exact_match_count} exact, {density.semantic_match_count} semantic, {density.missing_count} missing)."
                if density
                else "No target job description provided yet; using neutral baseline (50/100). Add a JD for targeted alignment."
            ),
            confidence="high" if jd else "low",
        ),
        ScoreDimension(
            key="skills",
            label="Skills Alignment",
            score=sk_score,
            weight=w.skills,
            weighted_contribution=round(sk_score * w.skills, 2),
            explanation=(
                "Measures technical skill match weighted by whether skills are supported inside experience/project bullets."
                if jd
                else f"Detected {len(doc.structured.skills)} unique skills without a target JD."
            ),
            confidence="high" if jd else "low",
        ),
        ScoreDimension(
            key="experience",
            label="Experience Relevance",
            score=exp_score,
            weight=w.experience,
            weighted_contribution=round(exp_score * w.experience, 2),
            explanation=exp_note,
            confidence="medium" if doc.structured.estimated_years_experience else "low",
        ),
        ScoreDimension(
            key="achievements",
            label="Achievement Quality",
            score=ach_score,
            weight=w.achievements,
            weighted_contribution=round(ach_score * w.achievements, 2),
            explanation=f"Evaluated action verbs, passive phrasing, conciseness, and verified outcome indicators ({len(ach_findings)} suggestion(s)).",
            confidence="medium",
        ),
        ScoreDimension(
            key="readability",
            label="Recruiter Readability",
            score=read_score,
            weight=w.readability,
            weighted_contribution=round(read_score * w.readability, 2),
            explanation=read_note,
            confidence="high",
        ),
    ]

    overall = round(sum(d.weighted_contribution for d in dimensions), 1)
    confidence = "high"
    if doc.metadata.ocr_used or doc.metadata.is_image_only_pdf:
        confidence = "low"
    elif jd is None:
        confidence = "medium"

    limitations = [
        "Compatibility profiles model common parsing practices, not proprietary vendor internals of Workday, Greenhouse, Lever, or others.",
        "Scores do NOT guarantee interviews or passing any specific employer's screening rules.",
        "Semantic matching uses a transparent synonym table locally; enable an AI provider with consent for deeper contextual comparison.",
    ]
    if doc.metadata.ocr_used:
        limitations.append("OCR was used to extract text; verify names, dates, and emails manually for OCR typos.")
    if jd is None:
        limitations.append("No target job description was attached, so keyword/skills scores are baseline estimates.")

    return ATSAnalysisReport(
        id=str(uuid.uuid4()),
        resume_id=doc.id,
        job_id=jd.id if jd else None,
        overall_score=min(100.0, max(0.0, overall)),
        confidence_level=confidence,  # type: ignore[arg-type]
        dimensions=dimensions,
        weights_used=w,
        issues=all_issues,
        ats_profiles=profiles,
        keyword_density=density,
        requirement_matrix=matrix,
        parsing_simulation=sim,
        plain_text_preview=doc.plain_text_preview,
        achievement_findings=ach_findings,
        limitations=limitations,
        created_at=utc_now_iso(),
    )
