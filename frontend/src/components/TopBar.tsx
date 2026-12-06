"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useC2 } from "@/context/C2Context";
import { RoleKey } from "@/lib/types";
import { ROUTE_THEMES } from "@/lib/theme";

const ROLE_PILLS: { key: RoleKey; label: string }[] = [
  { key: "USER", label: "USER" },
  { key: "DGO", label: "DGO" },
  { key: "HQ", label: "HQ" },
];

export default function TopBar() {
  const {
    user,
    health,
    activeView,
    leftSidebarOpen,
    setLeftSidebarOpen,
    chatDockOpen,
    setChatDockOpen,
    demoSwitch,
    logout,
    navigate,
    notifications,
    unreadNotifCount,
    markNotificationsRead,
  } = useC2();
  const [notifOpen, setNotifOpen] = useState(false);

  if (!user) return null;
  const theme = ROUTE_THEMES[activeView] || ROUTE_THEMES.chat;

  return (
    <header className="h-14 shrink-0 px-4 sm:px-6 border-b border-white/10 flex items-center justify-between bg-[#06090B]/75 backdrop-blur-md z-30">
      {/* Left: Menu Toggle + Identity + View Tag */}
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={() => setLeftSidebarOpen(!leftSidebarOpen)}
          className={`px-2.5 py-1.5 rounded-md border text-xs font-medium transition flex items-center gap-1.5 ${
            leftSidebarOpen
              ? "border-white/25 bg-white/10 text-white"
              : "border-white/15 bg-white/5 text-slate-300 hover:bg-white/10 hover:text-white"
          }`}
          title="Toggle navigation sidebar"
        >
          <span>{leftSidebarOpen ? "✕" : "☰"}</span>
          <span className="hidden sm:inline">{leftSidebarOpen ? "Hide Menu" : "Menu"}</span>
        </button>

        <button
          type="button"
          onClick={() => navigate("chat")}
          className="flex items-center gap-2 text-left group min-w-0"
        >
          <span
            className="w-2 h-5 rounded-sm inline-block shrink-0"
            style={{ backgroundColor: theme.accentHex }}
          />
          <span className="text-sm font-semibold text-white tracking-tight truncate group-hover:text-slate-200 transition">
            ADN-C2
          </span>
        </button>

        <span
          className={`hidden md:inline-flex items-center px-2.5 py-0.5 rounded-md border text-xs font-medium ${theme.badgeClass}`}
        >
          {theme.label}
        </span>

        <span className="hidden lg:inline-block text-xs text-slate-400 truncate max-w-xs border-l border-white/10 pl-3">
          {user.branchShort}
        </span>

        {health && (
          <span
            className={`hidden xl:inline-flex items-center gap-1.5 text-xs ${
              health.offline_verified ? "text-emerald-300" : "text-amber-300"
            }`}
          >
            <span className="h-1.5 w-1.5 rounded-full bg-current" />
            {health.agent}
          </span>
        )}
      </div>

      {/* Right: Notifications, Mail Inbox, Role Switch, Agent Dock, Logout */}
      <div className="flex items-center gap-2.5 relative">
        <div className="relative">
          <button
            type="button"
            onClick={() => {
              const next = !notifOpen;
              setNotifOpen(next);
              if (next) markNotificationsRead();
            }}
            className={`px-3 py-1.5 rounded-md border text-xs font-medium flex items-center gap-2 transition ${
              unreadNotifCount > 0
                ? "border-amber-400/35 bg-amber-500/10 text-amber-200 hover:bg-amber-500/20"
                : "border-white/15 bg-white/5 text-slate-300 hover:bg-white/10"
            }`}
          >
            <span>Approvals</span>
            <span className="font-mono text-[11px] font-semibold px-1.5 py-0.5 rounded bg-black/30">
              {unreadNotifCount > 0 ? unreadNotifCount : notifications.length}
            </span>
          </button>

          {notifOpen && (
            <div className="absolute right-0 mt-2 w-96 bg-[#0B1016]/95 backdrop-blur-xl border border-white/15 rounded-xl p-4 shadow-2xl z-50">
              <div className="flex items-center justify-between pb-2.5 mb-2.5 border-b border-white/10">
                <span className="text-xs font-semibold text-white">Approval Activity</span>
                <button
                  type="button"
                  onClick={() => setNotifOpen(false)}
                  className="text-xs text-slate-400 hover:text-white"
                >
                  Close
                </button>
              </div>
              {notifications.length === 0 ? (
                <p className="text-xs text-slate-400 py-2">No approval events recorded yet.</p>
              ) : (
                <div className="space-y-2 max-h-72 overflow-y-auto">
                  {notifications.map((n) => (
                    <div
                      key={n.id}
                      className="p-2.5 rounded-lg border border-white/10 bg-white/[0.03] text-xs"
                    >
                      <div className="flex items-center justify-between mb-0.5">
                        <span className="font-medium text-emerald-300">{n.title}</span>
                        <span className="font-mono text-[10px] text-slate-400">{n.time}</span>
                      </div>
                      <div className="text-slate-300 text-xs">{n.detail}</div>
                      <div className="text-[11px] text-slate-500 mt-0.5">
                        {n.appointment} · {n.branch}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <Link
          href="/mail-inbox"
          className="px-3 py-1.5 rounded-md border border-white/15 bg-white/5 text-slate-200 hover:bg-white/10 text-xs font-medium transition hidden sm:inline-flex items-center"
        >
          Mail Inbox
        </Link>

        {/* Role Switch */}
        <div className="flex items-center border border-white/15 rounded-md overflow-hidden bg-black/30">
          {ROLE_PILLS.map((r) => {
            const active = user.role === r.key;
            return (
              <button
                type="button"
                key={r.key}
                onClick={() => demoSwitch(r.key)}
                className={`px-2.5 py-1.5 text-xs font-medium transition ${
                  active
                    ? "bg-white/15 text-white"
                    : "text-slate-400 hover:text-white hover:bg-white/5"
                }`}
              >
                {r.label}
              </button>
            );
          })}
        </div>

        {activeView !== "chat" && (
          <button
            type="button"
            onClick={() => setChatDockOpen(!chatDockOpen)}
            className={`px-3 py-1.5 rounded-md border text-xs font-medium transition ${
              chatDockOpen
                ? "border-sky-400/40 bg-sky-500/15 text-sky-200"
                : "border-white/15 bg-white/5 text-slate-200 hover:bg-white/10"
            }`}
          >
            {chatDockOpen ? "Hide Agent" : "Ask Agent"}
          </button>
        )}

        <button
          type="button"
          onClick={logout}
          className="px-3 py-1.5 rounded-md border border-white/15 text-xs text-slate-300 hover:text-red-300 hover:border-red-400/40 transition"
        >
          Logout
        </button>
      </div>
    </header>
  );
}
