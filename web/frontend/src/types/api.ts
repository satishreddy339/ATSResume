export interface ContactInfo {
  full_name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  portfolio: string;
}

export interface ExperienceItem {
  company: string;
  title: string;
  location: string;
  start_date: string;
  end_date: string;
  dates_raw: string;
  bullets: string[];
  technologies: string[];
}

export interface EducationItem {
  institution: string;
  degree: string;
  field_of_study: string;
  dates_raw: string;
  gpa: string;
  details: string[];
}

export interface ProjectItem {
  name: string;
  description: string;
  bullets: string[];
  technologies: string[];
  url: string;
}

export interface SkillCategory {
  category: string;
  skills: string[];
}

export interface StructuredResume {
  contact: ContactInfo;
  summary: string;
  skills: string[];
  categorized_skills: SkillCategory[];
  experience: ExperienceItem[];
  projects: ProjectItem[];
  education: EducationItem[];
  certifications: string[];
  achievements: string[];
  detected_headings: string[];
  raw_sections: Record<string, string>;
  estimated_years_experience: number | null;
}

export interface DocumentMetadata {
  filename: string;
  extension: string;
  file_size_bytes: number;
  page_count: number;
  parser_used: string;
  ocr_used: boolean;
  has_tables: boolean;
  has_multiple_columns: boolean;
  has_images: boolean;
  has_text_boxes: boolean;
  has_headers_footers: boolean;
  is_image_only_pdf: boolean;
  is_encrypted: boolean;
  fonts_used: string[];
  unusual_bullets: string[];
  encoding: string;
  warnings: string[];
}

export interface ParsedResumeDocument {
  id: string;
  label: string;
  is_master: boolean;
  parent_resume_id: string | null;
  target_role: string;
  source_text: string;
  plain_text_preview: string;
  structured: StructuredResume;
  metadata: DocumentMetadata;
  created_at: string;
  updated_at: string;
}

export interface JobDescriptionAnalysis {
  id: string;
  title: string;
  company: string;
  raw_text: string;
  min_years_experience: number | null;
  required_education: string[];
  required_certifications: string[];
  preferred_certifications: string[];
  mandatory_requirements: string[];
  preferred_requirements: string[];
  technical_keywords: Record<string, string[]>;
  non_technical_keywords: string[];
  all_keywords: string[];
  created_at: string;
}

export interface ScoreDimension {
  key: string;
  label: string;
  score: number;
  weight: number;
  weighted_contribution: number;
  explanation: string;
  confidence: "high" | "medium" | "low";
}

export interface ScoringWeights {
  parsing: number;
  formatting: number;
  keywords: number;
  skills: number;
  experience: number;
  achievements: number;
  readability: number;
}

export interface ATSIssue {
  code: string;
  category: string;
  severity: "critical" | "high" | "medium" | "low" | "info";
  title: string;
  description: string;
  recommendation: string;
  affected_element: string;
  ats_ecosystems_impacted: string[];
}

export interface ATSProfileResult {
  id: string;
  name: string;
  compatibility_score: number;
  risk_level: "low" | "moderate" | "high";
  parsing_notes: string[];
  key_issues: string[];
  disclaimer: string;
}

export interface JobRequirementItem {
  requirement: string;
  importance: "mandatory" | "preferred" | "nice_to_have";
  category: string;
  exists_in_resume: boolean;
  match_type: "exact_match" | "semantic_match" | "related_skill" | "missing" | "unsupported";
  where_appears: string;
  evidence_quote: string;
  evidence_supported: boolean;
  recommended_improvement: string;
  clarification_required: boolean;
}

export interface KeywordDensityItem {
  keyword: string;
  category: string;
  jd_importance: string;
  resume_count: number;
  match_type: string;
  stuffing_warning: boolean;
}

export interface KeywordDensityReport {
  total_jd_keywords: number;
  matched_count: number;
  exact_match_count: number;
  semantic_match_count: number;
  related_skill_count: number;
  missing_count: number;
  repeated_keywords: KeywordDensityItem[];
  missing_keywords: string[];
  stuffing_warnings: string[];
  items: KeywordDensityItem[];
}

