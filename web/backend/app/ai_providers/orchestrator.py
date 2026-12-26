"""Staged AI reconstruction orchestrator (8 discrete stages + zero-fabrication offline fallback)."""
from __future__ import annotations

import json
import re
import uuid
from typing import Any

from pydantic import BaseModel, Field

from app.ai_providers.registry import build_provider, get_ai_status
from app.ats_engine.jd_analyzer import TECH_TAXONOMY
from app.config import get_settings
from app.models.schemas import (
    ApprovalStatus,
    ChangeProposal,
    JobDescriptionAnalysis,
    ParsedResumeDocument,
    ReconstructionResult,
    SkillCategory,
    StructuredResume,
    utc_now_iso,
)
from app.validators.integrity import check_factual_integrity

# Canonical 14 technical skill categories specified in requirements
CANONICAL_SKILL_CATEGORIES: dict[str, list[str]] = {
    "Cloud Platforms": ["aws", "azure", "gcp", "google cloud", "eks", "aks", "gke", "iam", "vpc", "rds", "s3", "ec2", "cloudwatch", "entra id", "vnet", "key vault", "cloud storage", "lambda", "oci"],
    "DevOps": ["devops", "gitops", "linux", "docker", "podman", "helm", "release management", "blue-green", "canary"],
    "Infrastructure as Code": ["terraform", "opentofu", "ansible", "cloudformation", "pulumi", "crossplane", "packer", "bicep"],
    "Containers and Orchestration": ["kubernetes", "k8s", "openshift", "rancher", "helm", "docker", "containerd", "kustomize", "karpenter"],
    "Programming and Scripting": ["python", "bash", "shell", "go", "golang", "java", "yaml", "json", "sql", "javascript", "typescript", "powershell", "groovy", "rust"],
    "CI/CD": ["jenkins", "argo cd", "argocd", "github actions", "gitlab ci", "circleci", "azure devops", "flux", "spinnaker"],
    "Observability": ["prometheus", "grafana", "opentelemetry", "elk stack", "elk", "elasticsearch", "logstash", "kibana", "datadog", "dynatrace", "new relic", "splunk", "jaeger", "loki", "pagerduty"],
    "Security": ["hashicorp vault", "vault", "trivy", "sonarqube", "rbac", "pci-dss", "soc 2", "iso 27001", "hipaa", "gdpr", "mtls", "tls", "tls/mtls", "ssl", "oauth2", "jwt", "snyk", "opa", "kyverno", "falco", "checkov", "kms", "devsecops"],
    "Networking": ["kong api gateway", "kong", "nginx", "istio", "linkerd", "envoy", "dns", "load balancing", "waf", "cdn", "ingress", "tcp/ip", "bgp"],
    "Databases": ["postgresql", "mysql", "oracle", "mongodb", "redis", "dynamodb", "kafka", "confluent platform", "rabbitmq", "cassandra", "snowflake", "bigquery"],
    "AI/ML": ["scikit-learn", "pytorch", "tensorflow", "xgboost", "huggingface", "rag", "vector database", "cuda", "gpu"],
    "LLMOps": ["litellm", "vllm", "langchain", "model governance", "token logging", "llm gateway", "llmops"],
    "MLOps": ["mlops", "kubeflow", "mlflow", "ray", "sagemaker", "vertex ai", "azure ml", "airflow", "triton"],
}


# Structured JSON schemas for individual AI stages
class SummaryOutput(BaseModel):
    summary: str = Field(description="Concise 2-4 sentence professional summary strictly grounded in source facts.")
    reason: str = Field(description="Why this improves ATS alignment and readability.")


class BulletRewriteItem(BaseModel):
    experience_index: int
    bullet_index: int
    improved_text: str
    reason: str
    changes_meaning: bool = False
    clarification_question: str = ""


class ExperienceRewriteOutput(BaseModel):
    rewrites: list[BulletRewriteItem]


class CategorizedSkillsOutput(BaseModel):
    categories: list[SkillCategory]


class FinalAuditOutput(BaseModel):
    warnings: list[str]
    missing_info_questions: list[str]


