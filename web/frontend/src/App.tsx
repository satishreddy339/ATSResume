import React, { useEffect, useState } from "react";
import {
  AlertCircle, Bot, CheckCircle2, FileCheck2, FileSearch, FolderKanban, Home, LayoutDashboard, Loader2, Lock, PlayCircle, Sparkles, UploadCloud,
} from "lucide-react";
import { api } from "./api/client";
import type {
  AIProviderStatus,
  ATSAnalysisReport,
  ChangeProposal,
  DocumentValidationReport,
  JobDescriptionAnalysis,
  ParsedResumeDocument,
  ReconstructionResult,
  ScoringWeights,
  StructuredResume,
} from "./types/api";
import { AtsDashboardPage, JobMatrixPage } from "./pages/AnalyzerPages";
import { BuilderExportPage, ReconstructionPage } from "./pages/BuilderPages";
import { AiConfigPage, LibraryPage, PrivacyPage } from "./pages/SettingsPages";
import { ScoreRing } from "./components/ScoreWidgets";

type NavKey = "home" | "upload" | "analyzer" | "matrix" | "reconstruct" | "builder" | "ai" | "library" | "privacy";

interface UploadStatus {
  state: "idle" | "uploading" | "success" | "error";
  filename?: string;
  sizeBytes?: number;
  message?: string;
  doc?: ParsedResumeDocument;
}

