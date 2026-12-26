import React, { useEffect, useState } from "react";
import {
  AlertTriangle, Check, CheckCircle2, Download, FileCheck2, FileText, Plus, Save, Sparkles, Trash2, X,
} from "lucide-react";
import type {
  AIProviderStatus,
  ChangeProposal,
  DocumentValidationReport,
  ParsedResumeDocument,
  ReconstructionResult,
  StructuredResume,
  TemplateInfo,
} from "../types/api";
import { api } from "../api/client";

export function ReconstructionPage({
  resume,
  aiStatus,
  result,
  proposals,
  onRun,
  onProposalAction,
  onQuickDownload,
  onOpenBuilder,
  onAddVerifiedSkills,
  busy,
}: {
  resume: ParsedResumeDocument | null;
  aiStatus: AIProviderStatus | null;
  result: ReconstructionResult | null;
  proposals: ChangeProposal[];
  onRun: (useAi: boolean) => void;
  onProposalAction: (id: string, status: "approved" | "rejected") => void;
  onQuickDownload: (resumeId: string, fmt: "pdf" | "docx" | "txt") => void;
  onOpenBuilder: () => void;
  onAddVerifiedSkills: (skills: string[]) => void;
  busy: boolean;
}) {
  const [checkedSkills, setCheckedSkills] = useState<string[]>([]);

  if (!resume) {
    return (
      <div className="card p-10 text-center text-sm text-slate-500">
        Upload a resume or load the sample scenario first.
      </div>
    );
  }

  const aiReady = Boolean(aiStatus?.is_local_provider || (aiStatus?.has_api_key && aiStatus?.consent_granted));
  const missingKws = result?.missing_keywords || [];

  const toggleSkill = (sk: string) => {
    setCheckedSkills((prev) => (prev.includes(sk) ? prev.filter((x) => x !== sk) : [...prev, sk]));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Resume Reconstruction &amp; Diff Review</h1>
          <p className="text-sm text-slate-500">Zero-fabrication mode: master resume is never overwritten automatically.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn-primary" disabled={busy} onClick={() => onRun(false)}>
            {busy ? "Processing..." : "Run Offline Rule-Based Cleanup"}
          </button>
          <button className="btn-secondary" disabled={busy || !aiReady} onClick={() => onRun(true)} title={aiReady ? "" : "Configure AI key and enable consent first"}>
            <Sparkles className="h-4 w-4" /> Reconstruct with {aiStatus?.provider || "Gemini"}
          </button>
        </div>
      </div>

      {!aiReady && (
        <div className="rounded-xl border border-sky-200 bg-sky-50 p-4 text-xs text-sky-900">
          <strong>Offline Mode Ready:</strong> Click <strong>Run Offline Rule-Based Cleanup</strong> anytime — it works 100% locally with zero API key needed. External AI ({aiStatus?.provider || "Gemini"}) is optional and requires an API key (in AI Config) plus explicit consent (in Privacy Settings).
        </div>
      )}

      {result && (
        <>
          <div className="card border-2 border-emerald-300 bg-emerald-50/40 p-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-start gap-3">
                <CheckCircle2 className="mt-0.5 h-7 w-7 shrink-0 text-emerald-600" />
                <div>
                  <h2 className="text-base font-bold text-slate-900">
                    Reconstruction Completed — Tailored Version Saved
                  </h2>
                  <p className="text-xs text-slate-600">
                    Provider: <strong>{result.provider_used}</strong> ({result.model_used}) ·{" "}
                    {result.before_score != null && result.after_score != null && (
                      <span>
                        ATS Score: <strong>{result.before_score.toFixed(1)}</strong> →{" "}
                        <strong className="text-emerald-700">{result.after_score.toFixed(1)}</strong>
                      </span>
                    )}
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <button className="btn-primary py-1.5 text-xs" disabled={busy} onClick={() => onQuickDownload(result.new_version_id, "pdf")}>
                  <Download className="h-3.5 w-3.5" /> Download PDF
                </button>
                <button className="btn-secondary py-1.5 text-xs" disabled={busy} onClick={() => onQuickDownload(result.new_version_id, "docx")}>
                  <Download className="h-3.5 w-3.5" /> Download DOCX
                </button>
                <button className="btn-secondary py-1.5 text-xs" disabled={busy} onClick={() => onQuickDownload(result.new_version_id, "txt")}>
                  <FileText className="h-3.5 w-3.5" /> TXT
                </button>
                <button className="btn-secondary py-1.5 text-xs" onClick={onOpenBuilder}>
                  Edit in Builder
                </button>
              </div>
            </div>

            {result.actions_summary && result.actions_summary.length > 0 && (
              <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-emerald-950">
                {result.actions_summary.map((item, idx) => <li key={idx}>{item}</li>)}
              </ul>
            )}

            {result.issues_fixed && result.issues_fixed.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {result.issues_fixed.map((fix, idx) => (
                  <span key={idx} className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
                    Fixed: {fix}
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="grid gap-4 sm:grid-cols-4">
            <div className="card p-4">
              <div className="text-xs text-slate-500">ATS Score (Before → After)</div>
              <div className="mt-1 text-xl font-bold text-slate-900">
                {result.before_score?.toFixed(0) ?? "—"} → <span className="text-emerald-600">{result.after_score?.toFixed(0) ?? "—"}</span>
              </div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Proposed Edits</div>
              <div className="mt-1 text-2xl font-bold text-indigo-600">{proposals.length}</div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Integrity Warnings</div>
              <div className={`mt-1 text-2xl font-bold ${result.integrity_warnings.length ? "text-rose-600" : "text-emerald-600"}`}>
                {result.integrity_warnings.length}
              </div>
            </div>
            <div className="card p-4">
              <div className="text-xs text-slate-500">Token Estimate</div>
              <div className="mt-1 text-sm font-bold text-slate-900">
                In: {result.token_usage_estimate.input_tokens || 0} / Out: {result.token_usage_estimate.output_tokens || 0}
              </div>
            </div>
          </div>
        </>
      )}

      {missingKws.length > 0 && (
        <div className="card p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <AlertTriangle className="h-4 w-4 text-amber-500" /> Verify Missing JD Skills (Honest Alignment Boost)
              </h3>
              <p className="text-xs text-slate-500">
                We never fabricate skills you do not have. Check <strong>only</strong> skills where you genuinely have hands-on experience to add them to your tailored version and re-score.
              </p>
            </div>
            <button
              className="btn-primary py-1.5 text-xs"
              disabled={busy || checkedSkills.length === 0}
              onClick={() => {
                onAddVerifiedSkills(checkedSkills);
                setCheckedSkills([]);
              }}
            >
              Add {checkedSkills.length} Confirmed Skill(s) &amp; Re-Score
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            {missingKws.map((kw) => {
              const active = checkedSkills.includes(kw);
              return (
                <label
                  key={kw}
                  className={`inline-flex cursor-pointer items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition ${
                    active ? "border-indigo-600 bg-indigo-50 text-indigo-800" : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  <input type="checkbox" checked={active} onChange={() => toggleSkill(kw)} className="h-3.5 w-3.5" />
                  {kw}
                </label>
              );
            })}
          </div>
        </div>
      )}

      {result?.missing_info_questions && result.missing_info_questions.length > 0 && (
        <div className="card p-5">
          <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <AlertTriangle className="h-4 w-4 text-amber-500" /> Clarification Questions (Missing Evidence)
          </h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slate-700">
            {result.missing_info_questions.map((q, i) => <li key={i}>{q}</li>)}
          </ul>
        </div>
      )}

      {proposals.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-sm font-bold uppercase tracking-wide text-slate-500">Before vs After Comparison</h2>
          {proposals.map((p) => (
            <div key={p.id} className="card p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-indigo-100 px-2 py-0.5 text-[11px] font-semibold uppercase text-indigo-700">
                    {p.section}
                  </span>
                  {p.changes_meaning && (
                    <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                      Meaning Change Flag
                    </span>
                  )}
                  <span className={`rounded px-2 py-0.5 text-[11px] font-semibold uppercase ${
                    p.approval_status === "approved" ? "bg-emerald-100 text-emerald-700"
                    : p.approval_status === "rejected" ? "bg-rose-100 text-rose-700"
                    : "bg-slate-100 text-slate-600"
                  }`}>
                    {p.approval_status}
                  </span>
                </div>
                <div className="flex gap-1.5">
                  <button onClick={() => onProposalAction(p.id, "approved")} className="inline-flex items-center gap-1 rounded-md border border-emerald-300 bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 hover:bg-emerald-100">
                    <Check className="h-3.5 w-3.5" /> Approve
                  </button>
                  <button onClick={() => onProposalAction(p.id, "rejected")} className="inline-flex items-center gap-1 rounded-md border border-rose-300 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100">
                    <X className="h-3.5 w-3.5" /> Reject
                  </button>
                </div>
              </div>
              <div className="mt-3 grid gap-3 md:grid-cols-2">
                <div className="rounded-lg border border-rose-200 bg-rose-50/50 p-3">
                  <div className="text-[10px] font-bold uppercase text-rose-600">Original</div>
                  <p className="mt-1 text-xs text-slate-800">{p.original_text || "(Empty)"}</p>
                </div>
                <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3">
                  <div className="text-[10px] font-bold uppercase text-emerald-700">Proposed Improvement</div>
                  <p className="mt-1 text-xs text-slate-900">{p.proposed_text}</p>
                </div>
              </div>
              <p className="mt-2 text-[11px] text-slate-500"><strong>Reason:</strong> {p.reason}</p>
              {p.fabricated_warning && (
                <p className="mt-1 rounded bg-rose-100 px-2 py-1 text-xs font-semibold text-rose-800">
                  Integrity Warning: {p.fabricated_warning}
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function BuilderExportPage({
  resume,
  validationReport,
  onSave,
  onGenerate,
  busy,
}: {
  resume: ParsedResumeDocument | null;
  validationReport: DocumentValidationReport | null;
  onSave: (s: StructuredResume) => void;
  onGenerate: (templateId: string, formatStyle: string) => void;
  busy: boolean;
}) {
  const [draft, setDraft] = useState<StructuredResume | null>(resume?.structured || null);
  const [templates, setTemplates] = useState<TemplateInfo[]>([]);
  const [templateId, setTemplateId] = useState("minimal_ats");
  const [formatStyle, setFormatStyle] = useState("chronological");

  useEffect(() => {
    setDraft(resume?.structured || null);
  }, [resume?.id]);

  useEffect(() => {
    api.listTemplates().then(setTemplates).catch(() => {});
  }, []);

  if (!resume || !draft) {
    return <div className="card p-10 text-center text-sm text-slate-500">Select or upload a resume to edit and export.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Resume Builder, Templates &amp; Export</h1>
          <p className="text-sm text-slate-500">Editing: <strong>{resume.label}</strong> ({resume.is_master ? "Master" : "Tailored Version"})</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn-secondary" disabled={busy} onClick={() => onSave(draft)}>
            <Save className="h-4 w-4" /> Save Changes
          </button>
          <button className="btn-primary" disabled={busy} onClick={() => onGenerate(templateId, formatStyle)}>
            <FileCheck2 className="h-4 w-4" /> Generate &amp; Validate DOCX/PDF/TXT
          </button>
        </div>
      </div>

      {/* Template & Format Picker */}
      <div className="card p-5">
        <div className="grid gap-4 md:grid-cols-3">
          <div className="md:col-span-2">
            <label className="text-xs font-bold uppercase text-slate-500">ATS-Safe Single-Column Template</label>
            <div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {templates.map((t) => (
                <button
                  key={t.id}
                  onClick={() => setTemplateId(t.id)}
                  className={`rounded-lg border p-2.5 text-left transition ${
                    templateId === t.id ? "border-indigo-600 bg-indigo-50 ring-1 ring-indigo-600" : "border-slate-200 hover:border-slate-300"
                  }`}
                >
                  <div className="text-xs font-bold text-slate-900">{t.name}</div>
                  <div className="mt-0.5 text-[10px] text-slate-500">{t.font} · {t.is_default ? "Default" : "ATS-validated"}</div>
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-xs font-bold uppercase text-slate-500">Resume Format Style</label>
            <select className="input mt-2" value={formatStyle} onChange={(e) => setFormatStyle(e.target.value)}>
              <option value="chronological">Reverse-Chronological (Recommended)</option>
              <option value="combination">Combination (Skills + Experience)</option>
              <option value="functional">Functional (Skills-First)</option>
            </select>
            <p className="mt-2 text-[11px] text-slate-500">
              All exports use single-column flow, standard fonts, no tables, no text boxes, and searchable text-based PDFs.
            </p>
          </div>
        </div>
      </div>

      {/* Validation Report & Downloads */}
      {validationReport && (
        <div className={`card border-2 p-5 ${validationReport.overall_validated ? "border-emerald-300 bg-emerald-50/40" : "border-amber-300 bg-amber-50/40"}`}>
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              {validationReport.overall_validated
                ? <CheckCircle2 className="h-8 w-8 text-emerald-600" />
                : <AlertTriangle className="h-8 w-8 text-amber-600" />}
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  {validationReport.overall_validated ? "Validation Passed — Ready to Download" : "Validation Warnings — Review Before Sending"}
                </h2>
                <p className="text-xs text-slate-600">
                  Parsing: <strong>{validationReport.parsing_status}</strong> · Formatting: <strong>{validationReport.formatting_status}</strong> · Integrity: <strong>{validationReport.content_preservation_status}</strong> · PDF Searchable: <strong>{validationReport.pdf_text_extractable ? "Yes" : "No"}</strong>
                </p>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {validationReport.files.docx && (
                <a className="btn-primary text-xs" href={validationReport.files.docx} download>
                  <Download className="h-3.5 w-3.5" /> DOCX (Primary)
                </a>
              )}
              {validationReport.files.pdf && (
                <a className="btn-secondary text-xs" href={validationReport.files.pdf} download>
                  <Download className="h-3.5 w-3.5" /> Searchable PDF
                </a>
              )}
              {validationReport.files.txt && (
                <a className="btn-secondary text-xs" href={validationReport.files.txt} download>
                  <FileText className="h-3.5 w-3.5" /> Plain TXT
                </a>
              )}
            </div>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-3 text-xs">
            <div className="rounded-lg bg-white p-3 border border-slate-200">
              <div className="text-slate-500">Before → After ATS Score</div>
              <div className="mt-1 text-lg font-bold text-slate-900">
                {validationReport.before_score?.toFixed(1) ?? "—"} → <span className="text-emerald-600">{validationReport.after_score?.toFixed(1) ?? "—"}</span>
              </div>
            </div>
            <div className="rounded-lg bg-white p-3 border border-slate-200">
              <div className="text-slate-500">Issues Fixed</div>
              <div className="mt-1 font-semibold text-emerald-700">{validationReport.issues_fixed.length ? validationReport.issues_fixed.join(", ") : "Already clean"}</div>
            </div>
            <div className="rounded-lg bg-white p-3 border border-slate-200">
              <div className="text-slate-500">Factual Integrity Score</div>
              <div className="mt-1 text-lg font-bold text-indigo-600">{validationReport.integrity_report.score}%</div>
            </div>
          </div>
          {validationReport.missing_elements.length > 0 && (
            <div className="mt-3 text-xs text-rose-700">
              <strong>Missing Elements:</strong> {validationReport.missing_elements.join(" | ")}
            </div>
          )}
          {validationReport.unsupported_claims.length > 0 && (
            <div className="mt-2 text-xs text-rose-700">
              <strong>Unsupported Claims Flagged:</strong> {validationReport.unsupported_claims.join(" | ")}
            </div>
          )}
        </div>
      )}

      {/* Structured Editor */}
      <div className="card p-6 space-y-5">
        <h3 className="text-sm font-bold uppercase tracking-wide text-slate-500">Contact &amp; Summary</h3>
        <div className="grid gap-3 sm:grid-cols-3">
          {(["full_name", "email", "phone", "location", "linkedin", "github"] as const).map((field) => (
            <div key={field}>
              <label className="text-[11px] font-semibold uppercase text-slate-500">{field.replace("_", " ")}</label>
              <input
                className="input mt-1"
                value={draft.contact[field]}
                onChange={(e) => setDraft({ ...draft, contact: { ...draft.contact, [field]: e.target.value } })}
              />
            </div>
          ))}
        </div>
        <div>
          <label className="text-[11px] font-semibold uppercase text-slate-500">Professional Summary</label>
          <textarea
            rows={3}
            className="input mt-1"
            value={draft.summary}
            onChange={(e) => setDraft({ ...draft, summary: e.target.value })}
          />
        </div>

        <div>
          <label className="text-[11px] font-semibold uppercase text-slate-500">Technical Skills (comma-separated)</label>
          <textarea
            rows={2}
            className="input mt-1"
            value={draft.skills.join(", ")}
            onChange={(e) => setDraft({ ...draft, skills: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })}
          />
        </div>

        <div className="space-y-4">
          <h3 className="text-sm font-bold uppercase tracking-wide text-slate-500">Professional Experience</h3>
          {draft.experience.map((exp, ei) => (
            <div key={ei} className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-3">
              <div className="grid gap-2 sm:grid-cols-3">
                <input className="input" placeholder="Job Title" value={exp.title}
                  onChange={(e) => {
                    const next = [...draft.experience]; next[ei] = { ...exp, title: e.target.value }; setDraft({ ...draft, experience: next });
                  }} />
                <input className="input" placeholder="Company" value={exp.company}
                  onChange={(e) => {
                    const next = [...draft.experience]; next[ei] = { ...exp, company: e.target.value }; setDraft({ ...draft, experience: next });
                  }} />
                <input className="input" placeholder="Dates (Mon YYYY - Mon YYYY)" value={exp.dates_raw}
                  onChange={(e) => {
                    const next = [...draft.experience]; next[ei] = { ...exp, dates_raw: e.target.value }; setDraft({ ...draft, experience: next });
                  }} />
              </div>
              <div className="space-y-2">
                {exp.bullets.map((b, bi) => (
                  <div key={bi} className="flex gap-2">
                    <textarea
                      rows={2}
                      className="input text-xs"
                      value={b}
                      onChange={(e) => {
                        const next = [...draft.experience];
                        const nb = [...exp.bullets]; nb[bi] = e.target.value;
                        next[ei] = { ...exp, bullets: nb };
                        setDraft({ ...draft, experience: next });
                      }}
                    />
                    <button
                      className="rounded-lg border border-slate-300 px-2 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                      onClick={() => {
                        const next = [...draft.experience];
                        next[ei] = { ...exp, bullets: exp.bullets.filter((_, idx) => idx !== bi) };
                        setDraft({ ...draft, experience: next });
                      }}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
                <button
                  className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline"
                  onClick={() => {
                    const next = [...draft.experience];
                    next[ei] = { ...exp, bullets: [...exp.bullets, ""] };
                    setDraft({ ...draft, experience: next });
                  }}
                >
                  <Plus className="h-3.5 w-3.5" /> Add Bullet
                </button>
              </div>
            </div>
          ))}
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="text-[11px] font-semibold uppercase text-slate-500">Certifications (one per line)</label>
            <textarea
              rows={3}
              className="input mt-1"
              value={draft.certifications.join("\n")}
              onChange={(e) => setDraft({ ...draft, certifications: e.target.value.split("\n").map((s) => s.trim()).filter(Boolean) })}
            />
          </div>
          <div>
            <label className="text-[11px] font-semibold uppercase text-slate-500">Achievements (one per line)</label>
            <textarea
              rows={3}
              className="input mt-1"
              value={draft.achievements.join("\n")}
              onChange={(e) => setDraft({ ...draft, achievements: e.target.value.split("\n").map((s) => s.trim()).filter(Boolean) })}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