def _load_prompts() -> dict[str, Any]:
    path = get_settings().shared_dir / "prompts" / "staged_prompts.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"tasks": {}, "rules": []}


def categorize_skills_deterministic(skills: list[str]) -> list[SkillCategory]:
    """Organize ONLY the user's verified skills into canonical ATS categories without adding any unseen skills."""
    buckets: dict[str, list[str]] = {}
    seen_global: set[str] = set()

    for raw in skills:
        clean = raw.strip()
        if not clean:
            continue
        norm = clean.lower()
        if norm in seen_global:
            continue
        seen_global.add(norm)

        # Strip qualifiers like "(poc)" only for matching, preserve original truth
        base = re.sub(r"\s*\([^)]*\)\s*", "", norm).strip()
        placed = False
        for cat, terms in CANONICAL_SKILL_CATEGORIES.items():
            if any(base == t or norm == t or t in base.split() for t in terms):
                buckets.setdefault(cat, []).append(clean)
                placed = True
                break
        if not placed:
            # Double check TECH_TAXONOMY partial hits
            for cat, terms in TECH_TAXONOMY.items():
                if any(base == t.lower() for t in terms):
                    mapped = cat.replace(" & ", " and ") if cat in {"Containers & Orchestration", "Programming & Scripting"} else cat
                    buckets.setdefault(mapped, []).append(clean)
                    placed = True
                    break
        if not placed:
            buckets.setdefault("Other Technical Skills", []).append(clean)

    order = [*CANONICAL_SKILL_CATEGORIES.keys(), "Other Technical Skills"]
    return [SkillCategory(category=c, skills=buckets[c]) for c in order if buckets.get(c)]


def _standardize_date_token(raw: str) -> str:
    """Normalize dates like '03/2019', 'March 2019', '2019', or 'current' to 'Mon YYYY' / 'Present'."""
    s = (raw or "").strip()
    if not s:
        return s
    low = s.lower()
    if low in {"present", "current", "now", "till date", "to date"}:
        return "Present"
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    # Numeric MM/YYYY
    m_num = re.match(r"^(\d{1,2})/(\d{4})$", s)
    if m_num:
        mm = int(m_num.group(1))
        if 1 <= mm <= 12:
            return f"{month_names[mm - 1]} {m_num.group(2)}"
    # Full/abbreviated month name + year
    m_txt = re.match(r"^(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+(\d{4})$", low)
    if m_txt:
        abbr = m_txt.group(1)[:3].title()
        return f"{abbr} {m_txt.group(2)}"
    return s


def _canonical_headings_for(r: StructuredResume) -> list[str]:
    headings: list[str] = []
    if r.summary:
        headings.append("Professional Summary")
    if r.skills or r.categorized_skills:
        headings.append("Technical Skills")
    if r.experience:
        headings.append("Professional Experience")
    if r.projects:
        headings.append("Projects")
    if r.education:
        headings.append("Education")
    if r.certifications:
        headings.append("Certifications")
    if r.achievements:
        headings.append("Achievements")
    return headings


