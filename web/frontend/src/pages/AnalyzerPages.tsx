import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, FileCode2, Play, Search, ShieldAlert, SlidersHorizontal } from "lucide-react";
import type { ATSAnalysisReport, JobDescriptionAnalysis, ScoringWeights } from "../types/api";
import { MatchBadge, ScoreRing, SeverityBadge, scoreBarColor, scoreColor } from "../components/ScoreWidgets";

export function AtsDashboardPage({
  report,
  onRerunWeights,
  onQuickDownload,
  onGoReconstruct,
  busy,
}: {
  report: ATSAnalysisReport | null;
  onRerunWeights: (w: ScoringWeights) => void;
  onQuickDownload?: (fmt: "pdf" | "docx" | "txt") => void;
  onGoReconstruct?: () => void;
  busy: boolean;
}) {
  const [tab, setTab] = useState<"overview" | "profiles" | "issues" | "simulator" | "plaintext" | "achievements">("overview");
  const [weights, setWeights] = useState<ScoringWeights>(
    report?.weights_used || {
      parsing: 0.25, formatting: 0.15, keywords: 0.20, skills: 0.15, experience: 0.10, achievements: 0.10, readability: 0.05,
    }
  );

  if (!report) {
    return (
      <div className="card p-10 text-center">
        <ShieldAlert className="mx-auto h-10 w-10 text-slate-400" />
        <h3 className="mt-3 text-base font-semibold text-slate-800">No ATS Analysis Yet</h3>
        <p className="mt-1 text-sm text-slate-500">Upload a resume or load the sample Cloud/DevOps FinTech scenario from Home.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">ATS Compatibility Dashboard</h1>
          <p className="text-sm text-slate-500">
            Transparent heuristic evaluation · Confidence: <strong className="uppercase">{report.confidence_level}</strong>
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {onGoReconstruct && (
            <button className="btn-primary py-1.5 text-xs" disabled={busy} onClick={onGoReconstruct}>
              Optimize &amp; Reconstruct
            </button>
          )}
          {onQuickDownload && (
            <>
              <button className="btn-secondary py-1.5 text-xs" disabled={busy} onClick={() => onQuickDownload("pdf")}>
                Download PDF
              </button>
              <button className="btn-secondary py-1.5 text-xs" disabled={busy} onClick={() => onQuickDownload("docx")}>
                Download DOCX
              </button>
            </>
          )}
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5 rounded-lg bg-slate-100 p-1 w-fit">
          {(["overview", "profiles", "issues", "achievements", "simulator", "plaintext"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-md px-3 py-1.5 text-xs font-semibold capitalize transition ${
                tab === t ? "bg-white text-indigo-700 shadow-sm" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              {t === "plaintext" ? "Plain Text" : t === "profiles" ? "13 ATS Profiles" : t}
            </button>
          ))}
      </div>

      <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
        <strong>Disclaimer:</strong> {report.disclaimer}
      </div>

      {tab === "overview" && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="card flex flex-col items-center justify-center p-6">
            <ScoreRing score={report.overall_score} label="Overall Quality Score" size={160} />
            <div className="mt-5 grid w-full grid-cols-3 gap-2 text-center text-xs">
              <div className="rounded-lg bg-slate-50 p-2">
                <div className="text-lg font-bold text-slate-900">{report.issues.length}</div>
                <div className="text-slate-500">Issues</div>
              </div>
              <div className="rounded-lg bg-slate-50 p-2">
                <div className="text-lg font-bold text-emerald-600">
                  {report.ats_profiles.filter((p) => p.risk_level === "low").length}
                </div>
                <div className="text-slate-500">Low-Risk ATS</div>
              </div>
              <div className="rounded-lg bg-slate-50 p-2">
                <div className="text-lg font-bold text-indigo-600">
                  {report.keyword_density ? `${report.keyword_density.matched_count}/${report.keyword_density.total_jd_keywords}` : "—"}
                </div>
                <div className="text-slate-500">JD Keywords</div>
              </div>
            </div>
          </div>

          <div className="card p-6 lg:col-span-2">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <SlidersHorizontal className="h-4 w-4 text-indigo-600" /> Transparent Weighted Dimensions
              </h2>
              <button className="btn-secondary py-1.5 text-xs" disabled={busy} onClick={() => onRerunWeights(weights)}>
                <Play className="h-3.5 w-3.5" /> Recalculate Weights
              </button>
            </div>
            <div className="space-y-4">
              {report.dimensions.map((d) => {
                const wk = d.key as keyof ScoringWeights;
                return (
                  <div key={d.key} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-slate-800">{d.label}</span>
                      <div className="flex items-center gap-3">
                        <label className="flex items-center gap-1 text-slate-500">
                          Weight:
                          <input
                            type="number"
                            min={0}
                            max={1}
                            step={0.05}
                            value={weights[wk]}
                            onChange={(e) => setWeights({ ...weights, [wk]: parseFloat(e.target.value) || 0 })}
                            className="w-14 rounded border border-slate-300 px-1 py-0.5 text-right text-xs"
                          />
                        </label>
                        <span className={`w-12 text-right font-bold ${scoreColor(d.score)}`}>{d.score.toFixed(0)}%</span>
                      </div>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                      <div className={`h-full rounded-full ${scoreBarColor(d.score)}`} style={{ width: `${Math.min(100, d.score)}%` }} />
                    </div>
                    <p className="text-[11px] text-slate-500">{d.explanation}</p>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="card p-5 lg:col-span-3">
            <h3 className="text-sm font-bold text-slate-800">Evaluation Limitations</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slate-600">
              {report.limitations.map((l, i) => <li key={i}>{l}</li>)}
            </ul>
          </div>
        </div>
      )}

      {tab === "profiles" && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {report.ats_profiles.map((p) => (
            <div key={p.id} className="card p-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h3 className="text-sm font-bold text-slate-900">{p.name}</h3>
                  <span className={`text-[11px] font-semibold uppercase ${p.risk_level === "low" ? "text-emerald-600" : p.risk_level === "moderate" ? "text-amber-600" : "text-rose-600"}`}>
                    {p.risk_level} risk
                  </span>
                </div>
                <span className={`text-xl font-bold ${scoreColor(p.compatibility_score)}`}>{Math.round(p.compatibility_score)}%</span>
              </div>
              <div className="mt-2 h-1.5 w-full rounded-full bg-slate-100">
                <div className={`h-full rounded-full ${scoreBarColor(p.compatibility_score)}`} style={{ width: `${p.compatibility_score}%` }} />
              </div>
              {p.key_issues.length > 0 ? (
                <ul className="mt-3 space-y-1 text-[11px] text-rose-700">
                  {p.key_issues.map((k, i) => <li key={i}>• {k}</li>)}
                </ul>
              ) : (
                <p className="mt-3 flex items-center gap-1 text-[11px] text-emerald-700">
                  <CheckCircle2 className="h-3.5 w-3.5" /> No major layout hazards flagged
                </p>
              )}
              <p className="mt-2 border-t border-slate-100 pt-2 text-[10px] text-slate-400">{p.parsing_notes[0]}</p>
            </div>
          ))}
        </div>
      )}

      {tab === "issues" && (
        <div className="space-y-3">
          {report.issues.length === 0 ? (
            <div className="card p-8 text-center text-sm text-emerald-700">
              <CheckCircle2 className="mx-auto mb-2 h-8 w-8" /> No parsing or formatting hazards detected!
            </div>
          ) : report.issues.map((issue, idx) => (
            <div key={idx} className="card p-4">
              <div className="flex flex-wrap items-center gap-2">
                <SeverityBadge severity={issue.severity} />
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-mono text-slate-600">{issue.code}</span>
                <h3 className="text-sm font-bold text-slate-900">{issue.title}</h3>
              </div>
              <p className="mt-2 text-xs text-slate-600">{issue.description}</p>
              <div className="mt-2 rounded-lg bg-indigo-50 px-3 py-2 text-xs text-indigo-900">
                <strong>Fix:</strong> {issue.recommendation}
              </div>
              {issue.ats_ecosystems_impacted.length > 0 && (
                <p className="mt-2 text-[11px] text-slate-500">Impacts: {issue.ats_ecosystems_impacted.join(", ")}</p>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === "achievements" && (
        <div className="space-y-3">
          {report.achievement_findings.map((f, i) => (
            <div key={i} className="card p-4">
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-500" />
                <span className="text-xs font-bold uppercase text-slate-700">{f.type.replace(/_/g, " ")}</span>
                <span className="text-xs text-slate-400">· {f.location}</span>
              </div>
              {f.bullet && <p className="mt-2 rounded bg-slate-50 p-2 text-xs italic text-slate-700">"{f.bullet}"</p>}
              <p className="mt-2 text-xs text-indigo-800"><strong>Recommendation:</strong> {f.recommendation}</p>
            </div>
          ))}
        </div>
      )}

      {tab === "simulator" && (
        <div className="card p-6">
          <h3 className="text-sm font-bold text-slate-900">Generic ATS Parsing Simulator</h3>
          <p className="mb-4 text-xs text-slate-500">Preview of structured fields extracted by conservative ATS parsing rules.</p>
          <div className="grid gap-4 md:grid-cols-2">
            {[
              ["Name", report.parsing_simulation.name],
              ["Email", report.parsing_simulation.email],
              ["Phone", report.parsing_simulation.phone],
              ["Location", report.parsing_simulation.location],
              ["Experience Entries", String(report.parsing_simulation.experience_entries_count)],
              ["Skills Extracted", String(report.parsing_simulation.skills_count)],
              ["Certifications", String(report.parsing_simulation.certifications_count)],
              ["Reading Order", report.parsing_simulation.reading_order_status.toUpperCase()],
            ].map(([k, v]) => (
              <div key={k} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <div className="text-[11px] font-semibold uppercase text-slate-400">{k}</div>
                <div className="mt-1 text-sm font-medium text-slate-900">{v || <span className="text-rose-500">Not detected</span>}</div>
              </div>
            ))}
          </div>
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            <div className="rounded-lg border border-slate-200 p-3 text-xs">
              <strong className="text-slate-800">Companies</strong>
              <ul className="mt-1 space-y-0.5 text-slate-600">{report.parsing_simulation.companies.map((c, i) => <li key={i}>• {c}</li>)}</ul>
            </div>
            <div className="rounded-lg border border-slate-200 p-3 text-xs">
              <strong className="text-slate-800">Job Titles</strong>
              <ul className="mt-1 space-y-0.5 text-slate-600">{report.parsing_simulation.job_titles.map((c, i) => <li key={i}>• {c}</li>)}</ul>
            </div>
            <div className="rounded-lg border border-slate-200 p-3 text-xs">
              <strong className="text-slate-800">Dates Detected</strong>
              <ul className="mt-1 space-y-0.5 text-slate-600">{report.parsing_simulation.dates_detected.map((c, i) => <li key={i}>• {c}</li>)}</ul>
            </div>
          </div>
        </div>
      )}

      {tab === "plaintext" && (
        <div className="card p-6">
          <div className="mb-3 flex items-center gap-2">
            <FileCode2 className="h-4 w-4 text-indigo-600" />
            <h3 className="text-sm font-bold text-slate-900">Plain-Text Extraction Preview</h3>
          </div>
          {report.parsing_simulation.plain_text_issues.length > 0 && (
            <div className="mb-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
              {report.parsing_simulation.plain_text_issues.map((i, idx) => <div key={idx}>• {i}</div>)}
            </div>
          )}
          <pre className="max-h-[540px] overflow-auto rounded-lg bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100 whitespace-pre-wrap">
            {report.plain_text_preview}
          </pre>
        </div>
      )}
    </div>
  );
}

export function JobMatrixPage({
  report,
  job,
}: {
  report: ATSAnalysisReport | null;
  job: JobDescriptionAnalysis | null;
}) {
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");

  if (!report || !job) {
    return (
      <div className="card p-10 text-center">
        <Search className="mx-auto h-10 w-10 text-slate-400" />
        <h3 className="mt-3 text-base font-semibold text-slate-800">Attach a Target Job Description</h3>
        <p className="mt-1 text-sm text-slate-500">Add a job description on the Upload &amp; JD page to generate the coverage matrix.</p>
      </div>
    );
  }

  const d = report.keyword_density;
  const rows = report.requirement_matrix.filter((r) => {
    if (filter !== "all" && r.match_type !== filter) return false;
    if (query && !r.requirement.toLowerCase().includes(query.toLowerCase())) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Job Intelligence &amp; Coverage Matrix</h1>
        <p className="text-sm text-slate-500">{job.title} {job.min_years_experience ? `· ${job.min_years_experience}+ yrs required` : ""}</p>
      </div>

      {d && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {[
            ["Total JD Keywords", d.total_jd_keywords, "text-slate-900"],
            ["Exact Match", d.exact_match_count, "text-emerald-600"],
            ["Semantic Match", d.semantic_match_count, "text-teal-600"],
            ["Related Skill", d.related_skill_count, "text-amber-600"],
            ["Missing Gaps", d.missing_count, "text-rose-600"],
          ].map(([label, val, cls]) => (
            <div key={String(label)} className="card p-4 text-center">
              <div className={`text-2xl font-bold ${cls}`}>{val}</div>
              <div className="text-xs text-slate-500">{label}</div>
            </div>
          ))}
        </div>
      )}

      {d && d.stuffing_warnings.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
          <strong>Keyword Stuffing Warnings:</strong>
          {d.stuffing_warnings.map((w, i) => <div key={i}>• {w}</div>)}
        </div>
      )}

      <div className="card p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            {["all", "exact_match", "semantic_match", "related_skill", "missing"].map((f) => (
              <button
                key={f}
                onClick={() => setFilter(f)}
                className={`rounded-full px-3 py-1 text-xs font-semibold capitalize transition ${
                  filter === f ? "bg-indigo-600 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {f.replace("_", " ")}
              </button>
            ))}
          </div>
          <input
            className="input max-w-xs"
            placeholder="Filter keyword..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 pr-3 font-semibold">Requirement</th>
                <th className="py-2 pr-3 font-semibold">Category</th>
                <th className="py-2 pr-3 font-semibold">Importance</th>
                <th className="py-2 pr-3 font-semibold">Match</th>
                <th className="py-2 pr-3 font-semibold">Evidence Location</th>
                <th className="py-2 font-semibold">Honest Recommendation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r, i) => (
                <tr key={i} className="align-top hover:bg-slate-50">
                  <td className="py-2.5 pr-3 font-semibold text-slate-900">{r.requirement}</td>
                  <td className="py-2.5 pr-3 text-slate-600">{r.category}</td>
                  <td className="py-2.5 pr-3 capitalize text-slate-600">{r.importance}</td>
                  <td className="py-2.5 pr-3"><MatchBadge matchType={r.match_type} /></td>
                  <td className="py-2.5 pr-3 text-slate-600">
                    {r.where_appears || "—"}
                    {r.evidence_quote && <div className="mt-0.5 text-[10px] italic text-slate-400">"{r.evidence_quote.slice(0, 100)}"</div>}
                  </td>
                  <td className="py-2.5 text-slate-600">{r.recommended_improvement}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