export default function App() {
  const [nav, setNav] = useState<NavKey>("home");
  const [resumes, setResumes] = useState<ParsedResumeDocument[]>([]);
  const [jobs, setJobs] = useState<JobDescriptionAnalysis[]>([]);
  const [activeResumeId, setActiveResumeId] = useState<string | null>(null);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [report, setReport] = useState<ATSAnalysisReport | null>(null);
  const [aiStatus, setAiStatus] = useState<AIProviderStatus | null>(null);
  const [recResult, setRecResult] = useState<ReconstructionResult | null>(null);
  const [proposals, setProposals] = useState<ChangeProposal[]>([]);
  const [validation, setValidation] = useState<DocumentValidationReport | null>(null);
  const [health, setHealth] = useState<{ version: string; ocr_available: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<{ msg: string; err: boolean } | null>(null);

  // Upload form state
  const [pasteResumeText, setPasteResumeText] = useState("");
  const [resumeLabel, setResumeLabel] = useState("Master Resume");
  const [jdText, setJdText] = useState("");
  const [jdTitle, setJdTitle] = useState("");
  const [uploadStatus, setUploadStatus] = useState<UploadStatus>({ state: "idle" });
  const [jdStatus, setJdStatus] = useState<{ state: "idle" | "uploading" | "success" | "error"; message?: string; jd?: JobDescriptionAnalysis }>({ state: "idle" });

  const notify = (msg: string, err = false) => {
    setToast({ msg, err });
    setTimeout(() => setToast(null), 5000);
  };

  const refreshAll = async () => {
    try {
      const [h, rs, js, ai, ans] = await Promise.all([
        api.health(),
        api.listResumes(),
        api.listJobs(),
        api.getAiStatus(),
        api.listAnalyses(),
      ]);
      setHealth(h);
      setResumes(rs);
      setJobs(js);
      setAiStatus(ai);
      if (rs.length && !activeResumeId) setActiveResumeId(rs[0].id);
      if (js.length && !activeJobId) setActiveJobId(js[0].id);
      if (ans.length && !report) setReport(ans[0]);
    } catch {
      // backend starting
    }
  };

  useEffect(() => {
    refreshAll();
  }, []);

  const activeResume = resumes.find((r) => r.id === activeResumeId) || null;
  const activeJob = jobs.find((j) => j.id === activeJobId) || null;

  const runAnalysis = async (rid?: string, jid?: string | null, weights?: ScoringWeights) => {
    const r = rid || activeResumeId;
    if (!r) return;
    setBusy(true);
    try {
      const rep = await api.runAnalysis(r, jid === undefined ? activeJobId : jid, weights);
      setReport(rep);
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Analysis failed", true);
    } finally {
      setBusy(false);
    }
  };

  const handleLoadSample = async () => {
    setBusy(true);
    try {
      const data = await api.loadSample();
      await refreshAll();
      setActiveResumeId(data.resume.id);
      setActiveJobId(data.job.id);
      setReport(data.analysis);
      setUploadStatus({ state: "success", filename: data.resume.metadata.filename, sizeBytes: data.resume.metadata.file_size_bytes, doc: data.resume, message: "Loaded sample resume." });
      setJdStatus({ state: "success", jd: data.job, message: "Loaded sample job description." });
      setNav("analyzer");
      notify("Loaded 9.5-yr Cloud/DevOps FinTech sample scenario!");
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Failed to load sample", true);
    } finally {
      setBusy(false);
    }
  };

  const handleResumeUpload = async (file: File) => {
    setBusy(true);
    setUploadStatus({ state: "uploading", filename: file.name, sizeBytes: file.size, message: `Uploading and parsing ${file.name}...` });
    try {
      const doc = await api.uploadResume(file, resumeLabel || file.name);
      setResumes((prev) => [doc, ...prev]);
      setActiveResumeId(doc.id);
      setUploadStatus({
        state: "success",
        filename: doc.metadata.filename,
        sizeBytes: doc.metadata.file_size_bytes,
        doc,
        message: `Successfully attached and parsed ${doc.metadata.filename}.`,
      });
      await runAnalysis(doc.id, activeJobId);
      notify(`Parsed ${doc.metadata.filename} successfully!`);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Upload failed";
      setUploadStatus({ state: "error", filename: file.name, sizeBytes: file.size, message: msg });
      notify(msg, true);
    } finally {
      setBusy(false);
    }
  };

  const handlePasteResume = async () => {
    if (!pasteResumeText.trim()) return;
    setBusy(true);
    setUploadStatus({ state: "uploading", filename: "Pasted text", message: "Parsing pasted resume text..." });
    try {
      const doc = await api.pasteResume(pasteResumeText, resumeLabel);
      setResumes((prev) => [doc, ...prev]);
      setActiveResumeId(doc.id);
      setPasteResumeText("");
      setUploadStatus({ state: "success", filename: doc.metadata.filename, sizeBytes: doc.metadata.file_size_bytes, doc, message: "Pasted resume parsed and ready!" });
      await runAnalysis(doc.id, activeJobId);
      notify("Parsed pasted resume text!");
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "Parse failed";
      setUploadStatus({ state: "error", message: msg });
      notify(msg, true);
    } finally {
      setBusy(false);
    }
  };

  const handlePasteJd = async () => {
    if (!jdText.trim()) return;
    setBusy(true);
    setJdStatus({ state: "uploading", message: "Analyzing job description..." });
    try {
      const jd = await api.pasteJob(jdText, jdTitle);
      setJobs((prev) => [jd, ...prev]);
      setActiveJobId(jd.id);
      setJdStatus({ state: "success", jd, message: `Analyzed JD: ${jd.title}` });
      if (activeResumeId) await runAnalysis(activeResumeId, jd.id);
      notify(`Analyzed JD: ${jd.title}`);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "JD analysis failed";
      setJdStatus({ state: "error", message: msg });
      notify(msg, true);
    } finally {
      setBusy(false);
    }
  };

  const handleJdUpload = async (file: File) => {
    setBusy(true);
    setJdStatus({ state: "uploading", message: `Parsing JD file ${file.name}...` });
    try {
      const jd = await api.uploadJob(file, jdTitle);
      setJobs((prev) => [jd, ...prev]);
      setActiveJobId(jd.id);
      setJdStatus({ state: "success", jd, message: `Uploaded & analyzed ${file.name}` });
      if (activeResumeId) await runAnalysis(activeResumeId, jd.id);
      notify(`Analyzed JD file: ${file.name}`);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : "JD upload failed";
      setJdStatus({ state: "error", message: msg });
      notify(msg, true);
    } finally {
      setBusy(false);
    }
  };

  const handleReconstruct = async (useAi: boolean) => {
    if (!activeResumeId) return;
    setBusy(true);
    try {
      const res = await api.reconstruct(activeResumeId, activeJobId, useAi);
      setRecResult(res);
      setProposals(res.proposals);
      await refreshAll();
      setActiveResumeId(res.new_version_id);
      // Immediately load fresh analysis report for the reconstructed version
      await runAnalysis(res.new_version_id, activeJobId);
      notify(
        `Optimized version saved! Score: ${res.before_score?.toFixed(0) ?? "—"} → ${res.after_score?.toFixed(0) ?? "—"} (${res.proposals.length} edit proposal(s)).`
      );
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Reconstruction failed", true);
    } finally {
      setBusy(false);
    }
  };

  const handleAddVerifiedSkills = async (confirmedSkills: string[]) => {
    if (!activeResume || confirmedSkills.length === 0) return;
    setBusy(true);
    try {
      const existingLow = new Set(activeResume.structured.skills.map((s) => s.toLowerCase()));
      const additions = confirmedSkills.filter((s) => !existingLow.has(s.toLowerCase()));
      if (additions.length === 0) return;
      const updatedStructured: StructuredResume = {
        ...activeResume.structured,
        skills: [...activeResume.structured.skills, ...additions],
      };
      const updated = await api.updateResume(activeResume.id, updatedStructured);
      setResumes((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      await runAnalysis(updated.id, activeJobId);
      setRecResult((prev) =>
        prev
          ? {
              ...prev,
              missing_keywords: (prev.missing_keywords || []).filter(
                (k) => !additions.some((a) => a.toLowerCase() === k.toLowerCase())
              ),
            }
          : prev
      );
      notify(`Added ${additions.length} confirmed skill(s) and re-scored!`);
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Failed to update skills", true);
    } finally {
      setBusy(false);
    }
  };

  const handleProposalAction = async (id: string, status: "approved" | "rejected") => {
    try {
      const updated = await api.updateProposal(id, status);
      setProposals((prev) => prev.map((p) => (p.id === id ? updated : p)));
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Update failed", true);
    }
  };

  const handleSaveDraft = async (s: StructuredResume) => {
    if (!activeResumeId) return;
    setBusy(true);
    try {
      const updated = await api.updateResume(activeResumeId, s);
      setResumes((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      await runAnalysis(updated.id, activeJobId);
      notify("Saved resume changes & re-scored.");
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Save failed", true);
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateExport = async (templateId: string, formatStyle: string) => {
    if (!activeResume) return;
    setBusy(true);
    try {
      const val = await api.generateExport({
        resume_id: activeResume.id,
        master_resume_id: activeResume.parent_resume_id || activeResume.id,
        job_id: activeJobId,
        template_id: templateId,
        format_style: formatStyle,
      });
      setValidation(val);
      notify(val.overall_validated ? "DOCX, searchable PDF & TXT validated!" : "Generated with warnings — review report.");
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Export failed", true);
    } finally {
      setBusy(false);
    }
  };

  const handleQuickDownload = async (resumeId: string, fmt: "pdf" | "docx" | "txt") => {
    setBusy(true);
    try {
      const target = resumes.find((r) => r.id === resumeId);
      const val = await api.generateExport({
        resume_id: resumeId,
        master_resume_id: target?.parent_resume_id || resumeId,
        job_id: activeJobId,
        template_id: "minimal_ats",
        format_style: "chronological",
      });
      setValidation(val);
      const url = val.files[fmt];
      if (url) {
        const a = document.createElement("a");
        a.href = url;
        const safeLabel = (target?.label || "ATS_Resume").replace(/[^A-Za-z0-9_-]+/g, "_").slice(0, 48);
        a.download = `${safeLabel}.${fmt}`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        notify(`Downloaded ${fmt.toUpperCase()} (${safeLabel}.${fmt})`);
      }
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : `Failed to generate ${fmt.toUpperCase()}`, true);
    } finally {
      setBusy(false);
    }
  };

  const navItems: { key: NavKey; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { key: "home", label: "Home", icon: Home },
    { key: "upload", label: "Upload & JD", icon: UploadCloud },
    { key: "analyzer", label: "ATS Analyzer", icon: LayoutDashboard },
    { key: "matrix", label: "Job Matrix", icon: FileSearch },
    { key: "reconstruct", label: "AI Reconstruct", icon: Sparkles },
    { key: "builder", label: "Builder & Export", icon: FileCheck2 },
    { key: "ai", label: "AI Config", icon: Bot },
    { key: "library", label: "Resume Library", icon: FolderKanban },
    { key: "privacy", label: "Privacy", icon: Lock },
  ];

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col bg-slate-900 text-slate-200 md:flex">
        <div className="border-b border-slate-800 px-5 py-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 font-bold text-white">AR</div>
            <div>
              <div className="text-sm font-bold text-white">ATSResume</div>
              <div className="text-[11px] text-slate-400">Local-First · Gemini-First</div>
            </div>
          </div>
        </div>
        <nav className="flex-1 space-y-1 p-3">
          {navItems.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              onClick={() => setNav(key)}
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                nav === key ? "bg-indigo-600 text-white" : "text-slate-300 hover:bg-slate-800 hover:text-white"
              }`}
            >
              <Icon className="h-4 w-4" /> {label}
            </button>
          ))}
        </nav>
        <div className="border-t border-slate-800 p-4 text-[11px] text-slate-400 space-y-1">
          <div>Backend: <span className="text-emerald-400">{health ? `Online v${health.version}` : "Connecting..."}</span></div>
          <div>OCR (Tesseract): {health?.ocr_available ? "Ready" : "Unavailable"}</div>
          <div>Mode: {aiStatus?.consent_granted ? `AI (${aiStatus.provider})` : "Strict Local-Only"}</div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-auto p-6 lg:p-8">
        {/* Mobile nav */}
        <div className="mb-4 flex gap-1.5 overflow-x-auto pb-2 md:hidden">
          {navItems.map(({ key, label }) => (
            <button key={key} onClick={() => setNav(key)} className={`shrink-0 rounded-full px-3 py-1.5 text-xs font-semibold ${nav === key ? "bg-indigo-600 text-white" : "bg-white border border-slate-200 text-slate-700"}`}>
              {label}
            </button>
          ))}
        </div>

        {/* Active context bar */}
        {(activeResume || activeJob) && nav !== "home" && (
          <div className="mb-5 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-xs text-slate-600">
            <div>
              <strong>Resume:</strong> {activeResume?.label || "None"} &nbsp;·&nbsp; <strong>Target JD:</strong> {activeJob?.title || "None"}
            </div>
            {activeResume && (
              <button className="font-semibold text-indigo-600 hover:underline" disabled={busy} onClick={() => runAnalysis()}>
                Re-run Analysis
              </button>
            )}
          </div>
        )}

        {toast && (
          <div className={`fixed bottom-5 right-5 z-50 rounded-lg px-4 py-3 text-sm font-medium text-white shadow-lg ${toast.err ? "bg-rose-600" : "bg-slate-900"}`}>
            {toast.msg}
          </div>
        )}

        {nav === "home" && (
          <div className="space-y-6">
            <div className="rounded-2xl bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 p-8 text-white shadow-sm">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-indigo-200">
                100% Local-First · Zero Fabrication · Gemini-First AI
              </div>
              <h1 className="mt-4 text-3xl font-bold tracking-tight">AI Resume Analyzer &amp; Universal ATS Builder</h1>
              <p className="mt-2 max-w-2xl text-sm text-slate-300">
                Parse DOCX, PDF, TXT, RTF, and scanned images locally. Evaluate compatibility against 13 ATS profiles, map job requirements honestly, reconstruct with Gemini or offline rules, and export validated DOCX &amp; searchable PDF resumes.
              </p>
              <div className="mt-6 flex flex-wrap gap-3">
                <button className="btn-primary bg-indigo-500 hover:bg-indigo-400" onClick={() => setNav("upload")}>
                  <UploadCloud className="h-4 w-4" /> Upload Resume &amp; JD
                </button>
                <button className="inline-flex items-center gap-2 rounded-lg bg-white/10 px-4 py-2 text-sm font-medium text-white hover:bg-white/20" disabled={busy} onClick={handleLoadSample}>
                  <PlayCircle className="h-4 w-4" /> Load 9.5-yr Cloud/DevOps Sample Demo
                </button>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <div className="card p-5">
                <div className="text-xs font-bold uppercase text-slate-400">Stored Resumes</div>
                <div className="mt-1 text-3xl font-bold text-slate-900">{resumes.length}</div>
                <p className="mt-1 text-xs text-slate-500">Master resumes stay immutable; versions stay separated.</p>
              </div>
              <div className="card p-5">
                <div className="text-xs font-bold uppercase text-slate-400">ATS Profiles</div>
                <div className="mt-1 text-3xl font-bold text-indigo-600">13</div>
                <p className="mt-1 text-xs text-slate-500">Workday, Greenhouse, Lever, Taleo, iCIMS, Ashby &amp; more.</p>
              </div>
              <div className="card flex items-center justify-between p-5">
                <div>
                  <div className="text-xs font-bold uppercase text-slate-400">Latest ATS Score</div>
                  <div className="mt-1 text-3xl font-bold text-slate-900">{report ? Math.round(report.overall_score) : "—"}</div>
                  <p className="mt-1 text-xs text-slate-500">{report ? report.confidence_level + " confidence" : "Run an analysis"}</p>
                </div>
                {report && <ScoreRing score={report.overall_score} label="" size={72} />}
              </div>
            </div>
          </div>
        )}

        {nav === "upload" && (
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card p-6 space-y-4">
              <h2 className="text-lg font-bold text-slate-900">1. Upload or Paste Resume</h2>
              <input className="input" placeholder="Label (e.g., Master Resume 2026)" value={resumeLabel} onChange={(e) => setResumeLabel(e.target.value)} />
              <label
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  const f = e.dataTransfer.files?.[0];
                  if (f) handleResumeUpload(f);
                }}
                className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition ${
                  uploadStatus.state === "success"
                    ? "border-emerald-400 bg-emerald-50/60"
                    : uploadStatus.state === "error"
                    ? "border-rose-400 bg-rose-50/60"
                    : uploadStatus.state === "uploading"
                    ? "border-indigo-400 bg-indigo-50/60"
                    : "border-slate-300 bg-slate-50 hover:border-indigo-400"
                }`}
              >
                {uploadStatus.state === "uploading" ? (
                  <Loader2 className="h-8 w-8 animate-spin text-indigo-600" />
                ) : uploadStatus.state === "success" ? (
                  <CheckCircle2 className="h-8 w-8 text-emerald-600" />
                ) : uploadStatus.state === "error" ? (
                  <AlertCircle className="h-8 w-8 text-rose-600" />
                ) : (
                  <UploadCloud className="h-8 w-8 text-indigo-500" />
                )}
                <span className="mt-2 text-sm font-semibold text-slate-800">
                  {uploadStatus.state === "uploading"
                    ? `Parsing ${uploadStatus.filename || "file"}...`
                    : uploadStatus.state === "success"
                    ? `Attached: ${uploadStatus.filename}`
                    : "Click or drag & drop DOCX, PDF, TXT, RTF, PNG, or JPG"}
                </span>
                <span className="mt-1 text-xs text-slate-500">
                  {uploadStatus.state === "success"
                    ? "Click or drop again to upload a different resume"
                    : "Scanned PDFs & images use local Tesseract OCR automatically"}
                </span>
                <input
                  type="file"
                  className="hidden"
                  accept=".pdf,.docx,.txt,.rtf,.png,.jpg,.jpeg"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handleResumeUpload(f);
                    e.currentTarget.value = "";
                  }}
                />
              </label>

              {uploadStatus.state === "success" && uploadStatus.doc && (
                <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-950 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2 font-bold text-emerald-800">
                      <CheckCircle2 className="h-4 w-4" /> Resume Attached &amp; Parsed Successfully
                    </div>
                    <span className="rounded-full bg-emerald-200/70 px-2 py-0.5 text-[10px] font-semibold uppercase">
                      {uploadStatus.doc.metadata.parser_used}{uploadStatus.doc.metadata.ocr_used ? " + OCR" : ""}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-1 text-[11px]">
                    <div><strong>File:</strong> {uploadStatus.doc.metadata.filename}</div>
                    <div><strong>Size:</strong> {((uploadStatus.sizeBytes || uploadStatus.doc.metadata.file_size_bytes) / 1024).toFixed(1)} KB</div>
                    <div><strong>Name:</strong> {uploadStatus.doc.structured.contact.full_name || "Not detected"}</div>
                    <div><strong>Email:</strong> {uploadStatus.doc.structured.contact.email || "Not detected"}</div>
                    <div><strong>Roles:</strong> {uploadStatus.doc.structured.experience.length}</div>
                    <div><strong>Skills:</strong> {uploadStatus.doc.structured.skills.length}</div>
                  </div>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <button className="btn-primary py-1 text-xs" onClick={() => setNav("analyzer")}>
                      View ATS Analyzer
                    </button>
                    <button className="btn-secondary py-1 text-xs" onClick={() => setNav("reconstruct")}>
                      Go to Reconstruct
                    </button>
                  </div>
                </div>
              )}

              {uploadStatus.state === "error" && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
                  <strong>Upload Failed ({uploadStatus.filename || "file"}):</strong> {uploadStatus.message}
                </div>
              )}

              <div>
                <label className="text-xs font-semibold text-slate-500">Or paste resume text</label>
                <textarea rows={5} className="input mt-1 font-mono text-xs" placeholder="Paste raw resume text..." value={pasteResumeText} onChange={(e) => setPasteResumeText(e.target.value)} />
              </div>
              <button className="btn-primary w-full" disabled={busy || !pasteResumeText.trim()} onClick={handlePasteResume}>
                {busy ? "Parsing..." : "Parse Pasted Resume"}
              </button>
            </div>

            <div className="card p-6 space-y-4">
              <h2 className="text-lg font-bold text-slate-900">2. Target Job Description</h2>
              <input className="input" placeholder="Job Title (optional — auto-detected)" value={jdTitle} onChange={(e) => setJdTitle(e.target.value)} />
              <label className="flex cursor-pointer items-center justify-center gap-2 rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-xs font-semibold text-slate-700 hover:border-indigo-400">
                <UploadCloud className="h-4 w-4 text-indigo-500" />
                Upload JD File (PDF, DOCX, TXT, RTF)
                <input
                  type="file"
                  className="hidden"
                  accept=".pdf,.docx,.txt,.rtf"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) handleJdUpload(f);
                    e.currentTarget.value = "";
                  }}
                />
              </label>
              <textarea rows={10} className="input text-xs" placeholder="Or paste the target job description here..." value={jdText} onChange={(e) => setJdText(e.target.value)} />
              <button className="btn-primary w-full" disabled={busy || !jdText.trim()} onClick={handlePasteJd}>
                {busy ? "Analyzing..." : "Analyze JD & Build Matrix"}
              </button>

              {jdStatus.state === "uploading" && (
                <div className="flex items-center gap-2 rounded-lg border border-indigo-200 bg-indigo-50 p-3 text-xs text-indigo-800">
                  <Loader2 className="h-4 w-4 animate-spin" /> {jdStatus.message}
                </div>
              )}

              {jdStatus.state === "success" && jdStatus.jd && (
                <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-xs text-emerald-950 space-y-2">
                  <div className="flex items-center gap-2 font-bold text-emerald-800">
                    <CheckCircle2 className="h-4 w-4" /> Job Description Analyzed &amp; Attached
                  </div>
                  <div className="text-[11px]">
                    <strong>Title:</strong> {jdStatus.jd.title} · <strong>{jdStatus.jd.all_keywords.length}</strong> keywords extracted
                    {jdStatus.jd.min_years_experience ? ` · ${jdStatus.jd.min_years_experience}+ yrs` : ""}
                  </div>
                  <div className="flex flex-wrap gap-2 pt-1">
                    <button className="btn-primary py-1 text-xs" onClick={() => setNav("matrix")}>View Job Matrix</button>
                    <button className="btn-secondary py-1 text-xs" onClick={() => setNav("analyzer")}>View ATS Score</button>
                  </div>
                </div>
              )}

              {jdStatus.state === "error" && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
                  <strong>JD Error:</strong> {jdStatus.message}
                </div>
              )}
            </div>
          </div>
        )}

        {nav === "analyzer" && (
          <AtsDashboardPage
            report={report}
            busy={busy}
            onRerunWeights={(w) => runAnalysis(undefined, undefined, w)}
            onQuickDownload={activeResumeId ? (fmt) => handleQuickDownload(activeResumeId, fmt) : undefined}
            onGoReconstruct={() => setNav("reconstruct")}
          />
        )}
        {nav === "matrix" && <JobMatrixPage report={report} job={activeJob} />}
        {nav === "reconstruct" && (
          <ReconstructionPage
            resume={activeResume}
            aiStatus={aiStatus}
            result={recResult}
            proposals={proposals}
            onRun={handleReconstruct}
            onProposalAction={handleProposalAction}
            onQuickDownload={handleQuickDownload}
            onOpenBuilder={() => setNav("builder")}
            onAddVerifiedSkills={handleAddVerifiedSkills}
            busy={busy}
          />
        )}
        {nav === "builder" && (
          <BuilderExportPage
            resume={activeResume}
            validationReport={validation}
            onSave={handleSaveDraft}
            onGenerate={handleGenerateExport}
            busy={busy}
          />
        )}
        {nav === "ai" && <AiConfigPage aiStatus={aiStatus} onSaved={setAiStatus} notify={notify} />}
        {nav === "library" && (
          <LibraryPage
            resumes={resumes}
            activeId={activeResumeId}
            busy={busy}
            onQuickDownload={handleQuickDownload}
            onSelect={async (id) => {
              setActiveResumeId(id);
              await runAnalysis(id, activeJobId);
              setNav("analyzer");
            }}
            onClone={async (id, label, role) => {
              const c = await api.cloneVersion(id, label, role);
              setResumes((prev) => [c, ...prev]);
              notify(`Created tailored version: ${c.label}`);
            }}
            onDelete={async (id) => {
              await api.deleteResume(id);
              setResumes((prev) => prev.filter((r) => r.id !== id));
              if (activeResumeId === id) setActiveResumeId(null);
              notify("Deleted resume.");
            }}
          />
        )}
        {nav === "privacy" && <PrivacyPage aiProvider={aiStatus?.provider || "gemini"} onChanged={refreshAll} notify={notify} />}
      </main>
    </div>
  );
}
