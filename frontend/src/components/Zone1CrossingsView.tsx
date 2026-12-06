"use client";

import React from "react";
import { useC2 } from "@/context/C2Context";

export default function Zone1CrossingsView() {
  const { crossings, navigate } = useC2();

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6">
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="pb-4 border-b border-white/10 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs font-medium text-emerald-300 mb-0.5">
              Zone 1 Boundary Crossings · External Portal Bridge
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">
              Sanitised External Portal Transfer Manifests
            </h1>
          </div>
          <button
            onClick={() => navigate("loe-procurement")}
            className="px-3.5 py-2 rounded-lg border border-white/15 bg-white/5 text-xs font-medium text-slate-200 hover:bg-white/10"
          >
            ← Back to Procurement
          </button>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10 space-y-3">
          <div className="text-xs font-semibold text-slate-300">
            {crossings?.label || "6-Step Zone 1 Transfer Protocol (GeM / CPPP / Bank PBG / PCDA)"}
          </div>
          <div className="grid grid-cols-2 md:grid-cols-6 gap-2.5 pt-1">
            {(crossings?.steps || []).map((st, idx) => (
              <div
                key={idx}
                className="border-l-4 border-l-emerald-400 pl-3 py-2 bg-white/[0.04] rounded-r-lg border border-white/10"
              >
                <div className="text-[11px] font-semibold text-emerald-300">Step {idx + 1}</div>
                <div className="text-xs text-slate-200 mt-0.5">{st.replace(/^\d+\.\s*/, "")}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10">
          <div className="text-xs font-semibold text-slate-300 mb-3">
            Transfer Manifests (Sanitised · SHA-256 Anchored)
          </div>
          <div className="divide-y divide-white/10">
            {(crossings?.manifests || []).map((m) => (
              <div key={m.id} className="py-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="space-y-1">
                  <div className="flex items-center gap-2.5">
                    <span className="font-mono font-semibold text-white">{m.id}</span>
                    <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-slate-200 font-medium">
                      {m.portal}
                    </span>
                    <span className="font-mono text-slate-200">{m.case_id}</span>
                    <span className="text-slate-400">({m.direction})</span>
                  </div>
                  <div className="font-mono text-[11px] text-slate-400">
                    SHA-256: {m.sha256} · Stripped fields: {m.sanitised_fields.join(", ")}
                  </div>
                </div>
                <span className="text-xs px-2.5 py-1 rounded bg-amber-500/15 border border-amber-400/25 text-amber-200 font-medium">
                  {m.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
