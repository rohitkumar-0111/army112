"use client";

import React from "react";
import { useC2 } from "@/context/C2Context";
import { ROUTE_THEMES } from "@/lib/theme";
import { LOE_MODULES } from "@/lib/types";

export default function Sidebar() {
  const { user, activeView, navigate, leftSidebarOpen, setLeftSidebarOpen } = useC2();
  if (!user || !leftSidebarOpen) return null;

  const isLoeActive = (id: string) =>
    activeView === id || (id === "loe-procurement" && activeView === "case-detail");

  const themeFor = (id: string) => ROUTE_THEMES[id] || ROUTE_THEMES.chat;

  return (
    <aside className="w-60 shrink-0 border-r border-white/10 flex flex-col justify-between py-4 px-3 bg-[#06090B]/70 backdrop-blur-md z-20">
      <div className="space-y-5 overflow-y-auto pr-0.5">
        <div className="flex items-center justify-between px-2">
          <span className="text-xs font-medium text-slate-400">Navigation</span>
          <button
            type="button"
            onClick={() => setLeftSidebarOpen(false)}
            className="text-xs text-slate-400 hover:text-white px-1.5 py-0.5 rounded hover:bg-white/10"
            title="Collapse sidebar"
          >
            ✕
          </button>
        </div>

        {/* Orchestrator */}
        <div>
          <div className="px-2 mb-1.5 text-[11px] font-medium text-slate-400">Assistant</div>
          <button
            type="button"
            onClick={() => navigate("chat")}
            className={`w-full text-left px-3 py-2.5 rounded-lg border-l-2 transition flex items-center justify-between ${
              activeView === "chat"
                ? "bg-white/10 border-l-sky-300 text-white"
                : "border-l-transparent text-slate-300 hover:bg-white/5 hover:text-white"
            }`}
          >
            <div>
              <div className="text-xs font-semibold">Main Agent</div>
              <div className="text-[11px] text-slate-400">Unified C2 Chat</div>
            </div>
            <span className="text-[10px] font-medium px-2 py-0.5 rounded bg-sky-500/15 text-sky-200 border border-sky-400/25">
              Live
            </span>
          </button>
        </div>

        {/* 5 Lines of Effort */}
        <div>
          <div className="px-2 mb-1.5 text-[11px] font-medium text-slate-400">
            Lines of Effort (LOEs)
          </div>
          <div className="space-y-1">
            {LOE_MODULES.map((m) => {
              const active = isLoeActive(m.id);
              const t = themeFor(m.id);
              return (
                <button
                  type="button"
                  key={m.id}
                  onClick={() => navigate(m.id)}
                  className={`w-full text-left px-3 py-2 rounded-lg border-l-2 transition flex items-center justify-between ${
                    active
                      ? "bg-white/10 text-white"
                      : "border-l-transparent text-slate-300 hover:bg-white/5 hover:text-white"
                  }`}
                  style={active ? { borderLeftColor: t.accentHex } : undefined}
                >
                  <div className="min-w-0 pr-2">
                    <div className="text-xs font-medium truncate">{m.name}</div>
                    <div className="text-[11px] text-slate-400 truncate">
                      {m.code} · {m.status === "ACTIVE" ? "Active" : "Standby"}
                    </div>
                  </div>
                  <span
                    className={`shrink-0 text-[10px] font-medium px-1.5 py-0.5 rounded border ${
                      m.status === "ACTIVE"
                        ? "bg-emerald-500/15 text-emerald-200 border-emerald-400/30"
                        : "bg-white/5 text-slate-400 border-white/10"
                    }`}
                  >
                    {m.status === "ACTIVE" ? "Active" : "Standby"}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Governance & Boundaries */}
        <div>
          <div className="px-2 mb-1.5 text-[11px] font-medium text-slate-400">
            Governance & Security
          </div>
          <div className="space-y-1">
            <button
              type="button"
              onClick={() => navigate("crossings")}
              className={`w-full text-left px-3 py-2 rounded-lg border-l-2 transition flex items-center justify-between ${
                activeView === "crossings"
                  ? "bg-white/10 border-l-emerald-300 text-white"
                  : "border-l-transparent text-slate-300 hover:bg-white/5 hover:text-white"
              }`}
            >
              <div>
                <div className="text-xs font-medium">Zone 1 Crossings</div>
                <div className="text-[11px] text-slate-400">Internal Bridges</div>
              </div>
              <span className="text-[10px] font-mono text-slate-400">Z1</span>
            </button>

            {(user.role === "DGO" || user.role === "HQ") && (
              <button
                type="button"
                onClick={() => navigate("dgo")}
                className={`w-full text-left px-3 py-2 rounded-lg border-l-2 transition flex items-center justify-between ${
                  activeView === "dgo"
                    ? "bg-white/10 border-l-emerald-300 text-white"
                    : "border-l-transparent text-slate-300 hover:bg-white/5 hover:text-white"
                }`}
              >
                <div>
                  <div className="text-xs font-medium">DGO Console</div>
                  <div className="text-[11px] text-slate-400">Rules & Audit Log</div>
                </div>
                <span className="text-[10px] font-mono text-emerald-300">NC</span>
              </button>
            )}

            {user.role === "HQ" && (
              <button
                type="button"
                onClick={() => navigate("hq")}
                className={`w-full text-left px-3 py-2 rounded-lg border-l-2 transition flex items-center justify-between ${
                  activeView === "hq"
                    ? "bg-white/10 border-l-amber-300 text-white"
                    : "border-l-transparent text-slate-300 hover:bg-white/5 hover:text-white"
                }`}
              >
                <div>
                  <div className="text-xs font-medium">Global Command</div>
                  <div className="text-[11px] text-slate-400">Army HQ · Break-Glass</div>
                </div>
                <span className="text-[10px] font-mono text-amber-300">HQ</span>
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Signed In Officer */}
      <div className="pt-3 border-t border-white/10 px-2">
        <div className="rounded-lg bg-white/[0.04] border border-white/10 p-3">
          <div className="text-[11px] text-slate-400 mb-0.5">Signed in as</div>
          <div className="text-xs font-semibold text-white truncate">{user.name}</div>
          <div className="text-[11px] text-slate-300 truncate">{user.appointment}</div>
          <div className="font-mono text-[10px] text-slate-500 mt-0.5">{user.serviceId}</div>
        </div>
      </div>
    </aside>
  );
}
