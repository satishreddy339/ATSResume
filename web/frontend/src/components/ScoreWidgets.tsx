import React from "react";

export function scoreColor(score: number): string {
  if (score >= 82) return "text-emerald-600";
  if (score >= 62) return "text-amber-600";
  return "text-rose-600";
}

export function scoreBarColor(score: number): string {
  if (score >= 82) return "bg-emerald-500";
  if (score >= 62) return "bg-amber-500";
  return "bg-rose-500";
}

export function ScoreRing({ score, label, size = 128 }: { score: number; label: string; size?: number }) {
  const stroke = 10;
  const r = (size - stroke) / 2;
  const circ = 2 * Math.PI * r;
  const offset = circ - (Math.max(0, Math.min(100, score)) / 100) * circ;
  const strokeColor = score >= 82 ? "#10b981" : score >= 62 ? "#f59e0b" : "#e11d48";

  return (
    <div className="flex flex-col items-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#e2e8f0" strokeWidth={stroke} />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke={strokeColor}
            strokeWidth={stroke}
            strokeDasharray={circ}
            strokeDashoffset={offset}
            strokeLinecap="round"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`text-3xl font-bold ${scoreColor(score)}`}>{Math.round(score)}</span>
          <span className="text-[11px] font-medium text-slate-400">/ 100</span>
        </div>
      </div>
      <span className="mt-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</span>
    </div>
  );
}

export function SeverityBadge({ severity }: { severity: string }) {
  const map: Record<string, string> = {
    critical: "bg-rose-100 text-rose-700 border-rose-200",
    high: "bg-orange-100 text-orange-700 border-orange-200",
    medium: "bg-amber-100 text-amber-800 border-amber-200",
    low: "bg-sky-100 text-sky-700 border-sky-200",
    info: "bg-slate-100 text-slate-700 border-slate-200",
  };
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold uppercase ${map[severity] || map.info}`}>
      {severity}
    </span>
  );
}

export function MatchBadge({ matchType }: { matchType: string }) {
  const map: Record<string, { label: string; cls: string }> = {
    exact_match: { label: "Exact Match", cls: "bg-emerald-100 text-emerald-700 border-emerald-200" },
    semantic_match: { label: "Semantic Match", cls: "bg-teal-100 text-teal-700 border-teal-200" },
    related_skill: { label: "Related Skill", cls: "bg-amber-100 text-amber-800 border-amber-200" },
    missing: { label: "Missing Gap", cls: "bg-rose-100 text-rose-700 border-rose-200" },
    unsupported: { label: "Unsupported", cls: "bg-purple-100 text-purple-700 border-purple-200" },
  };
  const info = map[matchType] || { label: matchType, cls: "bg-slate-100 text-slate-700 border-slate-200" };
  return (
    <span className={`inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-semibold ${info.cls}`}>
      {info.label}
    </span>
  );
}
