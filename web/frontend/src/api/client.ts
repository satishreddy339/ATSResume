import type {
  AIProviderStatus,
  ATSAnalysisReport,
  ChangeProposal,
  DocumentValidationReport,
  ExportRecord,
  JobDescriptionAnalysis,
  ParsedResumeDocument,
  PrivacyStatus,
  ReconstructionResult,
  ScoringWeights,
  StructuredResume,
  TemplateInfo,
} from "../types/api";

async function req<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...options,
    headers: {
      ...(options?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(options?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = `Request failed (HTTP ${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => req<{ status: string; version: string; ocr_available: boolean; gemini_configured_via_env: boolean }>("/api/health"),

  loadSample: () =>
    req<{ resume: ParsedResumeDocument; job: JobDescriptionAnalysis; analysis: ATSAnalysisReport }>("/api/sample/load", {
      method: "POST",
    }),

  listResumes: () => req<ParsedResumeDocument[]>("/api/resumes"),
  uploadResume: (file: File, label: string, targetRole = "") => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("label", label);
    fd.append("target_role", targetRole);
    return req<ParsedResumeDocument>("/api/resumes/upload", { method: "POST", body: fd });
  },
  pasteResume: (text: string, label: string, targetRole = "") =>
    req<ParsedResumeDocument>("/api/resumes/paste", {
      method: "POST",
      body: JSON.stringify({ text, label, target_role: targetRole }),
    }),
  updateResume: (id: string, structured: StructuredResume, label?: string, targetRole?: string) =>
    req<ParsedResumeDocument>(`/api/resumes/${id}`, {
      method: "PUT",
      body: JSON.stringify({ structured, label, target_role: targetRole }),
    }),
  cloneVersion: (id: string, label: string, targetRole: string) =>
    req<ParsedResumeDocument>(`/api/resumes/${id}/versions`, {
      method: "POST",
      body: JSON.stringify({ label, target_role: targetRole }),
    }),
  deleteResume: (id: string) => req<{ deleted: boolean }>(`/api/resumes/${id}`, { method: "DELETE" }),

  listJobs: () => req<JobDescriptionAnalysis[]>("/api/jobs"),
  pasteJob: (text: string, title = "", company = "") =>
    req<JobDescriptionAnalysis>("/api/jobs/paste", {
      method: "POST",
      body: JSON.stringify({ text, title, company }),
    }),
  uploadJob: (file: File, title = "", company = "") => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("title", title);
    fd.append("company", company);
    return req<JobDescriptionAnalysis>("/api/jobs/upload", { method: "POST", body: fd });
  },
  deleteJob: (id: string) => req<{ deleted: boolean }>(`/api/jobs/${id}`, { method: "DELETE" }),

  runAnalysis: (resumeId: string, jobId?: string | null, weights?: ScoringWeights) =>
    req<ATSAnalysisReport>("/api/analysis/run", {
      method: "POST",
      body: JSON.stringify({ resume_id: resumeId, job_id: jobId || null, weights }),
    }),
  listAnalyses: (resumeId?: string) =>
    req<ATSAnalysisReport[]>(resumeId ? `/api/analysis?resume_id=${encodeURIComponent(resumeId)}` : "/api/analysis"),

  getAiStatus: () => req<AIProviderStatus>("/api/ai/status"),
  saveAiConfig: (payload: {
    provider: string;
    model: string;
    api_key?: string;
    base_url?: string;
    temperature: number;
    max_output_tokens: number;
    clear_api_key?: boolean;
  }) => req<AIProviderStatus>("/api/ai/config", { method: "POST", body: JSON.stringify(payload) }),
  testAiConnection: () =>
    req<{ connected: boolean; provider: string; model: string; message: string }>("/api/ai/test", { method: "POST" }),
  listAiModels: () => req<{ provider: string; models: string[] }>("/api/ai/models"),
  reconstruct: (resumeId: string, jobId: string | null, useAi: boolean, targetRole = "", versionLabel = "") =>
    req<ReconstructionResult>("/api/ai/reconstruct", {
      method: "POST",
      body: JSON.stringify({
        resume_id: resumeId,
        job_id: jobId,
        use_ai: useAi,
        target_role: targetRole,
        version_label: versionLabel,
      }),
    }),
  getProposals: (versionId: string) => req<ChangeProposal[]>(`/api/ai/proposals/${versionId}`),
  updateProposal: (proposalId: string, status: "approved" | "rejected" | "pending") =>
    req<ChangeProposal>(`/api/ai/proposals/${proposalId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),

  listTemplates: () => req<TemplateInfo[]>("/api/builder/templates"),
  generateExport: (payload: {
    resume_id: string;
    master_resume_id?: string | null;
    job_id?: string | null;
    template_id: string;
    format_style: string;
  }) => req<DocumentValidationReport>("/api/builder/generate", { method: "POST", body: JSON.stringify(payload) }),
  listExports: () => req<ExportRecord[]>("/api/builder/exports"),

  getPrivacyStatus: () => req<PrivacyStatus>("/api/privacy/status"),
  updateConsent: (consentGranted: boolean, provider: string) =>
    req<PrivacyStatus>("/api/privacy/consent", {
      method: "POST",
      body: JSON.stringify({
        consent_granted: consentGranted,
        provider,
        acknowledged_data_transfer: consentGranted,
      }),
    }),
  cleanupTemp: () => req<{ deleted_expired_files: number }>("/api/privacy/cleanup", { method: "POST" }),
  deleteAllData: () => req<{ wiped: boolean; files_deleted: number }>("/api/privacy/all", { method: "DELETE" }),
  getPrivacyPolicy: () => req<{ markdown: string }>("/api/privacy/policy"),
};
