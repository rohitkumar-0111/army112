"use client";

import React, { useState } from "react";
import { useC2 } from "@/context/C2Context";
import { RoleKey } from "@/lib/types";

const DEMO_ROLES: {
  key: RoleKey;
  username: string;
  title: string;
  officer: string;
  branch: string;
  scope: string;
  accentBorder: string;
  badgeStyle: string;
}[] = [
    {
      key: "USER",
      username: "rathore",
      title: "Branch Procurement Officer",
      officer: "Col. R. S. Rathore · Dir Proc",
      branch: "Northern Command – Branch 01",
      scope: "Main Assistant & 5 LOE Workspaces (DPM 2025 Active)",
      accentBorder: "border-l-sky-400",
      badgeStyle: "bg-sky-500/15 text-sky-200 border-sky-400/30",
    },
    {
      key: "DGO",
      username: "menon",
      title: "Branch DGO Official",
      officer: "Brig. V. K. Menon · DGO",
      branch: "Northern Command – Branch 01",
      scope: "Full Branch Access, Rule Console & Audit Trail",
      accentBorder: "border-l-emerald-400",
      badgeStyle: "bg-emerald-500/15 text-emerald-200 border-emerald-400/30",
    },
    {
      key: "HQ",
      username: "deshmukh",
      title: "Global HQ Commander",
      officer: "Lt. Gen. A. K. Deshmukh · Army HQ",
      branch: "IHQ of MoD (Army) · New Delhi",
      scope: "Global Command View & Emergency Override Console",
      accentBorder: "border-l-amber-400",
      badgeStyle: "bg-amber-500/15 text-amber-200 border-amber-400/30",
    },
  ];

export default function LoginScreen() {
  const { login, demoSwitch } = useC2();
  const [username, setUsername] = useState("rathore");
  const [password, setPassword] = useState("demo123");
  const [selectedRole, setSelectedRole] = useState<RoleKey>("USER");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(username.trim(), password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  const handleQuickRole = async (r: (typeof DEMO_ROLES)[number]) => {
    setSelectedRole(r.key);
    setUsername(r.username);
    setPassword("demo123");
    setError(null);
    setBusy(true);
    try {
      await demoSwitch(r.key);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Role switch failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="relative min-h-screen flex flex-col justify-between">

      <div className="flex-1 flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-5xl bg-[#0B1017]/18 backdrop-blur-sm border border-white/20 rounded-2xl shadow-2xl p-8 md:p-10">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 md:gap-0 md:divide-x md:divide-white/15">
            {/* Left: Credentials */}
            <div className="md:pr-10 flex flex-col justify-between space-y-6">
              <div>
                <div className="inline-flex items-center px-2.5 py-1 rounded-md bg-white/10 border border-white/15 text-xs font-medium text-slate-200 mb-3">
                  Integrated HQ of MoD (Army) · ADN Governance
                </div>
                <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-white mb-2.5">
                  Army Procurement & C2 Console
                </h1>
                <p className="text-sm text-slate-300 leading-relaxed">
                  DPM 2025 / DAP 2020 multi-agent procurement platform with configurable route
                  pipelines, official DPMF documents, and signed digital audit chains.
                </p>
              </div>

              <form onSubmit={handleSubmit} className="space-y-4 pt-5 border-t border-white/10">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Service Username
                  </label>
                  <input
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="rathore / menon / deshmukh"
                    className="w-full bg-black/20 border border-white/20 rounded-lg px-4 py-2.5 text-sm text-white placeholder-slate-400 focus:outline-none focus:border-white/45 transition"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Passphrase
                  </label>
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full bg-black/20 border border-white/20 rounded-lg px-4 py-2.5 text-sm text-white placeholder-slate-400 focus:outline-none focus:border-white/45 transition"
                  />
                </div>

                {error && (
                  <div className="px-3 py-2 rounded-lg bg-red-500/15 border border-red-400/35 text-xs text-red-200">
                    {error}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={busy}
                  className="w-full py-2.5 px-4 rounded-lg bg-white text-slate-950 text-sm font-semibold hover:bg-slate-200 transition disabled:opacity-50"
                >
                  {busy ? "Signing In…" : "Sign In to Console →"}
                </button>
              </form>
            </div>

            {/* Right: Demo Roles */}
            <div className="md:pl-10 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between pb-3 border-b border-white/10">
                  <span className="text-xs font-semibold text-slate-300">Demo Command Roles</span>
                  <span className="font-mono text-xs text-slate-400">Pass: demo123</span>
                </div>

                <div className="divide-y divide-white/10">
                  {DEMO_ROLES.map((r) => {
                    const active = selectedRole === r.key;
                    return (
                      <button
                        type="button"
                        key={r.key}
                        disabled={busy}
                        onClick={() => handleQuickRole(r)}
                        className={`w-full text-left py-3.5 pl-4 pr-3 border-l-4 ${r.accentBorder} transition rounded-r-lg ${active ? "bg-white/10" : "hover:bg-white/5"
                          }`}
                      >
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-sm font-semibold text-white">{r.title}</span>
                          <span
                            className={`text-[11px] font-medium px-2 py-0.5 rounded border ${r.badgeStyle}`}
                          >
                            {r.key}
                          </span>
                        </div>
                        <div className="text-xs font-medium text-slate-200 mb-0.5">{r.officer}</div>
                        <div className="text-[11px] text-slate-400 mb-1">{r.branch}</div>
                        <div className="text-xs text-slate-300 leading-relaxed">{r.scope}</div>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="pt-4 border-t border-white/10 text-xs text-slate-400 flex items-center justify-between">
                <span>Click any role card to enter directly</span>
                <span>5 LOEs · Zone 1 Active</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <footer className="px-8 py-4 border-t border-white/10 bg-black/25 backdrop-blur-md text-xs text-slate-300 flex flex-wrap items-center justify-between gap-4">
        <span>IHQ of MoD (Army) · Procurement & Command Support System</span>
        <span>Backend API · Offline SQLite & Digital Signature Registry</span>
      </footer>
    </div>
  );
}
