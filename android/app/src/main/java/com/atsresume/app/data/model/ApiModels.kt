package com.atsresume.app.data.model

import com.google.gson.annotations.SerializedName

data class HealthResponse(
    val status: String = "",
    val version: String = "",
    @SerializedName("ocr_available") val ocrAvailable: Boolean = false,
    @SerializedName("auth_required") val authRequired: Boolean = false
)

data class ContactInfo(
    @SerializedName("full_name") val fullName: String = "",
    val email: String = "",
    val phone: String = "",
    val location: String = "",
    val linkedin: String = "",
    val github: String = ""
)

data class ExperienceItem(
    val company: String = "",
    val title: String = "",
    @SerializedName("dates_raw") val datesRaw: String = "",
    val bullets: List<String> = emptyList()
)

data class EducationItem(
    val institution: String = "",
    val degree: String = "",
    @SerializedName("dates_raw") val datesRaw: String = ""
)

data class SkillCategory(
    val category: String = "",
    val skills: List<String> = emptyList()
)

data class StructuredResume(
    val contact: ContactInfo = ContactInfo(),
    val summary: String = "",
    val skills: List<String> = emptyList(),
    @SerializedName("categorized_skills") val categorizedSkills: List<SkillCategory> = emptyList(),
    val experience: List<ExperienceItem> = emptyList(),
    val education: List<EducationItem> = emptyList(),
    val certifications: List<String> = emptyList(),
    val achievements: List<String> = emptyList(),
    @SerializedName("estimated_years_experience") val estimatedYearsExperience: Double? = null
)

data class DocumentMetadata(
    val filename: String = "",
    val extension: String = "",
    @SerializedName("parser_used") val parserUsed: String = "",
    @SerializedName("ocr_used") val ocrUsed: Boolean = false,
    @SerializedName("has_tables") val hasTables: Boolean = false,
    @SerializedName("has_multiple_columns") val hasMultipleColumns: Boolean = false
)

data class ParsedResumeDocument(
    val id: String = "",
    val label: String = "",
    @SerializedName("is_master") val isMaster: Boolean = true,
    @SerializedName("parent_resume_id") val parentResumeId: String? = null,
    @SerializedName("target_role") val targetRole: String = "",
    @SerializedName("plain_text_preview") val plainTextPreview: String = "",
    val structured: StructuredResume = StructuredResume(),
    val metadata: DocumentMetadata = DocumentMetadata(),
    @SerializedName("updated_at") val updatedAt: String = ""
)

data class JobDescriptionAnalysis(
    val id: String = "",
    val title: String = "",
    val company: String = "",
    @SerializedName("raw_text") val rawText: String = "",
    @SerializedName("min_years_experience") val minYearsExperience: Int? = null,
    @SerializedName("mandatory_requirements") val mandatoryRequirements: List<String> = emptyList(),
    @SerializedName("preferred_requirements") val preferredRequirements: List<String> = emptyList(),
    @SerializedName("all_keywords") val allKeywords: List<String> = emptyList()
)

data class ScoreDimension(
    val key: String = "",
    val label: String = "",
    val score: Double = 0.0,
    val weight: Double = 0.0,
    val explanation: String = ""
)

data class ATSIssue(
    val code: String = "",
    val severity: String = "info",
    val title: String = "",
    val description: String = "",
    val recommendation: String = ""
)

data class ATSProfileResult(
    val id: String = "",
    val name: String = "",
    @SerializedName("compatibility_score") val compatibilityScore: Double = 0.0,
    @SerializedName("risk_level") val riskLevel: String = "low",
    @SerializedName("key_issues") val keyIssues: List<String> = emptyList()
)

data class KeywordDensityReport(
    @SerializedName("total_jd_keywords") val totalJdKeywords: Int = 0,
    @SerializedName("matched_count") val matchedCount: Int = 0,
    @SerializedName("exact_match_count") val exactMatchCount: Int = 0,
    @SerializedName("semantic_match_count") val semanticMatchCount: Int = 0,
    @SerializedName("related_skill_count") val relatedSkillCount: Int = 0,
    @SerializedName("missing_count") val missingCount: Int = 0,
    @SerializedName("missing_keywords") val missingKeywords: List<String> = emptyList()
)

data class ATSAnalysisReport(
    val id: String = "",
    @SerializedName("resume_id") val resumeId: String = "",
    @SerializedName("job_id") val jobId: String? = null,
    @SerializedName("overall_score") val overallScore: Double = 0.0,
    @SerializedName("confidence_level") val confidenceLevel: String = "medium",
    val dimensions: List<ScoreDimension> = emptyList(),
    val issues: List<ATSIssue> = emptyList(),
    @SerializedName("ats_profiles") val atsProfiles: List<ATSProfileResult> = emptyList(),
    @SerializedName("keyword_density") val keywordDensity: KeywordDensityReport? = null,
    @SerializedName("achievement_findings") val achievementFindings: List<Map<String, String>> = emptyList(),
    val disclaimer: String = ""
)

