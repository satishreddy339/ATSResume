"""Keyword alignment, semantic/synonym matching, density analysis, and requirement coverage matrix."""
from __future__ import annotations

import re

from app.models.schemas import (
    JobDescriptionAnalysis,
    JobRequirementItem,
    KeywordDensityItem,
    KeywordDensityReport,
    MatchType,
    StructuredResume,
)

# Conservative semantic equivalence map (strictly legitimate synonyms/abbreviations)
SYNONYM_MAP: dict[str, list[str]] = {
    "argo cd": ["argocd", "argo-cd"],
    "argocd": ["argo cd", "argo-cd"],
    "aws": ["amazon web services"],
    "amazon web services": ["aws"],
    "azure": ["microsoft azure"],
    "gcp": ["google cloud", "google cloud platform"],
    "google cloud": ["gcp", "google cloud platform"],
    "golang": ["go"],
    "go": ["golang"],
    "ci/cd": ["continuous integration", "continuous delivery", "continuous deployment", "cicd", "ci-cd"],
    "kubernetes": ["k8s", "eks", "aks", "gke"],
    "docker": ["containerization", "containers", "containerized"],
    "kong api gateway": ["kong", "kong gateway"],
    "kong": ["kong api gateway"],
    "hashicorp vault": ["vault"],
    "vault": ["hashicorp vault"],
    "elk stack": ["elk", "elasticsearch", "logstash", "kibana"],
    "service mesh": ["istio", "linkerd", "envoy"],
    "infrastructure as code": ["iac", "terraform", "cloudformation", "pulumi", "bicep"],
    "open policy agent": ["opa"],
    "opa": ["open policy agent"],
    "cka": ["certified kubernetes administrator"],
    "cks": ["certified kubernetes security specialist"],
    "oauth2": ["oauth", "oauth 2.0", "jwt"],
    "tls": ["ssl", "tls/mtls", "mtls"],
    "mtls": ["tls/mtls", "mutual tls"],
    "gitlab ci": ["gitlab", "gitlab ci/cd"],
    "github actions": ["github ci", "github workflows"],
    "observability": ["monitoring", "telemetry", "logging", "alerting"],
    "problem-solving": ["problem solving", "troubleshooting", "root cause"],
    "communication": ["documentation", "workshops", "presentations", "runbooks"],
    "mentoring": ["workshops", "enablement", "coaching", "mentored"],
    "stakeholder management": ["stakeholders", "cross-functional", "audit"],
    "collaboration": ["cross-functional", "teams", "partnered"],
    "model governance": ["token logging", "cost monitoring", "llm gateway"],
}

# Related skill families (never claimed as exact match, flagged honestly as related)
RELATED_FAMILIES: list[set[str]] = [
    {"jenkins", "github actions", "gitlab ci", "circleci", "azure devops"},
    {"prometheus", "grafana", "datadog", "dynatrace", "new relic", "elk stack", "splunk", "opentelemetry"},
    {"terraform", "cloudformation", "opentofu", "pulumi", "bicep", "ansible"},
    {"opa", "open policy agent", "kyverno", "checkov", "trivy", "sonarqube"},
    {"istio", "linkerd", "envoy", "nginx"},
    {"kafka", "confluent platform", "rabbitmq"},
    {"mlflow", "kubeflow", "litellm", "vllm", "ray", "sagemaker", "vertex ai"},
    {"pci-dss", "soc 2", "iso 27001", "hipaa", "gdpr"},
]


def _count_term(term: str, text: str) -> int:
    escaped = re.escape(term)
    pattern = r"(?<![A-Za-z0-9])" + escaped + r"(?![A-Za-z0-9])"
    return len(re.findall(pattern, text, re.IGNORECASE))


def _find_evidence_section(term: str, structured: StructuredResume, full_text: str) -> tuple[str, str]:
    # Check experience bullets first (strongest evidence)
    for exp in structured.experience:
        for b in exp.bullets:
            if _count_term(term, b) > 0:
                return f"Experience ({exp.company or exp.title})", b[:180]
    # Projects
    for proj in structured.projects:
        blob = " ".join([proj.name, proj.description, *proj.bullets])
        if _count_term(term, blob) > 0:
            return f"Projects ({proj.name})", blob[:180]
    # Certifications
    for cert in structured.certifications:
        if _count_term(term, cert) > 0:
            return "Certifications", cert
    # Skills
    for s in structured.skills:
        if _count_term(term, s) > 0:
            return "Technical Skills", s
    # Summary
    if _count_term(term, structured.summary) > 0:
        return "Professional Summary", structured.summary[:180]
    # Fallback anywhere
    if _count_term(term, full_text) > 0:
        return "Resume Body", term
    return "", ""


def _match_single_keyword(kw: str, structured: StructuredResume, full_text: str) -> tuple[MatchType, int, str, str]:
    exact_count = _count_term(kw, full_text)
    if exact_count > 0:
        where, quote = _find_evidence_section(kw, structured, full_text)
        return MatchType.EXACT_MATCH, exact_count, where, quote

    # Check synonyms
    for syn in SYNONYM_MAP.get(kw.lower(), []):
        c = _count_term(syn, full_text)
        if c > 0:
            where, quote = _find_evidence_section(syn, structured, full_text)
            return MatchType.SEMANTIC_MATCH, c, where, f"(matched via '{syn}') {quote}"

    # Check related skill family
    kw_l = kw.lower()
    for fam in RELATED_FAMILIES:
        if kw_l in fam:
            for peer in fam:
                if peer != kw_l and _count_term(peer, full_text) > 0:
                    where, quote = _find_evidence_section(peer, structured, full_text)
                    return MatchType.RELATED_SKILL, 0, where, f"Related skill present: '{peer}'"

    return MatchType.MISSING, 0, "", ""


