"use client";

import React, { useState } from "react";
import { useC2 } from "@/context/C2Context";
import { getRouteTheme } from "@/lib/theme";
import { LOE_MODULES } from "@/lib/types";

type AgentTab = "open" | "closed" | "capabilities";

export default function StandbyLoeView({ loeId }: { loeId: string }) {
  const { navigate, sendMessage } = useC2();
  const [tab, setTab] = useState<AgentTab>("open");
  const mod = LOE_MODULES.find((m) => m.id === loeId) || LOE_MODULES[1];
  const theme = getRouteTheme(loeId);

  const openItems = [
    {
      id: `${mod.code}-01`,
      title: `Standby readiness & sensor/feed check for ${mod.name}`,
      owner: mod.agent,
      status: "Open · Standby",
    },
  ];
  const closedItems: { id: string; title: string; owner: string; status: string }[] = [];

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="pb-4 border-b border-white/10 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className={`text-xs font-medium mb-0.5 ${theme.textClass}`}>
              {mod.code} · {mod.agent}
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">{mod.name}</h1>
          </div>
          <div className="flex items-center gap-2">
            <span className={`text-xs font-medium px-3 py-1 rounded-md border ${theme.badgeClass}`}>
              Standby Module
            </span>
            <button
              onClick={() => sendMessage(`Show live operational summary for ${mod.name}`)}
              className="px-3.5 py-2 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200 transition"
            >
              Query {mod.agent} →
            </button>
          </div>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10 space-y-1.5">
          <div className="text-xs font-medium text-slate-400">
            Operational Scope · {mod.scope}
          </div>
          <p className="text-sm text-slate-200 leading-relaxed">{mod.desc}</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-4 border border-white/10">
            <div className="text-xs text-slate-400">Open Briefs / Tasks</div>
            <div className="text-2xl font-semibold text-white mt-1">{openItems.length}</div>
          </div>
          <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-4 border border-white/10">
            <div className="text-xs text-slate-400">Closed / Completed</div>
            <div className="text-2xl font-semibold text-white mt-1">{closedItems.length}</div>
          </div>
          <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-4 border border-white/10">
            <div className="text-xs text-slate-400">Capabilities Enabled</div>
            <div className="text-2xl font-semibold text-white mt-1">{mod.capabilities.length}</div>
          </div>
        </div>

        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl border border-white/10 overflow-hidden">
          <div className="px-5 py-3 border-b border-white/10 flex flex-wrap items-center justify-between gap-2 bg-black/25">
            <div className="flex items-center gap-1 bg-black/40 p-1 rounded-lg border border-white/10">
              {[
                { id: "open" as AgentTab, label: `Open (${openItems.length})` },
                { id: "closed" as AgentTab, label: `Closed (${closedItems.length})` },
                { id: "capabilities" as AgentTab, label: `Capabilities (${mod.capabilities.length})` },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                    tab === t.id
                      ? "bg-white/15 text-white"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
            <button
              onClick={() => navigate("loe-procurement")}
              className="text-xs font-medium text-emerald-300 hover:underline"
            >
              Switch to Procurement (LOE-01) →
            </button>
          </div>

          {tab === "open" && (
            <div className="divide-y divide-white/10">
              {openItems.map((it) => (
                <div key={it.id} className="p-4 flex items-center justify-between text-sm">
                  <div>
                    <span className="font-mono text-xs font-semibold text-slate-400 mr-3">
                      {it.id}
                    </span>
                    <span className="font-medium text-white">{it.title}</span>
                  </div>
                  <span className="text-xs px-2.5 py-0.5 rounded bg-amber-500/15 text-amber-200 border border-amber-400/25">
                    {it.status}
                  </span>
                </div>
              ))}
            </div>
          )}

          {tab === "closed" && (
            <div className="py-10 text-center text-sm text-slate-400">
              No closed briefs recorded for {mod.name} yet.
            </div>
          )}

          {tab === "capabilities" && (
            <div className="divide-y divide-white/10">
              {mod.capabilities.map((cap, i) => (
                <div key={i} className="py-3.5 px-5 flex items-center justify-between text-sm">
                  <span className="text-slate-200">{cap}</span>
                  <span className="text-xs text-slate-400 bg-white/5 border border-white/10 px-2.5 py-0.5 rounded">
                    Ready
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