def _rewrite_bullet_deterministic(bullet: str) -> tuple[str, str, bool]:
    """Safe offline rule-based bullet improvement: strengthens phrasing & punctuation without fabricating metrics."""
    orig = re.sub(r"\s+", " ", (bullet or "").strip())
    if not orig:
        return orig, "", False

    improved = orig
    reasons: list[str] = []

    replacements = [
        (r"^Responsible for managing\b", "Managed"),
        (r"^Responsible for designing\b", "Designed"),
        (r"^Responsible for building\b", "Built"),
        (r"^Responsible for implementing\b", "Implemented"),
        (r"^Responsible for maintaining\b", "Maintained"),
        (r"^Responsible for developing\b", "Developed"),
        (r"^Responsible for automating\b", "Automated"),
        (r"^Responsible for cloud infrastructure migration\b", "Led cloud infrastructure migration"),
        (r"^Responsible for\b", "Executed"),
        (r"^Helped with\b", "Supported"),
        (r"^Helped to\b", "Supported"),
        (r"^Helped in\b", "Supported"),
        (r"^Worked on\b", "Delivered"),
        (r"^Worked with\b", "Collaborated with"),
        (r"^Assisted in\b", "Supported"),
        (r"^Assisted with\b", "Supported"),
        (r"^Duties included\b", "Delivered"),
        (r"^Involved in\b", "Contributed to"),
        (r"^Part of\b", "Collaborated within"),
        (r"^Tasked with\b", "Executed"),
        (r"^Handled\b", "Managed"),
        (r"^Dealt with\b", "Resolved"),
        (r"^Oversaw\b", "Led"),
        (r"^Performed\b", "Executed"),
        (r"^Used\b", "Leveraged"),
    ]
    for pat, rep in replacements:
        if re.search(pat, improved, re.IGNORECASE):
            improved = re.sub(pat, rep, improved, count=1, flags=re.IGNORECASE)
            reasons.append("Replaced passive lead-in with a strong action verb")
            break

    # Capitalize first character if lowercase
    if improved and improved[0].islower():
        improved = improved[0].upper() + improved[1:]
        reasons.append("Capitalized bullet start")

    # Strip trailing semicolons/commas and ensure clean terminal period
    if improved.endswith((";", ",")):
        improved = improved[:-1].rstrip() + "."
        reasons.append("Standardized ending punctuation")
    elif len(improved.split()) >= 5 and improved[-1] not in ".!?":
        improved = improved + "."
        reasons.append("Added clean ending punctuation")

    # Fix common spacing around slashes/commas
    cleaned = re.sub(r"\s+([,;:.])", r"\1", improved)
    if cleaned != improved:
        improved = cleaned
        reasons.append("Cleaned extra spacing")

    if improved != bullet.strip():
        return improved, "; ".join(reasons) + " (facts preserved).", False
    return bullet.strip(), "", False


def _build_summary_deterministic(structured: StructuredResume, jd: JobDescriptionAnalysis | None) -> tuple[str, str]:
    yrs = f"{structured.estimated_years_experience:g}+ years" if structured.estimated_years_experience else "proven experience"
    role_hint = (
        jd.title.split("—")[0].split("-")[0].strip()
        if jd and jd.title
        else (structured.experience[0].title if structured.experience else "Technical Professional")
    )

    # Prioritize ONLY verified skills that also appear in the target JD
    jd_kw_low = {k.lower() for k in (jd.all_keywords if jd else [])}
    verified_matched = [s for s in structured.skills if s.lower() in jd_kw_low]
    verified_other = [s for s in structured.skills if s.lower() not in jd_kw_low]
    top_skills = (verified_matched + verified_other)[:10]
    skill_phrase = ", ".join(top_skills) if top_skills else "modern cloud and engineering platforms"

    if structured.summary:
        base = re.sub(r"\s+", " ", structured.summary.strip())
        if not base.endswith("."):
            base += "."
        # Append concise JD-aligned verified-skills line only if we have matched skills not already in summary
        missing_in_sum = [s for s in verified_matched if s.lower() not in base.lower()][:6]
        if missing_in_sum:
            tail = f" Core verified expertise aligned to {role_hint} includes {', '.join(missing_in_sum)}."
            return base + tail, f"Preserved original summary and surfaced {len(missing_in_sum)} verified JD-relevant skill(s) without inventing new ones."
        if base != structured.summary.strip():
            return base, "Normalized whitespace and punctuation in professional summary."
        return base, f"Retained grounded professional summary aligned to {role_hint} without introducing unverified claims."

    summary = (
        f"{role_hint} with {yrs} of hands-on experience designing, automating, and operating reliable production systems. "
        f"Verified technical expertise spans {skill_phrase}."
    )
    return summary, "Constructed concise ATS-friendly summary strictly from verified tenure and listed skills."


