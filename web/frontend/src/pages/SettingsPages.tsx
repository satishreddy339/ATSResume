import React, { useEffect, useState } from "react";
import { Bot, CheckCircle2, Copy, Download, Lock, Shield, Trash2, Unplug } from "lucide-react";
import { api } from "../api/client";
import type { AIProviderStatus, ExportRecord, ParsedResumeDocument, PrivacyStatus } from "../types/api";

export function AiConfigPage({
  aiStatus,
  onSaved,
  notify,
}: {
  aiStatus: AIProviderStatus | null;
  onSaved: (s: AIProviderStatus) => void;
  notify: (msg: string, err?: boolean) => void;
}) {
  const [provider, setProvider] = useState(aiStatus?.provider || "gemini");
  const [model, setModel] = useState(aiStatus?.model || "gemini-3.8-flash");
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState(aiStatus?.base_url || "");
  const [temperature, setTemperature] = useState(aiStatus?.temperature ?? 0.2);
  const [maxTokens, setMaxTokens] = useState(aiStatus?.max_output_tokens ?? 4096);
  const [testResult, setTestResult] = useState<string>("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (aiStatus) {
      setProvider(aiStatus.provider);
      setModel(aiStatus.model);
      setBaseUrl(aiStatus.base_url);
      setTemperature(aiStatus.temperature);
      setMaxTokens(aiStatus.max_output_tokens);
    }
  }, [aiStatus]);

  const activeSpec = aiStatus?.available_providers.find((p) => p.id === provider);

  const save = async (clearKey = false) => {
    setBusy(true);
    try {
      const updated = await api.saveAiConfig({
        provider,
        model,
        api_key: apiKey || undefined,
        base_url: baseUrl || undefined,
        temperature,
        max_output_tokens: maxTokens,
        clear_api_key: clearKey,
      });
      setApiKey("");
      onSaved(updated);
      notify(clearKey ? "API key removed from memory." : "AI provider configuration saved.");
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Failed to save AI config", true);
    } finally {
      setBusy(false);
    }
  };

  const testConn = async () => {
    setBusy(true);
    setTestResult("Testing...");
    try {
      const res = await api.testAiConnection();
      setTestResult(res.message);
      notify(res.connected ? "AI connection verified!" : res.message, !res.connected);
    } catch (e: unknown) {
      setTestResult(e instanceof Error ? e.message : "Connection failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Provider Configuration</h1>
        <p className="text-sm text-slate-500">Gemini-first architecture using the official <code className="rounded bg-slate-100 px-1">google-genai</code> SDK. Keys are stored only in backend memory (or local <code className="rounded bg-slate-100 px-1">.env</code>) and never exposed to browser JS.</p>
      </div>

      <div className="card p-6 space-y-5">
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="text-xs font-bold uppercase text-slate-500">AI Provider</label>
            <select
              className="input mt-1"
              value={provider}
              onChange={(e) => {
                const next = e.target.value;
                setProvider(next);
                const spec = aiStatus?.available_providers.find((p) => p.id === next);
                if (spec) {
                  setModel(spec.default_model);
                  setBaseUrl(spec.base_url || "");
                }
              }}
            >
              {(aiStatus?.available_providers || []).map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
            {activeSpec?.notes && <p className="mt-1 text-[11px] text-slate-500">{activeSpec.notes}</p>}
          </div>

          <div>
            <label className="text-xs font-bold uppercase text-slate-500">Model Identifier</label>
            <input
              className="input mt-1"
              list="model-suggestions"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            />
            <datalist id="model-suggestions">
              {(activeSpec?.models || []).map((m) => (
                <option key={m.id} value={m.id}>{m.label}</option>
              ))}
            </datalist>
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="text-xs font-bold uppercase text-slate-500">
              API Key {aiStatus?.has_api_key ? <span className="text-emerald-600">(Configured: {aiStatus.masked_key})</span> : "(Optional — Offline works without it)"}
            </label>
            <input
              type="password"
              className="input mt-1"
              placeholder={activeSpec?.is_local ? "Not required for local Ollama" : "Paste API key (held in backend memory only)"}
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
            />
          </div>
          <div>
            <label className="text-xs font-bold uppercase text-slate-500">Endpoint URL (Optional / Custom)</label>
            <input
              className="input mt-1"
              placeholder="e.g. http://127.0.0.1:11434"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
            />
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="text-xs font-bold uppercase text-slate-500">Temperature ({temperature})</label>
            <input type="range" min={0} max={1} step={0.05} value={temperature} onChange={(e) => setTemperature(parseFloat(e.target.value))} className="mt-2 w-full" />
          </div>
          <div>
            <label className="text-xs font-bold uppercase text-slate-500">Max Output Tokens</label>
            <input type="number" min={256} max={32768} step={256} className="input mt-1" value={maxTokens} onChange={(e) => setMaxTokens(parseInt(e.target.value) || 4096)} />
          </div>
        </div>

        <div className="flex flex-wrap gap-2 pt-2">
          <button className="btn-primary" disabled={busy} onClick={() => save(false)}>
            <Bot className="h-4 w-4" /> Save Provider Settings
          </button>
          <button className="btn-secondary" disabled={busy} onClick={testConn}>
            Test Connection
          </button>
          {aiStatus?.has_api_key && (
            <button className="btn-secondary text-rose-600" disabled={busy} onClick={() => save(true)}>
              <Unplug className="h-4 w-4" /> Remove API Key
            </button>
          )}
        </div>

        {testResult && (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-800">{testResult}</div>
        )}
      </div>
    </div>
  );
}

export function LibraryPage({
  resumes,
  activeId,
  onSelect,
  onClone,
  onDelete,
  onQuickDownload,
  busy,
}: {
  resumes: ParsedResumeDocument[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onClone: (id: string, label: string, role: string) => void;
  onDelete: (id: string) => void;
  onQuickDownload: (id: string, fmt: "pdf" | "docx" | "txt") => void;
  busy: boolean;
}) {
  const [exports, setExports] = useState<ExportRecord[]>([]);
  const [newRole, setNewRole] = useState("Cloud Architect");

  useEffect(() => {
    api.listExports().then(setExports).catch(() => {});
  }, [resumes.length, busy]);

  const rolePresets = [
    "Cloud Architect", "Senior DevOps Engineer", "Platform Engineer", "Kubernetes Engineer",
    "DevSecOps Engineer", "MLOps Engineer", "LLMOps Engineer", "AI Infrastructure Engineer",
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Resume Library &amp; Versions</h1>
        <p className="text-sm text-slate-500">Keep one immutable master resume and create tailored versions per role. Download any version directly as ATS-safe PDF, DOCX, or TXT.</p>
      </div>

      <div className="card p-5">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <span className="text-xs font-bold uppercase text-slate-500">Quick role preset for cloning:</span>
          <select className="input max-w-xs" value={newRole} onChange={(e) => setNewRole(e.target.value)}>
            {rolePresets.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </div>

        <div className="space-y-2.5">
          {resumes.map((r) => (
            <div key={r.id} className={`flex flex-wrap items-center justify-between gap-3 rounded-lg border p-3.5 ${activeId === r.id ? "border-indigo-500 bg-indigo-50/40" : "border-slate-200"}`}>
              <div>
                <div className="flex items-center gap-2">
                  <button className="text-sm font-bold text-slate-900 hover:text-indigo-700" onClick={() => onSelect(r.id)}>
                    {r.label}
                  </button>
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${r.is_master ? "bg-slate-900 text-white" : "bg-indigo-100 text-indigo-700"}`}>
                    {r.is_master ? "Master" : "Tailored"}
                  </span>
                </div>
                <div className="text-[11px] text-slate-500">
                  {r.target_role || "General"} · {r.structured.experience.length} roles · {r.structured.skills.length} skills · {r.metadata.filename}
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5">
                <button className="btn-primary py-1.5 text-xs" disabled={busy} onClick={() => onQuickDownload(r.id, "pdf")}>
                  <Download className="h-3.5 w-3.5" /> PDF
                </button>
                <button className="btn-secondary py-1.5 text-xs" disabled={busy} onClick={() => onQuickDownload(r.id, "docx")}>
                  <Download className="h-3.5 w-3.5" /> DOCX
                </button>
                <button className="btn-secondary py-1.5 text-xs" disabled={busy} onClick={() => onQuickDownload(r.id, "txt")}>
                  TXT
                </button>
                <button className="btn-secondary py-1.5 text-xs" onClick={() => onSelect(r.id)}>Open</button>
                <button className="btn-secondary py-1.5 text-xs" onClick={() => onClone(r.id, `${newRole} Version`, newRole)}>
                  <Copy className="h-3.5 w-3.5" /> Clone
                </button>
                <button className="btn-secondary py-1.5 text-xs text-rose-600" onClick={() => onDelete(r.id)}>
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
          {resumes.length === 0 && <p className="text-sm text-slate-500">No resumes stored yet.</p>}
        </div>
      </div>

      <div className="card p-5">
        <h2 className="text-sm font-bold text-slate-900">Export &amp; Download History</h2>
        <div className="mt-3 space-y-2">
          {exports.map((ex) => (
            <div key={ex.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 p-3 text-xs">
              <div>
                <strong>{ex.template_id}</strong> ({ex.format_style}) · Validated:{" "}
                <span className={ex.validation.overall_validated ? "font-semibold text-emerald-600" : "font-semibold text-amber-600"}>
                  {ex.validation.overall_validated ? "Yes" : "Warnings"}
                </span>
              </div>
              <div className="flex gap-2">
                <a className="font-semibold text-indigo-600 hover:underline" href={`/api/builder/exports/${ex.id}/download/docx`} download>DOCX</a>
                <a className="font-semibold text-indigo-600 hover:underline" href={`/api/builder/exports/${ex.id}/download/pdf`} download>PDF</a>
                <a className="font-semibold text-indigo-600 hover:underline" href={`/api/builder/exports/${ex.id}/download/txt`} download>TXT</a>
              </div>
            </div>
          ))}
          {exports.length === 0 && <p className="text-xs text-slate-500">No documents generated yet.</p>}
        </div>
      </div>
    </div>
  );
}

export function PrivacyPage({
  aiProvider,
  onChanged,
  notify,
}: {
  aiProvider: string;
  onChanged: () => void;
  notify: (msg: string, err?: boolean) => void;
}) {
  const [status, setStatus] = useState<PrivacyStatus | null>(null);
  const [policy, setPolicy] = useState("");

  const load = () => {
    api.getPrivacyStatus().then(setStatus).catch(() => {});
    api.getPrivacyPolicy().then((p) => setPolicy(p.markdown)).catch(() => {});
  };
  useEffect(load, []);

  const toggleConsent = async (val: boolean) => {
    try {
      const s = await api.updateConsent(val, aiProvider);
      setStatus(s);
      onChanged();
      notify(val ? "External AI consent enabled." : "Switched to strict local-only mode.");
    } catch (e: unknown) {
      notify(e instanceof Error ? e.message : "Failed to update consent", true);
    }
  };

  const cleanup = async () => {
    const r = await api.cleanupTemp();
    load();
    notify(`Cleaned ${r.deleted_expired_files} expired temp file(s).`);
  };

  const wipeAll = async () => {
    if (!window.confirm("Permanently delete ALL resumes, job descriptions, analyses, exports, and runtime API keys?")) return;
    await api.deleteAllData();
    load();
    onChanged();
    notify("All local data and runtime keys permanently deleted.");
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Privacy &amp; Data Management</h1>
        <p className="text-sm text-slate-500">Your resume data stays on your computer by default. No analytics or third-party tracking.</p>
      </div>

      <div className="card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <Shield className="mt-0.5 h-6 w-6 text-indigo-600" />
            <div>
              <h2 className="text-sm font-bold text-slate-900">External AI Processing Consent</h2>
              <p className="text-xs text-slate-600">
                When enabled, relevant resume text and JD excerpts are transmitted over HTTPS to your selected provider (<strong>{aiProvider}</strong>). Disable for strict offline mode.
              </p>
            </div>
          </div>
          <button
            className={status?.external_ai_consent ? "btn-secondary" : "btn-primary"}
            onClick={() => toggleConsent(!status?.external_ai_consent)}
          >
            {status?.external_ai_consent ? <><Lock className="h-4 w-4" /> Revoke Consent</> : <><CheckCircle2 className="h-4 w-4" /> I Consent to External AI</>}
          </button>
        </div>

        {status && (
          <div className="grid gap-3 sm:grid-cols-4 text-xs">
            <div className="rounded-lg bg-slate-50 p-3"><strong>{status.stored_resumes_count}</strong> Resumes</div>
            <div className="rounded-lg bg-slate-50 p-3"><strong>{status.stored_jobs_count}</strong> Jobs</div>
            <div className="rounded-lg bg-slate-50 p-3"><strong>{status.stored_exports_count}</strong> Exports</div>
            <div className="rounded-lg bg-slate-50 p-3">TTL: <strong>{status.temp_file_ttl_minutes} min</strong></div>
          </div>
        )}

        <div className="flex flex-wrap gap-2 pt-2">
          <button className="btn-secondary" onClick={cleanup}>Clean Expired Temp Files</button>
          <button className="btn-danger" onClick={wipeAll}><Trash2 className="h-4 w-4" /> Delete All Data</button>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="text-sm font-bold text-slate-900">Privacy Policy</h2>
        <pre className="mt-3 max-h-96 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-4 font-sans text-xs leading-relaxed text-slate-700">
          {policy}
        </pre>
      </div>
    </div>
  );
}
