"use client";

import React, { useState } from "react";
import { useC2 } from "@/context/C2Context";

export default function GlobalCommandView() {
  const { hqOverview, breakGlassAccess, verifyChain } = useC2();
  const [bgBranch, setBgBranch] = useState<string | null>(null);
  const [bgReason, setBgReason] = useState("");
  const [bgCases, setBgCases] = useState<{ case_id: string; item: string; state: string; est_value: number }[]>([]);

  const handleBreakGlass = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bgBranch || !bgReason.trim()) return;
    const res = await breakGlassAccess(bgBranch, bgReason);
    setBgCases(res.cases);
  };

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6">
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="pb-4 border-b border-white/10 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs font-medium text-amber-300 mb-0.5">
              HQ Global Command · New Delhi
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">
              Multi-Branch Telemetry &amp; Break-Glass Oversight
            </h1>
          </div>
          <button
            onClick={() => verifyChain()}
            className="px-3.5 py-2 rounded-lg bg-white/5 border border-white/15 text-xs font-medium text-slate-200 hover:bg-white/10"
          >
            Verify Global Hash Chain
          </button>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10">
          <div className="text-xs font-semibold text-slate-300 mb-3">
            Command Branches (Aggregate Telemetry Only)
          </div>
          <div className="divide-y divide-white/10">
            {(hqOverview?.branches || []).map((b) => (
              <div
                key={b.id}
                className="py-4 px-3 border-l-4 border-l-amber-400/80 grid grid-cols-1 md:grid-cols-5 gap-4 items-center"
              >
                <div>
                  <div className="font-mono text-xs font-semibold text-white">{b.id}</div>
                  <div className="text-sm font-medium text-white">{b.name}</div>
                  <div className="text-xs text-slate-400">DGO: {b.dgo}</div>
                </div>
                <div className="text-xs">
                  <div className="text-slate-400">Active Cases</div>
                  <div className="text-white text-base font-semibold">{b.active_cases}</div>
                </div>
                <div className="text-xs">
                  <div className="text-slate-400">SLA Adherence</div>
                  <div className="text-emerald-300 font-semibold">{b.sla}</div>
                </div>
                <div className="text-xs">
                  <span
                    className={`px-2.5 py-0.5 rounded border font-medium ${
                      b.compliance === "COMPLIANT"
                        ? "bg-emerald-500/15 border-emerald-400/30 text-emerald-200"
                        : "bg-amber-500/15 border-amber-400/30 text-amber-200"
                    }`}
                  >
                    {b.compliance}
                  </span>
                </div>
                <div className="text-right">
                  <button
                    onClick={() => {
                      setBgBranch(b.id);
                      setBgCases([]);
                      setBgReason("");
                    }}
                    className="px-3 py-1.5 rounded-lg bg-red-500/15 border border-red-400/30 text-xs font-medium text-red-200 hover:bg-red-500/25"
                  >
                    Break-Glass Access
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10">
          <div className="text-xs font-semibold text-slate-300 mb-2">Inter-Branch Exchange Ledger</div>
          <div className="divide-y divide-white/10">
            {(hqOverview?.interbranch_ledger || []).map((t) => (
              <div key={t.id} className="py-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-3">
                  <span className="font-mono font-semibold text-white">{t.id}</span>
                  <span className="text-amber-300 font-medium">
                    {t.from} → {t.to}
                  </span>
                  <span className="text-slate-200">{t.subject}</span>
                  <span className="font-mono text-slate-400">[{t.rule_id}]</span>
                </div>
                <span className="text-xs px-2.5 py-0.5 rounded bg-white/5 border border-white/10 text-slate-300 font-medium">
                  {t.status}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10">
          <div className="text-xs font-semibold text-slate-300 mb-2">Global Hash-Chained Audit Stream</div>
          <div className="divide-y divide-white/10">
            {(hqOverview?.logs || []).map((l) => (
              <div key={l.seq} className="py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-[11px] text-slate-400">
                    #{l.seq} · {l.time}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-slate-300 font-medium">
                    {l.branch}
                  </span>
                  <span className="font-medium text-slate-200">{l.appointment}</span>
                  <span className="text-white">
                    {l.action} · {l.object}
                  </span>
                </div>
                <span className="font-medium text-emerald-300">{l.result}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {bgBranch && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg bg-[#0B1118]/95 border border-white/15 rounded-2xl p-6 space-y-4 shadow-2xl">
            <div className="text-sm font-semibold text-red-300">HQ Break-Glass Access · {bgBranch}</div>
            <p className="text-xs text-slate-300">
              Entering justification notifies the Branch DGO and writes an immutable entry in both HQ and Branch audit chains.
            </p>
            <form onSubmit={handleBreakGlass} className="space-y-3">
              <textarea
                value={bgReason}
                onChange={(e) => setBgReason(e.target.value)}
                rows={2}
                placeholder="Enter statutory/command justification..."
                className="w-full bg-black/50 border border-white/15 rounded-lg p-2.5 text-xs text-white"
              />
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setBgBranch(null)} className="px-3 py-1.5 text-xs text-slate-400 hover:text-white">
                  Close
                </button>
                <button type="submit" className="px-4 py-1.5 rounded-lg bg-red-600 text-white text-xs font-medium hover:bg-red-500">
                  Log Break-Glass &amp; Inspect →
                </button>
              </div>
            </form>
            {bgCases.length > 0 && (
              <div className="border-t border-white/10 pt-3 max-h-48 overflow-y-auto divide-y divide-white/10">
                {bgCases.map((c) => (
                  <div key={c.case_id} className="py-2 flex justify-between text-xs">
                    <span className="font-medium text-white">
                      {c.case_id} · {c.item}
                    </span>
                    <span className="text-slate-400">{c.state}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