data class AIProviderStatus(
    val provider: String = "gemini",
    val model: String = "gemini-3.8-flash",
    @SerializedName("has_api_key") val hasApiKey: Boolean = false,
    @SerializedName("masked_key") val maskedKey: String = "",
    @SerializedName("consent_granted") val consentGranted: Boolean = false,
    @SerializedName("is_local_provider") val isLocalProvider: Boolean = false
)

data class ChangeProposal(
    val id: String = "",
    val section: String = "",
    @SerializedName("original_text") val originalText: String = "",
    @SerializedName("proposed_text") val proposedText: String = "",
    val reason: String = "",
    @SerializedName("changes_meaning") val changesMeaning: Boolean = false,
    @SerializedName("fabricated_warning") val fabricatedWarning: String? = null,
    @SerializedName("approval_status") val approvalStatus: String = "pending"
)

data class ReconstructionResult(
    @SerializedName("resume_id") val resumeId: String = "",
    @SerializedName("new_version_id") val newVersionId: String = "",
    @SerializedName("provider_used") val providerUsed: String = "",
    @SerializedName("model_used") val modelUsed: String = "",
    @SerializedName("used_offline_fallback") val usedOfflineFallback: Boolean = true,
    val proposals: List<ChangeProposal> = emptyList(),
    @SerializedName("reconstructed_resume") val reconstructedResume: StructuredResume = StructuredResume(),
    @SerializedName("integrity_warnings") val integrityWarnings: List<String> = emptyList(),
    @SerializedName("missing_info_questions") val missingInfoQuestions: List<String> = emptyList()
)

data class DocumentValidationReport(
    @SerializedName("export_id") val exportId: String = "",
    @SerializedName("overall_validated") val overallValidated: Boolean = false,
    @SerializedName("parsing_status") val parsingStatus: String = "",
    @SerializedName("formatting_status") val formattingStatus: String = "",
    @SerializedName("content_preservation_status") val contentPreservationStatus: String = "",
    @SerializedName("pdf_text_extractable") val pdfTextExtractable: Boolean? = null,
    @SerializedName("before_score") val beforeScore: Double? = null,
    @SerializedName("after_score") val afterScore: Double? = null,
    @SerializedName("issues_fixed") val issuesFixed: List<String> = emptyList(),
    val recommendations: List<String> = emptyList(),
    val files: Map<String, String> = emptyMap()
)

data class SampleResponse(
    val resume: ParsedResumeDocument = ParsedResumeDocument(),
    val job: JobDescriptionAnalysis = JobDescriptionAnalysis(),
    val analysis: ATSAnalysisReport = ATSAnalysisReport()
)

data class PrivacyStatus(
    @SerializedName("external_ai_consent") val externalAiConsent: Boolean = false,
    @SerializedName("stored_resumes_count") val storedResumesCount: Int = 0,
    @SerializedName("stored_jobs_count") val storedJobsCount: Int = 0,
    @SerializedName("stored_exports_count") val storedExportsCount: Int = 0,
    @SerializedName("temp_file_ttl_minutes") val tempFileTtlMinutes: Int = 60
)

// Request DTOs
data class PasteResumeReq(val text: String, val label: String = "Master Resume", @SerializedName("target_role") val targetRole: String = "")
data class PasteJobReq(val text: String, val title: String = "", val company: String = "")
data class AnalyzeReq(@SerializedName("resume_id") val resumeId: String, @SerializedName("job_id") val jobId: String? = null)
data class AiConfigReq(
    val provider: String,
    val model: String,
    @SerializedName("api_key") val apiKey: String? = null,
    val temperature: Double = 0.2,
    @SerializedName("max_output_tokens") val maxOutputTokens: Int = 4096,
    @SerializedName("clear_api_key") val clearApiKey: Boolean = false
)
data class ReconstructReq(
    @SerializedName("resume_id") val resumeId: String,
    @SerializedName("job_id") val jobId: String? = null,
    @SerializedName("use_ai") val useAi: Boolean = false
)
data class ProposalStatusReq(val status: String)
data class BuildReq(
    @SerializedName("resume_id") val resumeId: String,
    @SerializedName("master_resume_id") val masterResumeId: String? = null,
    @SerializedName("job_id") val jobId: String? = null,
    @SerializedName("template_id") val templateId: String = "minimal_ats",
    @SerializedName("format_style") val formatStyle: String = "chronological"
)
data class ConsentReq(
    @SerializedName("consent_granted") val consentGranted: Boolean,
    val provider: String = "gemini",
    @SerializedName("acknowledged_data_transfer") val acknowledgedDataTransfer: Boolean = true
)
data class ConnectionTestResponse(val connected: Boolean = false, val message: String = "")
