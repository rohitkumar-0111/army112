"use client";

import React, { useState } from "react";
import { useC2 } from "@/context/C2Context";
import { API_BASE, apiFetch } from "@/lib/api";

type CaseTab = "open" | "closed" | "all";

export default function ProcurementView() {
  const { dashboard, cases, openCase, createCase, user, token, navigate, verifyChain, routeCatalog, showToast } = useC2();
  const [caseTab, setCaseTab] = useState<CaseTab>("open");
  const [filter, setFilter] = useState("");
  const [budgetDrawer, setBudgetDrawer] = useState(false);
  const [ledgerEntries, setLedgerEntries] = useState<{ id: number; type: string; amount: number; case_id: string | null; note: string }[]>([]);
  const [manualsDrawer, setManualsDrawer] = useState(false);
  const [manualsInfo, setManualsInfo] = useState<{ backend: string; total_chunks: number; manuals: { filename: string; pages: number; chunks: number; size_kb: number }[] } | null>(null);
  const [manualUploading, setManualUploading] = useState(false);
  const [ragQuery, setRagQuery] = useState("");
  const [ragHits, setRagHits] = useState<{ document: string; clause: string; page: number; score: number; text: string }[]>([]);
  const [newModal, setNewModal] = useState(false);
  const [newItem, setNewItem] = useState("");
  const [newQty, setNewQty] = useState("200");
  const [newEst, setNewEst] = useState("15000000");
  const [newRouteCode, setNewRouteCode] = useState("DPM_OTE");
  const [newAddons, setNewAddons] = useState<string[]>([]);
  const [newRouteFields, setNewRouteFields] = useState<Record<string, string>>({});

  const selectedRoute =
    routeCatalog?.routes.find((r) => r.code === newRouteCode) || routeCatalog?.routes[0];

  const handleRouteChange = (code: string) => {
    setNewRouteCode(code);
    const rt = routeCatalog?.routes.find((r) => r.code === code);
    const defaults: Record<string, string> = {};
    rt?.dynamic_fields.forEach((f) => {
      defaults[f.key] = f.default;
    });
    setNewRouteFields(defaults);
  };

  const toggleAddon = (code: string) => {
    setNewAddons((prev) => (prev.includes(code) ? prev.filter((a) => a !== code) : [...prev, code]));
  };

  const openBudgetDrawer = async () => {
    setBudgetDrawer(true);
    if (token) {
      const res = await apiFetch<{ entries: { id: number; type: string; amount: number; case_id: string | null; note: string }[] }>("/api/budget", {}, token);
      setLedgerEntries(res.entries);
    }
  };

  const openManualsDrawer = async () => {
    setManualsDrawer(true);
    if (token) {
      const res = await apiFetch<{ backend: string; total_chunks: number; manuals: { filename: string; pages: number; chunks: number; size_kb: number }[] }>("/api/manuals", {}, token);
      setManualsInfo(res);
    }
  };

  const handleManualUpload = async (files: FileList | null) => {
    if (!files || files.length === 0 || !token) return;
    setManualUploading(true);
    try {
      const base = API_BASE;
      let latest = null;
      for (const f of Array.from(files)) {
        const fd = new FormData();
        fd.append("file", f);
        const r = await fetch(`${base}/api/manuals/upload`, {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
          body: fd,
        });
        if (!r.ok) throw new Error(await r.text());
        latest = await r.json();
      }
      if (latest) setManualsInfo(latest);
      showToast("DPM Manual Indexed", `${latest?.total_chunks ?? 0} LangChain chunks active`, "emerald");
    } catch (e: unknown) {
      showToast("Manual Upload Failed", e instanceof Error ? e.message : "Error", "crimson");
    } finally {
      setManualUploading(false);
    }
  };

  const handleReindexManuals = async () => {
    if (!token) return;
    setManualUploading(true);
    try {
      const res = await apiFetch<{ backend: string; total_chunks: number; manuals: { filename: string; pages: number; chunks: number; size_kb: number }[] }>("/api/manuals/reindex", { method: "POST" }, token);
      setManualsInfo(res);
      showToast("RAG Index Rebuilt", `${res.total_chunks} chunks indexed`, "emerald");
    } finally {
      setManualUploading(false);
    }
  };

  const handleRagSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !ragQuery.trim()) return;
    const res = await apiFetch<{ hits: { document: string; clause: string; page: number; score: number; text: string }[] }>(
      `/api/manuals/search?q=${encodeURIComponent(ragQuery.trim())}&top_k=4`,
      {},
      token
    );
    setRagHits(res.hits);
  };

  const openCases = cases.filter((c) => c.state !== "PAID");
  const closedCases = cases.filter((c) => c.state === "PAID");
  const baseCases = caseTab === "open" ? openCases : caseTab === "closed" ? closedCases : cases;
  const filtered = baseCases.filter(
    (c) => !filter || `${c.case_id} ${c.item} ${c.pipeline_stage} ${c.holder} ${c.state}`.toLowerCase().includes(filter.toLowerCase())
  );

  const stages = dashboard?.stages || [];
  const budget = dashboard?.budget;

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6">
      <div className="max-w-6xl mx-auto space-y-6">
        {/* Clean Header */}
        <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-white/10">
          <div>
            <div className="text-xs font-medium text-emerald-300 mb-0.5">
              Procurement Agent (LOE-01) · {user?.branchShort}
            </div>
            <h1 className="text-2xl font-semibold tracking-tight text-white">
              Procurement Cases &amp; Pipeline
            </h1>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={openManualsDrawer}
              className="px-3 py-2 rounded-lg border border-white/15 bg-white/5 text-xs font-medium text-slate-200 hover:bg-white/10 transition"
            >
              DPM Manuals (RAG)
            </button>
            <button
              onClick={() => verifyChain()}
              className="px-3 py-2 rounded-lg border border-white/15 bg-white/5 text-xs font-medium text-slate-200 hover:bg-white/10 transition"
            >
              Verify Audit Chain
            </button>
            <button
              onClick={() => navigate("crossings")}
              className="px-3 py-2 rounded-lg border border-white/15 bg-white/5 text-xs font-medium text-slate-200 hover:bg-white/10 transition"
            >
              Zone 1 Crossings
            </button>
            <button
              onClick={() => setNewModal(true)}
              className="px-4 py-2 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200 transition"
            >
              + New Procurement Case
            </button>
          </div>
        </div>

        {/* 4 Summary KPI Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <button
            type="button"
            onClick={() => setCaseTab("open")}
            className="text-left bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-4 border border-white/10 hover:border-white/25 transition"
          >
            <div className="text-xs font-medium text-slate-400">Open Cases</div>
            <div className="text-2xl font-semibold text-white mt-1">{openCases.length}</div>
            <div className="text-[11px] text-emerald-300 mt-1">In progress across DPM 2025 stages</div>
          </button>

          <button
            type="button"
            onClick={() => setCaseTab("closed")}
            className="text-left bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-4 border border-white/10 hover:border-white/25 transition"
          >
            <div className="text-xs font-medium text-slate-400">Closed / Completed</div>
            <div className="text-2xl font-semibold text-white mt-1">{closedCases.length}</div>
            <div className="text-[11px] text-slate-400 mt-1">Final payment settled (PAID)</div>
          </button>

          <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-4 border border-white/10">
            <div className="text-xs font-medium text-slate-400">Stalled / Attention</div>
            <div className="text-2xl font-semibold text-amber-300 mt-1">{dashboard?.stalled_count ?? 0}</div>
            <div className="text-[11px] text-slate-400 mt-1">
              {dashboard?.stalled_cases?.[0]
                ? `${dashboard.stalled_cases[0].case_id} waiting on ${dashboard.stalled_cases[0].holder}`
                : "All cases within stage SLA"}
            </div>
          </div>

          <button
            type="button"
            onClick={openBudgetDrawer}
            className="text-left bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-4 border border-white/10 hover:border-white/25 transition"
          >
            <div className="text-xs font-medium text-slate-400">
              Available Budget ({budget?.code_head || "110/04"})
            </div>
            <div className="text-2xl font-semibold text-emerald-300 mt-1">{budget?.free_pct ?? 100}% Free</div>
            <div className="text-[11px] text-slate-400 mt-1">Click to view ledger entries →</div>
          </button>
        </div>

        {/* Structured Open / Closed / All Cases Table */}
        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl border border-white/10 overflow-hidden">
          <div className="px-5 py-3.5 border-b border-white/10 flex flex-wrap items-center justify-between gap-3 bg-black/25">
            <div className="flex items-center gap-1 bg-black/40 p-1 rounded-lg border border-white/10">
              {[
                { id: "open" as CaseTab, label: `Open Cases (${openCases.length})` },
                { id: "closed" as CaseTab, label: `Closed / Paid (${closedCases.length})` },
                { id: "all" as CaseTab, label: `All (${cases.length})` },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setCaseTab(t.id)}
                  className={`px-3 py-1.5 rounded-md text-xs font-medium transition ${
                    caseTab === t.id
                      ? "bg-white/15 text-white"
                      : "text-slate-400 hover:text-white"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            <input
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="Search case ID, item, holder..."
              className="bg-black/45 border border-white/15 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 w-64 focus:outline-none focus:border-white/35"
            />
          </div>

          {filtered.length === 0 ? (
            <div className="py-12 text-center text-sm text-slate-400">
              No {caseTab === "all" ? "" : caseTab} cases match your filter.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-white/10 text-xs font-medium text-slate-400 bg-black/20">
                    <th className="py-3 px-5">Case ID</th>
                    <th className="py-3 px-4">Item Description</th>
                    <th className="py-3 px-4">Qty</th>
                    <th className="py-3 px-4">Current Stage</th>
                    <th className="py-3 px-4">Waiting On</th>
                    <th className="py-3 px-4 text-right">Est. Value</th>
                    <th className="py-3 px-5 text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/10">
                  {filtered.map((c) => {
                    const isClosed = c.state === "PAID";
                    return (
                      <tr
                        key={c.case_id}
                        onClick={() => openCase(c.case_id)}
                        className="cursor-pointer hover:bg-white/[0.06] transition"
                      >
                        <td className="py-3.5 px-5 font-mono text-xs font-semibold text-white">{c.case_id}</td>
                        <td className="py-3.5 px-4 font-medium text-slate-100">{c.item}</td>
                        <td className="py-3.5 px-4 text-slate-300">{c.qty.toLocaleString()}</td>
                        <td className="py-3.5 px-4 text-slate-200">{c.pipeline_stage}</td>
                        <td className="py-3.5 px-4 text-slate-300">{c.holder}</td>
                        <td className="py-3.5 px-4 text-right font-medium text-white">
                          {c.est_value >= 10000000
                            ? `₹ ${(c.est_value / 10000000).toFixed(2)} Cr`
                            : `₹ ${(c.est_value / 100000).toFixed(2)} L`}
                        </td>
                        <td className="py-3.5 px-5 text-right">
                          <span
                            className={`inline-flex text-[11px] font-medium px-2.5 py-0.5 rounded border ${
                              isClosed
                                ? "bg-white/5 text-slate-300 border-white/15"
                                : "bg-emerald-500/15 text-emerald-200 border-emerald-400/25"
                            }`}
                          >
                            {isClosed ? "Closed · Paid" : "Open"}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Compact Stage Distribution Bar */}
        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10 space-y-3">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold text-slate-200">Stage Distribution Overview</span>
            <span className="text-slate-400">
              Total Allotment: ₹ {((budget?.allotment || 100000000) / 10000000).toFixed(2)} Cr
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2">
            {stages.map((s) => (
              <div key={s.stage} className="p-2.5 rounded-lg bg-white/[0.04] border border-white/10">
                <div className="text-[11px] text-slate-400 truncate">{s.stage}</div>
                <div className="text-lg font-semibold text-white mt-0.5">{s.count}</div>
                <div className="text-[10px] text-slate-500">norm {s.norm_days}d</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Budget Ledger Drawer */}
      {budgetDrawer && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex justify-end">
          <div className="w-full max-w-lg bg-[#0B1118]/95 border-l border-white/15 p-6 overflow-y-auto space-y-4 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <div>
                <div className="text-xs font-medium text-emerald-300">Budget Ledger</div>
                <h3 className="text-lg font-semibold text-white">Code Head {budget?.code_head}</h3>
              </div>
              <button onClick={() => setBudgetDrawer(false)} className="text-sm text-slate-400 hover:text-white">
                Close ✕
              </button>
            </div>
            <div className="divide-y divide-white/10">
              {ledgerEntries.map((e) => (
                <div key={e.id} className="py-3 space-y-1">
                  <div className="flex items-center justify-between text-xs font-medium">
                    <span className={e.type === "EXPENDITURE" ? "text-emerald-300" : "text-amber-300"}>{e.type}</span>
                    <span className="text-white">₹ {e.amount.toLocaleString("en-IN")}</span>
                  </div>
                  <div className="text-xs text-slate-300">{e.note} {e.case_id ? `(${e.case_id})` : ""}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* LangChain Hybrid RAG Manuals Drawer */}
      {manualsDrawer && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex justify-end">
          <div className="w-full max-w-xl bg-[#0B1118]/95 border-l border-white/15 p-6 overflow-y-auto space-y-5 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <div>
                <div className="text-xs font-medium text-sky-300">LangChain Hybrid RAG Knowledge Base</div>
                <h3 className="text-lg font-semibold text-white">DPM 2025 Manuals</h3>
              </div>
              <button onClick={() => setManualsDrawer(false)} className="text-sm text-slate-400 hover:text-white">
                Close ✕
              </button>
            </div>

            <div className="p-3.5 rounded-xl bg-white/[0.04] border border-white/10 space-y-2">
              <div className="text-xs font-medium text-emerald-300">
                Engine: {manualsInfo?.backend || "LangChain FAISS + TF-IDF"} · {manualsInfo?.total_chunks ?? 0} chunks indexed
              </div>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <label className="cursor-pointer px-3 py-1.5 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200">
                  {manualUploading ? "Indexing PDFs..." : "Upload Manual PDF(s)"}
                  <input
                    type="file"
                    accept="application/pdf"
                    multiple
                    disabled={manualUploading}
                    onChange={(e) => handleManualUpload(e.target.files)}
                    className="hidden"
                  />
                </label>
                <button
                  type="button"
                  disabled={manualUploading}
                  onClick={handleReindexManuals}
                  className="px-3 py-1.5 rounded-lg border border-white/15 bg-white/5 text-xs font-medium text-slate-200 hover:bg-white/10"
                >
                  Re-index manuals folder
                </button>
              </div>
            </div>

            <div className="space-y-2">
              <div className="text-xs font-semibold text-slate-300">
                Indexed Manuals ({manualsInfo?.manuals.length ?? 0})
              </div>
              {manualsInfo?.manuals.length ? (
                manualsInfo.manuals.map((m) => (
                  <div key={m.filename} className="p-3 rounded-lg bg-white/[0.03] border border-white/10 flex items-center justify-between text-xs">
                    <div>
                      <div className="font-medium text-white">{m.filename}</div>
                      <div className="text-[11px] text-slate-400">
                        {m.pages} pages · {m.chunks} LangChain chunks · {m.size_kb} KB
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-xs text-slate-400 border border-dashed border-white/15 rounded-lg p-4">
                  Upload PDF manuals above or place them in <code>d:\mas\backend\manuals\</code>.
                </div>
              )}
            </div>

            <form onSubmit={handleRagSearch} className="space-y-3 pt-3 border-t border-white/10">
              <div className="text-xs font-semibold text-slate-200">Search Hybrid RAG (FAISS + TF-IDF)</div>
              <div className="flex gap-2">
                <input
                  value={ragQuery}
                  onChange={(e) => setRagQuery(e.target.value)}
                  placeholder="Search DPMF 10, Para 2.4.2, EMD, Integrity Pact..."
                  className="flex-1 bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-xs text-white"
                />
                <button type="submit" className="px-3.5 py-2 rounded-lg bg-white text-slate-950 text-xs font-semibold">
                  Search
                </button>
              </div>
              {ragHits.length > 0 && (
                <div className="space-y-2 max-h-64 overflow-y-auto">
                  {ragHits.map((h, i) => (
                    <div key={i} className="p-2.5 rounded-lg bg-white/[0.04] border border-white/10 text-xs space-y-1">
                      <div className="flex justify-between font-medium text-slate-200">
                        <span>{h.document} · {h.clause} (p.{h.page})</span>
                        <span className="text-slate-400">score {h.score}</span>
                      </div>
                      <div className="text-[11px] text-slate-300">{h.text}</div>
                    </div>
                  ))}
                </div>
              )}
            </form>
          </div>
        </div>
      )}

      {/* Create Procurement Case Modal */}
      {newModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!newItem.trim()) return;
              await createCase(
                newItem.trim(),
                parseInt(newQty || "1", 10),
                parseInt(newEst || "1000000", 10),
                selectedRoute?.label || "Revenue OTE / ATE (Open / Advertised Tender Enquiry)",
                "RESTRICTED",
                newRouteCode,
                newAddons,
                newRouteFields
              );
              setNewModal(false);
              setNewItem("");
              setNewAddons([]);
            }}
            className="w-full max-w-3xl max-h-[90vh] overflow-y-auto bg-[#0B1118]/95 border border-white/15 rounded-2xl p-6 space-y-4 shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-white/10 pb-3">
              <div>
                <h3 className="text-base font-semibold text-white">Create New Procurement Case</h3>
                <p className="text-xs text-slate-400">Fields and DPMF document pipeline adapt automatically to the selected route.</p>
              </div>
              <button type="button" onClick={() => setNewModal(false)} className="text-sm text-slate-400 hover:text-white">
                ✕
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="space-y-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Item Description</label>
                  <input
                    value={newItem}
                    onChange={(e) => setNewItem(e.target.value)}
                    placeholder="e.g. Ruggedised Tactical Laptops"
                    required
                    className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-sm text-white"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Quantity</label>
                    <input
                      type="number"
                      value={newQty}
                      onChange={(e) => setNewQty(e.target.value)}
                      className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-sm text-white"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-300 mb-1">Est. Value (INR)</label>
                    <input
                      type="number"
                      value={newEst}
                      onChange={(e) => setNewEst(e.target.value)}
                      className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-sm text-white"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Procurement Type / Route</label>
                  <select
                    value={newRouteCode}
                    onChange={(e) => handleRouteChange(e.target.value)}
                    className="w-full bg-black/70 border border-white/15 rounded-lg px-3 py-2 text-xs text-white"
                  >
                    {(["Capital (DAP)", "Revenue (DPM 2025)", "Fast Track / Sovereign"] as const).map((grp) => (
                      <optgroup key={grp} label={grp} className="bg-slate-900">
                        {routeCatalog?.routes
                          .filter((r) => r.group === grp)
                          .map((r) => (
                            <option key={r.code} value={r.code}>
                              {r.label}
                            </option>
                          ))}
                      </optgroup>
                    ))}
                  </select>
                </div>

                {selectedRoute && selectedRoute.dynamic_fields.length > 0 && (
                  <div className="p-3 rounded-xl bg-white/[0.03] border border-white/10 space-y-2.5">
                    <div className="text-xs font-semibold text-slate-200">
                      Route Fields ({selectedRoute.code})
                    </div>
                    {selectedRoute.dynamic_fields.map((fld) => (
                      <div key={fld.key}>
                        <label className="block text-[11px] font-medium text-slate-400 mb-1">{fld.label}</label>
                        <input
                          value={newRouteFields[fld.key] ?? fld.default}
                          onChange={(e) => setNewRouteFields((prev) => ({ ...prev, [fld.key]: e.target.value }))}
                          placeholder={fld.placeholder}
                          className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-xs text-white"
                        />
                      </div>
                    ))}
                  </div>
                )}

                <div className="space-y-1.5">
                  <div className="text-xs font-medium text-slate-300">Specialized Vol. II Add-Ons</div>
                  <div className="space-y-1.5">
                    {routeCatalog?.addons.map((a) => {
                      const active = newAddons.includes(a.code);
                      return (
                        <button
                          key={a.code}
                          type="button"
                          onClick={() => toggleAddon(a.code)}
                          className={`w-full text-left px-3 py-2 rounded-lg border text-xs transition ${
                            active
                              ? "bg-amber-500/15 border-amber-400/40 text-amber-200"
                              : "bg-white/[0.03] border-white/10 text-slate-300 hover:bg-white/[0.07]"
                          }`}
                        >
                          <div className="font-medium">{active ? "✓ " : "+ "}{a.label}</div>
                          <div className="text-[11px] text-slate-400">{a.forms.join(" · ")}</div>
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>

              {selectedRoute && (
                <div className="bg-white/[0.03] border border-white/10 rounded-xl p-4 space-y-3 text-xs">
                  <div className="text-xs font-semibold text-white">Prescribed Document Mapping</div>
                  <div className="space-y-2 border-b border-white/10 pb-3">
                    <div>
                      <span className="text-[11px] text-slate-400 block">Primary Format</span>
                      <span className="text-emerald-300 font-semibold">{selectedRoute.primary_format}</span>
                    </div>
                    <div>
                      <span className="text-[11px] text-slate-400 block">Sanction &amp; Justification</span>
                      <span className="text-slate-200">{selectedRoute.sanction_forms}</span>
                    </div>
                    <div>
                      <span className="text-[11px] text-slate-400 block">Tender / Buying</span>
                      <span className="text-slate-200">{selectedRoute.tender_forms}</span>
                    </div>
                    <div>
                      <span className="text-[11px] text-slate-400 block">Final Order / Contract</span>
                      <span className="text-slate-200">{selectedRoute.contract_forms}</span>
                    </div>
                  </div>

                  <div>
                    <div className="text-xs font-semibold text-slate-200 mb-1">Clauses &amp; Schedules</div>
                    <ul className="space-y-1 text-[11px] text-slate-300">
                      {selectedRoute.clauses.map((cl, idx) => (
                        <li key={idx}>• {cl}</li>
                      ))}
                      {newAddons.flatMap((ac) => {
                        const add = routeCatalog?.addons.find((x) => x.code === ac);
                        return add ? add.clauses.map((c2, j) => <li key={`${ac}-${j}`} className="text-amber-300">• {c2}</li>) : [];
                      })}
                    </ul>
                  </div>
                </div>
              )}
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-white/10">
              <button type="button" onClick={() => setNewModal(false)} className="px-4 py-2 text-xs font-medium text-slate-400 hover:text-white">
                Cancel
              </button>
              <button type="submit" className="px-4 py-2 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200">
                Create Case &amp; Generate Folio 1 →
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
