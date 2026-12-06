"use client";

import React from "react";
import { useC2 } from "@/context/C2Context";

export default function DgoConsoleView() {
  const { user, dgoRequests, dgoRules, dashboard, decideDgoRequest, updateDgoRule, verifyChain } = useC2();

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6">
      <div className="max-w-6xl mx-auto space-y-6">
        <div className="pb-4 border-b border-white/10 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs font-medium text-emerald-300 mb-0.5">
              DGO Governance Console · {user?.branchShort}
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">
              Access Rules &amp; Inter-Branch Approvals
            </h1>
          </div>
          <button
            onClick={() => verifyChain()}
            className="px-3.5 py-2 rounded-lg bg-white/5 border border-white/15 text-xs font-medium text-emerald-300 hover:bg-white/10 transition"
          >
            Verify Hash Chain
          </button>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10 space-y-3">
          <div className="text-xs font-semibold text-slate-300">
            Plain-Language Branch Access Rules
          </div>
          <div className="divide-y divide-white/10">
            {dgoRules.map((r) => (
              <div key={r.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
                <div className="flex-1 min-w-[240px]">
                  <div className="font-mono text-xs text-slate-400">
                    {r.id} · scope: {r.keyword_scope}
                  </div>
                  <div className="text-sm text-white mt-0.5">{r.plain_text}</div>
                </div>
                <button
                  onClick={() =>
                    updateDgoRule(r.id, r.plain_text, r.effect === "ALLOW" ? "DENY" : "ALLOW", r.enabled)
                  }
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition ${
                    r.effect === "ALLOW"
                      ? "bg-emerald-500/15 border-emerald-400/30 text-emerald-200 hover:bg-emerald-500/25"
                      : "bg-red-500/15 border-red-400/30 text-red-200 hover:bg-red-500/25"
                  }`}
                >
                  {r.effect} (Toggle)
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10 space-y-3">
          <div className="text-xs font-semibold text-slate-300">
            Pending Inter-Branch Requests ({dgoRequests.length})
          </div>
          <div className="divide-y divide-white/10">
            {dgoRequests.map((req) => (
              <div
                key={req.id}
                className="py-4 border-l-4 border-l-amber-400/80 pl-4 flex flex-wrap items-center justify-between gap-4"
              >
                <div>
                  <div className="flex items-center gap-2 text-xs">
                    <span className="font-mono font-semibold text-white">{req.id}</span>
                    <span className="text-amber-300 font-medium">
                      {req.from_branch} → {req.to_branch}
                    </span>
                    <span className="font-mono text-slate-400">[{req.rule_id}]</span>
                  </div>
                  <div className="text-sm font-medium text-white mt-1">{req.subject}</div>
                  <div className="text-xs text-slate-400 mt-0.5">
                    Requested by {req.requested_by} {req.reason ? `· ${req.reason}` : ""}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`text-xs font-medium px-2.5 py-0.5 rounded border ${
                      req.status === "APPROVED"
                        ? "bg-emerald-500/15 border-emerald-400/30 text-emerald-200"
                        : req.status === "BLOCKED" || req.status === "DENIED"
                        ? "bg-red-500/15 border-red-400/30 text-red-200"
                        : "bg-amber-500/15 border-amber-400/30 text-amber-200"
                    }`}
                  >
                    {req.status}
                  </span>
                  {req.status === "PENDING" && (
                    <>
                      <button
                        onClick={() => decideDgoRequest(req.id, "APPROVED")}
                        className="px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-medium hover:bg-emerald-500"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() => decideDgoRequest(req.id, "DENIED")}
                        className="px-3 py-1.5 rounded-lg bg-red-500/15 border border-red-400/30 text-red-200 text-xs font-medium hover:bg-red-500/25"
                      >
                        Deny
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10">
          <div className="text-xs font-semibold text-slate-300 mb-2">
            Hash-Chained Branch &amp; Agent Activity Log
          </div>
          <div className="divide-y divide-white/10">
            {(dashboard?.latest_logs || []).map((l) => (
              <div key={l.seq} className="py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-[11px] text-slate-400">
                    #{l.seq} · {l.time}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-slate-300 font-medium">
                    {l.actor_type}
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
    </div>
  );
}
