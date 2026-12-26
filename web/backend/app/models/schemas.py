"""Pydantic data schemas for the ATSResume platform."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ResumeFormatStyle(str, Enum):
    CHRONOLOGICAL = "chronological"
    FUNCTIONAL = "functional"
    COMBINATION = "combination"


class TemplateId(str, Enum):
    MINIMAL_ATS = "minimal_ats"
    PROFESSIONAL_CORPORATE = "professional_corporate"
    SENIOR_TECHNICAL = "senior_technical"
    ENGINEERING_LEADERSHIP = "engineering_leadership"
    EXECUTIVE = "executive"


class IssueSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class MatchType(str, Enum):
    EXACT_MATCH = "exact_match"
    SEMANTIC_MATCH = "semantic_match"
    RELATED_SKILL = "related_skill"
    MISSING = "missing"
    UNSUPPORTED = "unsupported"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class AIProviderType(str, Enum):
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GROQ = "groq"
    OLLAMA = "ollama"
    OPENAI_COMPATIBLE = "openai_compatible"


# ---------------------------------------------------------------------------
# Structured Resume Model
# ---------------------------------------------------------------------------

class ContactInfo(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""


class ExperienceItem(BaseModel):
    company: str = ""
    title: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    dates_raw: str = ""
    bullets: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    field_of_study: str = ""
    dates_raw: str = ""
    gpa: str = ""
    details: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    bullets: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    url: str = ""


class SkillCategory(BaseModel):
    category: str
    skills: list[str] = Field(default_factory=list)


class StructuredResume(BaseModel):
    contact: ContactInfo = Field(default_factory=ContactInfo)
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    categorized_skills: list[SkillCategory] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    detected_headings: list[str] = Field(default_factory=list)
    raw_sections: dict[str, str] = Field(default_factory=dict)
    estimated_years_experience: float | None = None


class DocumentMetadata(BaseModel):
    filename: str
    extension: str
    file_size_bytes: int
    page_count: int = 1
    parser_used: str
    ocr_used: bool = False
    has_tables: bool = False
    has_multiple_columns: bool = False
    has_images: bool = False
    has_text_boxes: bool = False
    has_headers_footers: bool = False
    has_floating_elements: bool = False
    has_skill_bars_hint: bool = False
    is_image_only_pdf: bool = False
    is_encrypted: bool = False
    fonts_used: list[str] = Field(default_factory=list)
    unusual_bullets: list[str] = Field(default_factory=list)
    encoding: str = "utf-8"
    warnings: list[str] = Field(default_factory=list)
    layout_details: dict[str, Any] = Field(default_factory=dict)


class ParsedResumeDocument(BaseModel):
    id: str
    label: str = "Master Resume"
    is_master: bool = True
    parent_resume_id: str | None = None
    target_role: str = ""
    source_text: str
    plain_text_preview: str
    structured: StructuredResume
    metadata: DocumentMetadata
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Job Description Intelligence
# ---------------------------------------------------------------------------

class JobRequirementItem(BaseModel):
    requirement: str
    importance: Literal["mandatory", "preferred", "nice_to_have"] = "mandatory"
    category: str = "technical"
    exists_in_resume: bool = False
    match_type: MatchType = MatchType.MISSING
    where_appears: str = ""
    evidence_quote: str = ""
    evidence_supported: bool = False
    recommended_improvement: str = ""
    clarification_required: bool = False


class JobDescriptionAnalysis(BaseModel):
    id: str
    title: str = ""
    company: str = ""
    raw_text: str
    min_years_experience: int | None = None
    required_education: list[str] = Field(default_factory=list)
    required_certifications: list[str] = Field(default_factory=list)
    preferred_certifications: list[str] = Field(default_factory=list)
    mandatory_requirements: list[str] = Field(default_factory=list)
    preferred_requirements: list[str] = Field(default_factory=list)
    technical_keywords: dict[str, list[str]] = Field(default_factory=dict)
    non_technical_keywords: list[str] = Field(default_factory=list)
    all_keywords: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# ATS Findings, Profiles & Scoring
# ---------------------------------------------------------------------------

class ATSIssue(BaseModel):
    code: str
    category: Literal["parsing", "formatting", "content", "encoding", "keywords", "integrity"]
    severity: IssueSeverity
    title: str
    description: str
    recommendation: str
    affected_element: str = ""
    ats_ecosystems_impacted: list[str] = Field(default_factory=list)


class ATSProfileResult(BaseModel):
    id: str
    name: str
    compatibility_score: float
    risk_level: Literal["low", "moderate", "high"]
    parsing_notes: list[str] = Field(default_factory=list)
    key_issues: list[str] = Field(default_factory=list)
    disclaimer: str = "Compatibility profile based on observed parsing practices; not an official vendor integration."


class ScoreDimension(BaseModel):
    key: str
    label: str
    score: float = Field(ge=0, le=100)
    weight: float = Field(ge=0, le=1)
    weighted_contribution: float = 0.0
    explanation: str
    confidence: Literal["high", "medium", "low"] = "high"


class ScoringWeights(BaseModel):
    parsing: float = Field(default=0.25, ge=0, le=1)
    formatting: float = Field(default=0.15, ge=0, le=1)
    keywords: float = Field(default=0.20, ge=0, le=1)
    skills: float = Field(default=0.15, ge=0, le=1)
    experience: float = Field(default=0.10, ge=0, le=1)
    achievements: float = Field(default=0.10, ge=0, le=1)
    readability: float = Field(default=0.05, ge=0, le=1)


class KeywordDensityItem(BaseModel):
    keyword: str
    category: str = "technical"
    jd_importance: str = "mandatory"
    resume_count: int = 0
    match_type: MatchType = MatchType.MISSING
    stuffing_warning: bool = False


class KeywordDensityReport(BaseModel):
    total_jd_keywords: int = 0
    matched_count: int = 0
    exact_match_count: int = 0
    semantic_match_count: int = 0
    related_skill_count: int = 0
    missing_count: int = 0
    repeated_keywords: list[KeywordDensityItem] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    stuffing_warnings: list[str] = Field(default_factory=list)
    items: list[KeywordDensityItem] = Field(default_factory=list)


class ParsingSimulation(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    summary_found: bool = False
    experience_entries_count: int = 0
    companies: list[str] = Field(default_factory=list)
    job_titles: list[str] = Field(default_factory=list)
    dates_detected: list[str] = Field(default_factory=list)
    skills_count: int = 0
    certifications_count: int = 0
    education_count: int = 0
    projects_count: int = 0
    reading_order_status: Literal["ok", "warning", "broken"] = "ok"
    plain_text_issues: list[str] = Field(default_factory=list)
    extracted_sections: dict[str, Any] = Field(default_factory=dict)


class ATSAnalysisReport(BaseModel):
    id: str
    resume_id: str
    job_id: str | None = None
    overall_score: float = Field(ge=0, le=100)
    confidence_level: Literal["high", "medium", "low"] = "high"
    dimensions: list[ScoreDimension] = Field(default_factory=list)
    weights_used: ScoringWeights = Field(default_factory=ScoringWeights)
    issues: list[ATSIssue] = Field(default_factory=list)
    ats_profiles: list[ATSProfileResult] = Field(default_factory=list)
    keyword_density: KeywordDensityReport | None = None
    requirement_matrix: list[JobRequirementItem] = Field(default_factory=list)
    parsing_simulation: ParsingSimulation
    plain_text_preview: str
    achievement_findings: list[dict[str, str]] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "Scores are transparent heuristic evaluations based on common ATS parsing and recruiter screening "
        "practices. They do NOT represent proprietary ranking scores of Workday, Greenhouse, Lever, or any "
        "vendor and are NOT a guarantee of passing any employer's screening system."
    )
    created_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# AI Provider Configuration & Reconstruction Proposals
# ---------------------------------------------------------------------------

class AIProviderConfigRequest(BaseModel):
    provider: AIProviderType = AIProviderType.GEMINI
    model: str = "gemini-3.8-flash"
    api_key: str | None = None
    base_url: str | None = None
    temperature: float = Field(default=0.2, ge=0.0, le=1.5)
    max_output_tokens: int = Field(default=4096, ge=256, le=32768)
    clear_api_key: bool = False


class AIProviderStatus(BaseModel):
    provider: AIProviderType
    model: str
    has_api_key: bool
    masked_key: str = ""
    base_url: str = ""
    temperature: float = 0.2
    max_output_tokens: int = 4096
    available_providers: list[dict[str, Any]] = Field(default_factory=list)
    consent_granted: bool = False
    is_local_provider: bool = False


class ChangeProposal(BaseModel):
    id: str
    section: str
    item_index: int | None = None
    bullet_index: int | None = None
    original_text: str
    proposed_text: str
    reason: str
    changes_meaning: bool = False
    requires_clarification: bool = False
    fabricated_warning: str | None = None
    approval_status: ApprovalStatus = ApprovalStatus.PENDING


class ReconstructionResult(BaseModel):
    resume_id: str
    new_version_id: str
    job_id: str | None = None
    provider_used: str
    model_used: str
    used_offline_fallback: bool = False
    proposals: list[ChangeProposal] = Field(default_factory=list)
    reconstructed_summary: str
    reconstructed_skills: list[SkillCategory] = Field(default_factory=list)
    reconstructed_resume: StructuredResume
    token_usage_estimate: dict[str, int] = Field(default_factory=dict)
    stage_statuses: list[dict[str, Any]] = Field(default_factory=list)
    integrity_warnings: list[str] = Field(default_factory=list)
    missing_info_questions: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    before_score: float | None = None
    after_score: float | None = None
    issues_fixed: list[str] = Field(default_factory=list)
    actions_summary: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Integrity & Document Validation
# ---------------------------------------------------------------------------

class IntegrityFlag(BaseModel):
    severity: IssueSeverity
    category: str
    field: str
    original_value: str = ""
    new_value: str = ""
    message: str


class IntegrityReport(BaseModel):
    passed: bool
    score: float
    flags: list[IntegrityFlag] = Field(default_factory=list)
    summary: str


class DocumentValidationReport(BaseModel):
    export_id: str
    resume_id: str
    template_id: TemplateId
    format_style: ResumeFormatStyle
    overall_validated: bool
    parsing_status: Literal["passed", "warning", "failed"]
    formatting_status: Literal["passed", "warning", "failed"]
    content_preservation_status: Literal["passed", "warning", "failed"]
    pdf_text_extractable: bool | None = None
    docx_reparsed_paragraphs: int = 0
    plain_text_preview: str = ""
    missing_elements: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    integrity_report: IntegrityReport
    before_score: float | None = None
    after_score: float | None = None
    issues_fixed: list[str] = Field(default_factory=list)
    issues_remaining: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    files: dict[str, str] = Field(default_factory=dict)
    created_at: str = Field(default_factory=utc_now_iso)


# ---------------------------------------------------------------------------
# Privacy & Consent
# ---------------------------------------------------------------------------

class ConsentRequest(BaseModel):
    consent_granted: bool
    provider: str = "gemini"
    acknowledged_data_transfer: bool = True


class PrivacyStatus(BaseModel):
    external_ai_consent: bool
    consent_provider: str = ""
    consent_timestamp: str = ""
    temp_file_ttl_minutes: int
    stored_resumes_count: int
    stored_jobs_count: int
    stored_analyses_count: int
    stored_exports_count: int
    temp_files_count: int
    local_only_mode: bool = True