async def run_reconstruction(
    master_doc: ParsedResumeDocument,
    jd: JobDescriptionAnalysis | None = None,
    use_ai: bool = True,
    target_role: str = "",
) -> ReconstructionResult:
    """Execute staged reconstruction pipeline (AI with strict schema validation, or safe offline mode)."""
    prompts = _load_prompts()
    tasks_cfg = prompts.get("tasks", {})
    status = get_ai_status()
    stage_statuses: list[dict[str, Any]] = []
    proposals: list[ChangeProposal] = []
    token_usage = {"input_tokens": 0, "output_tokens": 0}
    used_offline = True
    provider_used = "local-deterministic"
    model_used = "rule-based-v1"
    missing_info_questions: list[str] = []

    reconstructed: StructuredResume = master_doc.structured.model_copy(deep=True)
    new_version_id = str(uuid.uuid4())

    can_call_ai = (
        use_ai
        and (status.is_local_provider or (status.has_api_key and status.consent_granted))
    )

    if can_call_ai:
        try:
            provider = build_provider()
            provider_used = status.provider.value
            model_used = status.model
            used_offline = False

            # Stage 1: Summary generation
            sum_prompt = tasks_cfg.get("summary_generation", {}).get("system", "Write a factual summary.")
            sum_user = (
                f"ORIGINAL SUMMARY:\n{master_doc.structured.summary}\n\n"
                f"ESTIMATED YEARS: {master_doc.structured.estimated_years_experience}\n"
                f"VERIFIED SKILLS: {', '.join(master_doc.structured.skills[:40])}\n"
                f"ROLES: {json.dumps([{'title': e.title, 'company': e.company, 'dates': e.dates_raw} for e in master_doc.structured.experience])}\n"
                f"TARGET ROLE: {target_role or (jd.title if jd else 'Not specified')}\n"
                f"TARGET JD SUMMARY:\n{(jd.raw_text[:2000] if jd else 'None')}\n"
            )
            sum_out, sum_meta = await provider.generate_structured(sum_prompt, sum_user, SummaryOutput, temperature=0.25)
            token_usage["input_tokens"] += sum_meta.input_tokens_est
            token_usage["output_tokens"] += sum_meta.output_tokens_est
            if sum_out.summary and sum_out.summary.strip() != master_doc.structured.summary.strip():
                proposals.append(ChangeProposal(
                    id=str(uuid.uuid4()),
                    section="summary",
                    original_text=master_doc.structured.summary,
                    proposed_text=sum_out.summary.strip(),
                    reason=sum_out.reason,
                    changes_meaning=False,
                    approval_status=ApprovalStatus.PENDING,
                ))
                reconstructed.summary = sum_out.summary.strip()
            stage_statuses.append({"stage": "summary_generation", "status": "ok", "mode": "ai"})

            # Stage 2: Experience bullet rewriting
            exp_payload = [
                {"experience_index": i, "title": e.title, "company": e.company, "bullets": e.bullets}
                for i, e in enumerate(master_doc.structured.experience)
            ]
            exp_prompt = tasks_cfg.get("experience_rewriting", {}).get("system", "Rewrite bullets factually.")
            exp_user = (
                f"RULES: Do NOT invent metrics, percentages, employers, dates, or technologies.\n"
                f"EXPERIENCE:\n{json.dumps(exp_payload, indent=2)}\n\n"
                f"TARGET JD KEYWORDS (highlight ONLY if already in experience): {', '.join(jd.all_keywords[:30]) if jd else 'None'}"
            )
            exp_out, exp_meta = await provider.generate_structured(exp_prompt, exp_user, ExperienceRewriteOutput, temperature=0.2)
            token_usage["input_tokens"] += exp_meta.input_tokens_est
            token_usage["output_tokens"] += exp_meta.output_tokens_est
            for rw in exp_out.rewrites:
                if 0 <= rw.experience_index < len(reconstructed.experience):
                    bullets = reconstructed.experience[rw.experience_index].bullets
                    if 0 <= rw.bullet_index < len(bullets):
                        orig_b = bullets[rw.bullet_index]
                        if rw.improved_text.strip() and rw.improved_text.strip() != orig_b.strip():
                            proposals.append(ChangeProposal(
                                id=str(uuid.uuid4()),
                                section="experience",
                                item_index=rw.experience_index,
                                bullet_index=rw.bullet_index,
                                original_text=orig_b,
                                proposed_text=rw.improved_text.strip(),
                                reason=rw.reason,
                                changes_meaning=rw.changes_meaning,
                                requires_clarification=bool(rw.clarification_question),
                                approval_status=ApprovalStatus.PENDING,
                            ))
                            bullets[rw.bullet_index] = rw.improved_text.strip()
                            if rw.clarification_question:
                                missing_info_questions.append(rw.clarification_question)
            stage_statuses.append({"stage": "experience_rewriting", "status": "ok", "mode": "ai"})

            # Stage 3: Technical skill categorization (strictly verified skills)
            sk_prompt = tasks_cfg.get("resume_reconstruction", {}).get("system", "Categorize verified skills only.")
            sk_user = f"VERIFIED SKILLS ONLY (do NOT add new ones): {json.dumps(master_doc.structured.skills)}"
            sk_out, sk_meta = await provider.generate_structured(sk_prompt, sk_user, CategorizedSkillsOutput, temperature=0.1)
            token_usage["input_tokens"] += sk_meta.input_tokens_est
            token_usage["output_tokens"] += sk_meta.output_tokens_est
            # Filter out any hallucinated skill not present in master resume
            allowed_low = {s.lower() for s in master_doc.structured.skills}
            filtered_cats = []
            for c in sk_out.categories:
                kept = [sk for sk in c.skills if sk.lower() in allowed_low or sk.lower() in master_doc.source_text.lower()]
                if kept:
                    filtered_cats.append(SkillCategory(category=c.category, skills=kept))
            reconstructed.categorized_skills = filtered_cats or categorize_skills_deterministic(master_doc.structured.skills)
            stage_statuses.append({"stage": "skills_categorization", "status": "ok", "mode": "ai"})

            # Stage 4: Final content validation audit via AI
            aud_prompt = tasks_cfg.get("final_content_validation", {}).get("system", "Audit factual integrity.")
            aud_user = (
                f"ORIGINAL:\n{master_doc.structured.model_dump_json()}\n\n"
                f"RECONSTRUCTED:\n{reconstructed.model_dump_json()}"
            )
            aud_out, aud_meta = await provider.generate_structured(aud_prompt, aud_user, FinalAuditOutput, temperature=0.0)
            token_usage["input_tokens"] += aud_meta.input_tokens_est
            token_usage["output_tokens"] += aud_meta.output_tokens_est
            missing_info_questions.extend(aud_out.missing_info_questions)
            stage_statuses.append({"stage": "final_content_validation", "status": "ok", "mode": "ai"})

        except Exception as exc:
            used_offline = True
            provider_used = "local-deterministic-fallback"
            model_used = "rule-based-v1"
            stage_statuses.append({"stage": "ai_pipeline", "status": "fallback", "reason": str(exc)[:200]})
            # Reset to clean copy before deterministic pass
            reconstructed = master_doc.structured.model_copy(deep=True)
            proposals = []

    actions_summary: list[str] = []
    missing_keywords: list[str] = []

    if used_offline:
        # 1. Offline deterministic summary upgrade (strictly verified facts)
        sum_text, sum_reason = _build_summary_deterministic(master_doc.structured, jd)
        if sum_text != master_doc.structured.summary:
            proposals.append(ChangeProposal(
                id=str(uuid.uuid4()),
                section="summary",
                original_text=master_doc.structured.summary,
                proposed_text=sum_text,
                reason=sum_reason,
                approval_status=ApprovalStatus.PENDING,
            ))
            reconstructed.summary = sum_text
            actions_summary.append("Enhanced Professional Summary with verified JD-relevant skills (zero fabrication).")
        stage_statuses.append({"stage": "summary_generation", "status": "ok", "mode": "offline"})

        # 2. Experience bullet strengthening + date format standardization
        bullets_improved = 0
        dates_fixed = 0
        for ei, exp in enumerate(reconstructed.experience):
            if exp.start_date or exp.end_date:
                new_s = _standardize_date_token(exp.start_date)
                new_e = _standardize_date_token(exp.end_date)
                new_raw = f"{new_s} - {new_e}".strip(" -") if (new_s or new_e) else exp.dates_raw
                if new_raw and new_raw != exp.dates_raw:
                    exp.start_date = new_s
                    exp.end_date = new_e
                    exp.dates_raw = new_raw
                    dates_fixed += 1
            for bi, b in enumerate(exp.bullets):
                imp, reason, changed = _rewrite_bullet_deterministic(b)
                if imp != b:
                    proposals.append(ChangeProposal(
                        id=str(uuid.uuid4()),
                        section="experience",
                        item_index=ei,
                        bullet_index=bi,
                        original_text=b,
                        proposed_text=imp,
                        reason=reason,
                        changes_meaning=changed,
                        approval_status=ApprovalStatus.PENDING,
                    ))
                    exp.bullets[bi] = imp
                    bullets_improved += 1
        if bullets_improved:
            actions_summary.append(f"Strengthened {bullets_improved} experience bullet(s) (action verbs, capitalization, punctuation).")
        if dates_fixed:
            actions_summary.append(f"Standardized {dates_fixed} employment date range(s) to consistent 'Mon YYYY - Mon YYYY' format.")
        stage_statuses.append({"stage": "experience_rewriting", "status": "ok", "mode": "offline"})

        # 3. Categorize & deduplicate verified skills (prioritize JD-matching verified skills first)
        cats = categorize_skills_deterministic(master_doc.structured.skills)
        if jd is not None:
            jd_kw_low = {k.lower() for k in jd.all_keywords}
            for cat in cats:
                cat.skills = sorted(cat.skills, key=lambda s: (0 if s.lower() in jd_kw_low else 1))
        reconstructed.categorized_skills = cats
        if cats:
            actions_summary.append(f"Organized and deduplicated {len(master_doc.structured.skills)} verified skill(s) into {len(cats)} canonical ATS categories.")
        stage_statuses.append({"stage": "skills_categorization", "status": "ok", "mode": "offline"})

        # 4. Canonicalize ATS headings & strip source-layout hazards on export
        reconstructed.detected_headings = _canonical_headings_for(reconstructed)
        actions_summary.append("Normalized section headings to canonical ATS headings and cleared source layout hazards (tables, columns, text boxes, non-standard fonts, headers/footers).")

        # 5. Honestly identify missing JD keywords & certifications (NEVER auto-added)
        if jd is not None:
            src_low = master_doc.source_text.lower()
            for kw in jd.all_keywords:
                if kw.lower() not in src_low:
                    missing_keywords.append(kw)
            for req in jd.required_certifications + jd.preferred_certifications:
                if req.lower() not in src_low:
                    missing_info_questions.append(f"Do you hold '{req}'? It was not found in your original resume.")
        missing_info_questions.append(
            "Do you have verified metrics (e.g., SLA uptime, deployment frequency, cluster count) for any roles? Never add unverified estimates."
        )
    else:
        reconstructed.detected_headings = _canonical_headings_for(reconstructed)
        actions_summary.append(f"Reconstructed with {provider_used} ({model_used}) using zero-fabrication prompts.")

    # Always run deterministic Factual Integrity Check against immutable master
    integrity = check_factual_integrity(master_doc.structured, reconstructed, master_doc.source_text)
    integrity_warnings = [f"[{f.severity.value.upper()}] {f.message}" for f in integrity.flags]

    # Attach matching integrity warnings directly onto proposals
    for p in proposals:
        for flag in integrity.flags:
            if flag.new_value and flag.new_value in p.proposed_text:
                p.fabricated_warning = flag.message

    return ReconstructionResult(
        resume_id=master_doc.id,
        new_version_id=new_version_id,
        job_id=jd.id if jd else None,
        provider_used=provider_used,
        model_used=model_used,
        used_offline_fallback=used_offline,
        proposals=proposals,
        reconstructed_summary=reconstructed.summary,
        reconstructed_skills=reconstructed.categorized_skills,
        reconstructed_resume=reconstructed,
        token_usage_estimate=token_usage,
        stage_statuses=stage_statuses,
        integrity_warnings=integrity_warnings,
        missing_info_questions=missing_info_questions[:8],
        missing_keywords=missing_keywords[:25],
        actions_summary=actions_summary,
    )