def build_keyword_and_matrix(
    structured: StructuredResume,
    full_text: str,
    jd: JobDescriptionAnalysis,
) -> tuple[KeywordDensityReport, list[JobRequirementItem], float, float]:
    """Return (density_report, requirement_matrix, keyword_score, skills_score)."""
    preferred_blob = " ".join(jd.preferred_requirements).lower()
    items: list[KeywordDensityItem] = []
    matrix: list[JobRequirementItem] = []
    stuffing_warnings: list[str] = []

    exact_cnt = 0
    sem_cnt = 0
    rel_cnt = 0
    miss_cnt = 0
    missing_list: list[str] = []

    kw_category_map: dict[str, str] = {}
    for cat, kws in jd.technical_keywords.items():
        for k in kws:
            kw_category_map[k.lower()] = cat
    for nt in jd.non_technical_keywords:
        kw_category_map.setdefault(nt.lower(), "Non-Technical")

    weighted_num = 0.0
    weighted_den = 0.0
    skills_num = 0.0
    skills_den = 0.0

    for kw in jd.all_keywords:
        cat = kw_category_map.get(kw.lower(), "Technical")
        is_pref = kw.lower() in preferred_blob and kw.lower() not in " ".join(jd.mandatory_requirements).lower()
        importance = "preferred" if is_pref else "mandatory"
        weight = 0.6 if is_pref else 1.0

        mtype, count, where, quote = _match_single_keyword(kw, structured, full_text)
        stuffing = count >= 8 and len(kw) >= 3
        if stuffing:
            stuffing_warnings.append(
                f"Keyword '{kw}' appears {count} times. Review for natural readability and avoid keyword stuffing."
            )

        items.append(KeywordDensityItem(
            keyword=kw,
            category=cat,
            jd_importance=importance,
            resume_count=count,
            match_type=mtype,
            stuffing_warning=stuffing,
        ))

        weighted_den += weight
        if cat != "Non-Technical":
            skills_den += weight

        evidence_supported = mtype in {MatchType.EXACT_MATCH, MatchType.SEMANTIC_MATCH} and ("Experience" in where or "Projects" in where or "Certifications" in where)
        if mtype == MatchType.EXACT_MATCH:
            exact_cnt += 1
            weighted_num += weight * 1.0
            if cat != "Non-Technical":
                skills_num += weight * (1.0 if evidence_supported else 0.78)
            rec = "Strong match. Keep contextual evidence concise." if evidence_supported else "Listed in skills/summary; add concrete usage in an experience bullet if genuinely used."
        elif mtype == MatchType.SEMANTIC_MATCH:
            sem_cnt += 1
            weighted_num += weight * 0.85
            if cat != "Non-Technical":
                skills_num += weight * (0.85 if evidence_supported else 0.68)
            rec = f"Consider adding the exact JD phrasing '{kw}' alongside your existing term ONLY if accurate."
        elif mtype == MatchType.RELATED_SKILL:
            rel_cnt += 1
            weighted_num += weight * 0.35
            if cat != "Non-Technical":
                skills_num += weight * 0.35
            rec = f"Related skill found, but '{kw}' is NOT directly evidenced. Do NOT claim '{kw}' unless you have real hands-on experience."
        else:
            miss_cnt += 1
            missing_list.append(kw)
            rec = f"Genuine gap: '{kw}' was not found in your resume. Only add if you actually have this experience or certification."

        matrix.append(JobRequirementItem(
            requirement=kw,
            importance=importance,  # type: ignore[arg-type]
            category=cat,
            exists_in_resume=mtype in {MatchType.EXACT_MATCH, MatchType.SEMANTIC_MATCH},
            match_type=mtype,
            where_appears=where,
            evidence_quote=quote,
            evidence_supported=evidence_supported,
            recommended_improvement=rec,
            clarification_required=mtype in {MatchType.MISSING, MatchType.RELATED_SKILL},
        ))

    repeated = [i for i in items if i.resume_count >= 3]
    repeated.sort(key=lambda x: x.resume_count, reverse=True)

    density = KeywordDensityReport(
        total_jd_keywords=len(jd.all_keywords),
        matched_count=exact_cnt + sem_cnt,
        exact_match_count=exact_cnt,
        semantic_match_count=sem_cnt,
        related_skill_count=rel_cnt,
        missing_count=miss_cnt,
        repeated_keywords=repeated[:15],
        missing_keywords=missing_list,
        stuffing_warnings=stuffing_warnings,
        items=items,
    )

    kw_score = round((weighted_num / max(weighted_den, 1e-6)) * 100.0, 1) if weighted_den > 0 else 50.0
    sk_score = round((skills_num / max(skills_den, 1e-6)) * 100.0, 1) if skills_den > 0 else kw_score
    return density, matrix, min(100.0, kw_score), min(100.0, sk_score)