export interface ParsingSimulation {
  name: string;
  email: string;
  phone: string;
  location: string;
  summary_found: boolean;
  experience_entries_count: number;
  companies: string[];
  job_titles: string[];
  dates_detected: string[];
  skills_count: number;
  certifications_count: number;
  education_count: number;
  projects_count: number;
  reading_order_status: "ok" | "warning" | "broken";
  plain_text_issues: string[];
  extracted_sections: Record<string, unknown>;
}

export interface ATSAnalysisReport {
  id: string;
  resume_id: string;
  job_id: string | null;
  overall_score: number;
  confidence_level: "high" | "medium" | "low";
  dimensions: ScoreDimension[];
  weights_used: ScoringWeights;
  issues: ATSIssue[];
  ats_profiles: ATSProfileResult[];
  keyword_density: KeywordDensityReport | null;
  requirement_matrix: JobRequirementItem[];
  parsing_simulation: ParsingSimulation;
  plain_text_preview: string;
  achievement_findings: { location: string; type: string; bullet: string; recommendation: string }[];
  limitations: string[];
  disclaimer: string;
  created_at: string;
}

export interface AIProviderStatus {
  provider: string;
  model: string;
  has_api_key: boolean;
  masked_key: string;
  base_url: string;
  temperature: number;
  max_output_tokens: number;
  available_providers: {
    id: string;
    name: string;
    is_default: boolean;
    is_local: boolean;
    requires_key: boolean;
    default_model: string;
    models: { id: string; label: string }[];
    notes?: string;
    base_url?: string;
  }[];
  consent_granted: boolean;
  is_local_provider: boolean;
}

export interface ChangeProposal {
  id: string;
  section: string;
  item_index: number | null;
  bullet_index: number | null;
  original_text: string;
  proposed_text: string;
  reason: string;
  changes_meaning: boolean;
  requires_clarification: boolean;
  fabricated_warning: string | null;
  approval_status: "pending" | "approved" | "rejected";
}

export interface ReconstructionResult {
  resume_id: string;
  new_version_id: string;
  job_id: string | null;
  provider_used: string;
  model_used: string;
  used_offline_fallback: boolean;
  proposals: ChangeProposal[];
  reconstructed_summary: string;
  reconstructed_skills: SkillCategory[];
  reconstructed_resume: StructuredResume;
  token_usage_estimate: Record<string, number>;
  stage_statuses: { stage: string; status: string; mode?: string; reason?: string }[];
  integrity_warnings: string[];
  missing_info_questions: string[];
  missing_keywords?: string[];
  before_score?: number | null;
  after_score?: number | null;
  issues_fixed?: string[];
  actions_summary?: string[];
}

export interface IntegrityFlag {
  severity: string;
  category: string;
  field: string;
  original_value: string;
  new_value: string;
  message: string;
}

export interface DocumentValidationReport {
  export_id: string;
  resume_id: string;
  template_id: string;
  format_style: string;
  overall_validated: boolean;
  parsing_status: "passed" | "warning" | "failed";
  formatting_status: "passed" | "warning" | "failed";
  content_preservation_status: "passed" | "warning" | "failed";
  pdf_text_extractable: boolean | null;
  docx_reparsed_paragraphs: number;
  plain_text_preview: string;
  missing_elements: string[];
  unsupported_claims: string[];
  integrity_report: { passed: boolean; score: number; flags: IntegrityFlag[]; summary: string };
  before_score: number | null;
  after_score: number | null;
  issues_fixed: string[];
  issues_remaining: string[];
  recommendations: string[];
  files: Record<string, string>;
  created_at: string;
}

export interface TemplateInfo {
  id: string;
  name: string;
  description: string;
  font: string;
  best_for: string;
  is_default: boolean;
}

export interface PrivacyStatus {
  external_ai_consent: boolean;
  consent_provider: string;
  consent_timestamp: string;
  temp_file_ttl_minutes: number;
  stored_resumes_count: number;
  stored_jobs_count: number;
  stored_analyses_count: number;
  stored_exports_count: number;
  temp_files_count: number;
  local_only_mode: boolean;
}

export interface ExportRecord {
  id: string;
  resume_id: string;
  template_id: string;
  format_style: string;
  validation: DocumentValidationReport;
  created_at: string;
}
