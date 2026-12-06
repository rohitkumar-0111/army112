"use client";

import React, { useEffect, useState } from "react";
import MailSettingsModal, { type OfficerEmailEntry } from "@/components/MailSettingsModal";
import { useC2 } from "@/context/C2Context";
import { API_BASE, apiFetch } from "@/lib/api";
import type { PipelineStep } from "@/lib/types";

const CANONICAL_STAGES: PipelineStep[] = [
  { id: "01", label: "SoC", dpmf: "DPMF 5", stage_name: "01 SoC", doc_type: "SOC", states: ["DRAFT_SOC", "SOC_APPROVED"], approver: "Dir Proc", approvers: ["Dir Proc", "Chairman TEC"] },
  { id: "02", label: "AoN", dpmf: "DPMF 9 + 24", stage_name: "02 AoN", doc_type: "AON", states: ["SPECS_VETTED", "FIN_VETTING", "OBSERVATION"], approver: "IFA", approvers: ["IFA"] },
  { id: "03", label: "RFP", dpmf: "DPMF 11", stage_name: "03 RFP", doc_type: "RFP", states: ["SANCTIONED", "RFP_ISSUED"], approver: "CFA", approvers: ["CFA", "Dir Proc"] },
  { id: "04", label: "TEC", dpmf: "DPMF 23", stage_name: "04 TEC", doc_type: "TEC_REPORT", states: ["BIDS_RECEIVED", "TECH_EVAL"], approver: "Chairman TEC", approvers: ["Chairman TEC", "CFA"] },
  { id: "05", label: "CNC", dpmf: "DPMF 25", stage_name: "05 CNC", doc_type: "CNC_MINUTES", states: ["TEC_APPROVED", "PRICE_OPEN"], approver: "IFA", approvers: ["IFA", "CFA"] },
  { id: "06", label: "Contract", dpmf: "DPMF 13", stage_name: "06 Contract", doc_type: "SUPPLY_ORDER", states: ["CNC", "AWARD_SANCTIONED"], approver: "CFA", approvers: ["CFA", "Dir Proc"] },
  { id: "07", label: "I-Note", dpmf: "I-Note + CRV", stage_name: "07 I-Note", doc_type: "INSPECTION_NOTE", states: ["CONTRACTED", "INSPECTED"], approver: "Chairman TEC", approvers: ["Chairman TEC", "Dir Proc"] },
  { id: "08", label: "Payment", dpmf: "PCDA", stage_name: "08 Payment", doc_type: "CONTINGENT_BILL", states: ["RECEIVED", "BILLED", "PAID"], approver: "IFA", approvers: ["Dir Proc", "IFA"] },
];

type WorkspaceTab = "docs" | "notes" | "bids" | "route";

function officerBadgeStyle(role: string, isDone: boolean, isCurr: boolean): string {
  if (isDone) return "bg-emerald-500/15 text-emerald-200 border-emerald-400/30";
  const r = role.toUpperCase();
  if (isCurr) {
    if (r.includes("CFA")) return "bg-amber-500/20 text-amber-200 border-amber-400/40";
    if (r.includes("IFA")) return "bg-sky-500/20 text-sky-200 border-sky-400/40";
    if (r.includes("TEC") || r.includes("DGQA")) return "bg-indigo-500/20 text-indigo-200 border-indigo-400/40";
    return "bg-white/15 text-white border-white/30";
  }
  return "bg-white/[0.04] text-slate-400 border-white/10";
}

function shortOfficerLabel(role: string): string {
  const r = role.trim();
  if (r === "Chairman TEC") return "DGQA / TEC";
  return r;
}

export default function CaseDetailView() {
  const {
    token,
    activeCase,
    activeCaseId,
    navigate,
    addCaseNote,
    addBid,
    signCaseGate,
    raiseCaseQuery,
    generateFolioPdf,
    sendApprovalEmail,
    verifyChain,
    sendMessage,
    updateCaseDetails,
    routeCatalog,
  } = useC2();

  const [activeTab, setActiveTab] = useState<WorkspaceTab>("docs");
  const [selectedFolioIdx, setSelectedFolioIdx] = useState(0);
  const [noteText, setNoteText] = useState("");
  const [draftOnly, setDraftOnly] = useState(false);
  const [emailLinkInfo, setEmailLinkInfo] = useState<{ url: string; detail: string; status: string } | null>(null);
  const [showEmailModal, setShowEmailModal] = useState(false);
  const [showMailSettings, setShowMailSettings] = useState(false);
  const [emailTargetRole, setEmailTargetRole] = useState("");
  const [emailToName, setEmailToName] = useState("");
  const [emailToAddr, setEmailToAddr] = useState("");
  const [saveEmailDefault, setSaveEmailDefault] = useState(true);
  const [smtpConfigured, setSmtpConfigured] = useState(false);
  const [sendingEmail, setSendingEmail] = useState(false);
  const [queryText, setQueryText] = useState("");
  const [showQueryModal, setShowQueryModal] = useState(false);
  const [showBidModal, setShowBidModal] = useState(false);
  const [bidVendor, setBidVendor] = useState("");
  const [bidPrice, setBidPrice] = useState("12500000");
  const [bidCompliant, setBidCompliant] = useState(true);
  const [bidReason, setBidReason] = useState("OEM & QR parameters verified");
  const [showEditModal, setShowEditModal] = useState(false);
  const [editItem, setEditItem] = useState("");
  const [editQty, setEditQty] = useState("");
  const [editEst, setEditEst] = useState("");
  const [editRouteCode, setEditRouteCode] = useState("DPM_OTE");
  const [editAddons, setEditAddons] = useState<string[]>([]);
  const [editFields, setEditFields] = useState<Record<string, string>>({});
  const [stageInputs, setStageInputs] = useState<Record<string, string>>({});

  useEffect(() => {
    setSelectedFolioIdx(0);
    setEmailLinkInfo(null);
    setActiveTab("docs");
  }, [activeCaseId]);

  useEffect(() => {
    if (!activeCase?.stage_meta?.input_fields) {
      setStageInputs({});
      return;
    }
    const saved = activeCase.route_spec?.stage_inputs || {};
    const next: Record<string, string> = {};
    activeCase.stage_meta.input_fields.forEach((f) => {
      next[f.key] = saved[f.key] ?? f.default ?? "";
    });
    setStageInputs(next);
  }, [activeCase?.case_id, activeCase?.state]);

  if (!activeCase) {
    return <div className="p-8 text-sm text-slate-400">Loading case {activeCaseId}...</div>;
  }

  const c = activeCase;
  const folios = c.folios || [];
  const activeFolio = folios[selectedFolioIdx] || folios[0];
  const currentStageNum = parseInt((c.pipeline_stage || "01").split(" ")[0], 10);
  const routeSteps = c.route_spec?.pipeline_steps?.length ? c.route_spec.pipeline_steps : CANONICAL_STAGES;
  const matchedByState = routeSteps.findIndex((st) => st.states.includes(c.state));
  const activeStepIdx = matchedByState >= 0 ? matchedByState : Math.max(0, Math.min(routeSteps.length - 1, currentStageNum - 1));

  const openEditModal = () => {
    setEditItem(c.item);
    setEditQty(String(c.qty));
    setEditEst(String(c.est_value));
    const rc = c.route_spec?.code || "DPM_OTE";
    setEditRouteCode(rc);
    setEditAddons(c.route_spec?.addons || []);
    const fieldMap: Record<string, string> = {};
    (c.route_spec?.fields || []).forEach((f) => {
      fieldMap[f.key] = f.value;
    });
    setEditFields(fieldMap);
    setShowEditModal(true);
  };

  const selectedEditRoute = routeCatalog?.routes.find((r) => r.code === editRouteCode);

  const handleEditRouteChange = (code: string) => {
    setEditRouteCode(code);
    const rt = routeCatalog?.routes.find((r) => r.code === code);
    const defaults: Record<string, string> = {};
    rt?.dynamic_fields.forEach((f) => {
      defaults[f.key] = editFields[f.key] || f.default;
    });
    setEditFields(defaults);
  };

  const handleNoteSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    await addCaseNote(c.case_id, noteText, draftOnly);
    setNoteText("");
  };

  const openEmailModal = async () => {
    const tgt = c.stage_meta?.approver || c.holder || "CFA";
    setEmailTargetRole(tgt);
    setSaveEmailDefault(true);
    setShowEmailModal(true);
    if (!token) return;
    try {
      const cfg = await apiFetch<{ officers: OfficerEmailEntry[]; smtp: { configured: boolean } }>("/api/mail/config", {}, token);
      setSmtpConfigured(cfg.smtp.configured);
      const match = cfg.officers.find((o) => o.appointment_id === tgt);
      if (match) {
        setEmailToName(match.name);
        setEmailToAddr(match.email);
      } else {
        setEmailToName(`${tgt} Officer`);
        setEmailToAddr("");
      }
    } catch {
      setEmailToName(`${tgt} Officer`);
    }
  };

  const handleDispatchEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!emailToAddr.trim()) return;
    setSendingEmail(true);
    try {
      const res = await sendApprovalEmail(c.case_id, {
        target_appointment: emailTargetRole,
        recipient_email: emailToAddr.trim(),
        recipient_name: emailToName.trim(),
        save_as_default: saveEmailDefault,
      });
      if (res) {
        setEmailLinkInfo({
          url: res.approve_url,
          status: res.smtp_status,
          detail: res.smtp_detail || res.smtp_status,
        });
      }
      setShowEmailModal(false);
    } finally {
      setSendingEmail(false);
    }
  };

  const jumpToStepDoc = (st: PipelineStep) => {
    const idx = folios.findIndex((f) => f.doc_type === st.doc_type);
    if (idx >= 0) {
      setSelectedFolioIdx(idx);
      setActiveTab("docs");
    }
  };

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6">
      <div className="max-w-6xl mx-auto space-y-5">
        {/* 1. Clean Header */}
        <div className="flex flex-wrap items-start justify-between gap-4 pb-4 border-b border-white/10">
          <div>
            <button onClick={() => navigate("loe-procurement")} className="text-xs font-medium text-emerald-300 hover:underline mb-1.5 inline-block">
              ← Back to Procurement Cases
            </button>
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="font-mono text-xs font-semibold px-2.5 py-0.5 rounded bg-white text-slate-950">
                {c.case_id}
              </span>
              <h1 className="text-2xl font-semibold tracking-tight text-white">{c.item}</h1>
              <span className="text-[11px] font-medium px-2.5 py-0.5 rounded bg-amber-500/15 border border-amber-400/25 text-amber-200">
                {c.classification}
              </span>
              <span
                className={`text-[11px] font-medium px-2.5 py-0.5 rounded border ${
                  c.state === "PAID"
                    ? "bg-white/5 text-slate-300 border-white/15"
                    : "bg-emerald-500/15 text-emerald-200 border-emerald-400/25"
                }`}
              >
                {c.state === "PAID" ? "Closed · Paid" : "Open"}
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-400 mt-1.5">
              <span className="font-medium text-slate-200">{c.route_spec?.label || c.route}</span>
              <span>·</span>
              <span>Qty: <strong className="text-white font-medium">{c.qty.toLocaleString()}</strong></span>
              <span>·</span>
              <span>Est: <strong className="text-white font-medium">{c.est_cost}</strong></span>
              <span>·</span>
              <span>Pending With: <strong className="text-amber-300 font-medium">{c.holder}</strong></span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setShowMailSettings(true)}
              className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/15 text-xs font-medium text-slate-200 hover:bg-white/10"
            >
              Officer Emails / SMTP
            </button>
            <button
              onClick={openEditModal}
              className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/15 text-xs font-medium text-slate-200 hover:bg-white/10"
            >
              Edit Route / Details
            </button>
            <button
              onClick={() => sendMessage(`Verify compliance, next signatory & DPM 2025 rules for ${c.case_id}`)}
              className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/15 text-xs font-medium text-slate-200 hover:bg-white/10"
            >
              Ask Agent
            </button>
            <button
              onClick={() => setShowQueryModal(true)}
              className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/15 text-xs font-medium text-slate-200 hover:bg-white/10"
            >
              Raise Query
            </button>
          </div>
        </div>

        {emailLinkInfo && (
          <div className="border-l-4 border-l-amber-400 px-4 py-3 bg-[#0B1117]/85 backdrop-blur-md rounded-r-xl flex flex-wrap items-center justify-between gap-2 border border-white/10">
            <span className="text-xs text-slate-200">
              {emailLinkInfo.status === "SENT_SMTP" ? "✓ " : ""}
              {emailLinkInfo.detail} · Link: <code className="font-mono text-white">{emailLinkInfo.url}</code>
            </span>
            <a href={emailLinkInfo.url} className="text-xs font-medium text-emerald-300 hover:underline">
              Open External Approval Page →
            </a>
          </div>
        )}

        {/* 2. Graphical Approval Flowchart (All Steps, Signing Officers & Active Step) */}
        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-2xl p-5 border border-white/10 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs font-semibold text-white">
                Approval Flowchart · {routeSteps.length}-Stage {c.route_spec?.code || "DPM"} Route
              </div>
              <div className="text-xs text-slate-400 mt-0.5">
                Current Step: <strong className="text-amber-300">{c.pipeline_stage}</strong> · Click any completed step to open its PDF
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-4 text-xs">
              <span className="flex items-center gap-1.5 text-emerald-300">
                <span className="w-2.5 h-2.5 rounded-full bg-emerald-400" /> Signed
              </span>
              <span className="flex items-center gap-1.5 text-amber-300">
                <span className="w-2.5 h-2.5 rounded-full bg-amber-400" /> Current
              </span>
              <span className="flex items-center gap-1.5 text-slate-400">
                <span className="w-2.5 h-2.5 rounded-full bg-slate-500" /> Upcoming
              </span>
              <span className={`px-2.5 py-0.5 rounded text-[11px] font-medium border ${c.stalled ? "border-red-400/30 bg-red-500/15 text-red-200" : "border-emerald-400/25 bg-emerald-500/10 text-emerald-200"}`}>
                SLA {c.day_current}d / {c.day_norm}d
              </span>
            </div>
          </div>

          <div className="overflow-x-auto pb-1">
            <div className="flex items-stretch min-w-max">
              {routeSteps.map((st, idx) => {
                const isPaidDone = c.state === "PAID";
                const isDone = isPaidDone || idx < activeStepIdx;
                const isCurr = !isPaidDone && idx === activeStepIdx;
                const signers = st.approvers?.length ? st.approvers : st.approver ? [st.approver] : ["Dir Proc"];
                const hasFolio = folios.some((f) => f.doc_type === st.doc_type);

                return (
                  <React.Fragment key={st.id}>
                    <button
                      type="button"
                      onClick={() => jumpToStepDoc(st)}
                      title={hasFolio ? `Click to view ${st.doc_type} PDF` : st.label}
                      className={`w-[158px] text-left rounded-xl p-3 border transition-all flex flex-col justify-between gap-2 shrink-0 ${
                        isDone
                          ? "bg-emerald-500/10 border-emerald-400/30 hover:border-emerald-300"
                          : isCurr
                          ? "bg-amber-500/15 border-amber-400/60 ring-1 ring-amber-400/40"
                          : "bg-white/[0.03] border-white/10 hover:border-white/25"
                      } ${hasFolio ? "cursor-pointer" : "cursor-default"}`}
                    >
                      <div className="space-y-1.5">
                        <div className="flex items-center justify-between text-[11px]">
                          <span className={`font-mono font-semibold ${isDone ? "text-emerald-300" : isCurr ? "text-amber-300" : "text-slate-400"}`}>
                            Step {st.id}
                          </span>
                          {isDone ? (
                            <span className="px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-200 text-[10px] font-medium">✓ Signed</span>
                          ) : isCurr ? (
                            <span className="px-1.5 py-0.5 rounded bg-amber-500/25 text-amber-200 text-[10px] font-semibold">Current</span>
                          ) : (
                            <span className="text-slate-500 text-[10px]">Queued</span>
                          )}
                        </div>

                        <div className={`text-xs font-semibold leading-snug ${isDone || isCurr ? "text-white" : "text-slate-300"}`}>
                          {st.label}
                        </div>
                      </div>

                      <div className="space-y-1.5 pt-1.5 border-t border-white/10">
                        <div className="text-[10px] font-medium text-slate-400">
                          {isCurr ? "Pending Signatory" : isDone ? "Signed By" : "Signatory"}
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {signers.map((sig, sIdx) => (
                            <span
                              key={`${st.id}-${sig}-${sIdx}`}
                              className={`text-[10px] font-medium px-1.5 py-0.5 rounded border ${officerBadgeStyle(sig, isDone, isCurr)}`}
                            >
                              {shortOfficerLabel(sig)}
                            </span>
                          ))}
                        </div>
                        {st.dpmf && (
                          <div className="font-mono text-[10px] text-slate-400 truncate pt-0.5">
                            {st.dpmf}
                          </div>
                        )}
                      </div>
                    </button>

                    {idx < routeSteps.length - 1 && (
                      <div className="flex items-center px-1 shrink-0" aria-hidden="true">
                        <svg width="24" height="20" viewBox="0 0 24 20" fill="none">
                          <line
                            x1="2"
                            y1="10"
                            x2="17"
                            y2="10"
                            stroke={isDone ? "#34D399" : isCurr ? "#FBBF24" : "#475569"}
                            strokeWidth="1.75"
                            strokeDasharray={isDone || isCurr ? undefined : "3 3"}
                          />
                          <path
                            d="M14 5L20 10L14 15"
                            stroke={isDone ? "#34D399" : isCurr ? "#FBBF24" : "#475569"}
                            strokeWidth="1.75"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                          />
                        </svg>
                      </div>
                    )}
                  </React.Fragment>
                );
              })}
            </div>
          </div>
        </div>

        {/* 3. Active Gate Action Card + Stage Inputs & Vendor Selection */}
        {c.stage_meta && (
          <div className="bg-[#0B1117]/80 backdrop-blur-md rounded-xl px-5 py-4 border border-white/10 border-l-4 border-l-emerald-400 space-y-3.5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="space-y-0.5">
                <div className="text-xs font-medium text-emerald-300">
                  {c.stage_meta.phase ? `${c.stage_meta.phase} · ` : ""}Gate: {c.state} → {c.stage_meta.next_state} ({c.stage_meta.next_stage})
                </div>
                <div className="text-sm font-semibold text-white">{c.stage_meta.action_label}</div>
                <div className="text-xs text-slate-400">
                  {c.stage_meta.authority ? <>Authority: <strong className="text-slate-200 font-medium">{c.stage_meta.authority}</strong> · </> : null}
                  Required Document: <strong className="text-white font-medium">{c.stage_meta.required_doc}</strong>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => generateFolioPdf(c.case_id, c.stage_meta!.doc_type, stageInputs)}
                  className="px-3 py-2 rounded-lg bg-white/5 border border-white/15 text-xs font-medium text-slate-200 hover:bg-white/10 transition"
                >
                  Generate {c.stage_meta.doc_type} PDF
                </button>
                <button
                  onClick={openEmailModal}
                  className="px-3 py-2 rounded-lg bg-amber-500/15 border border-amber-400/30 text-xs font-medium text-amber-200 hover:bg-amber-500/25 transition"
                >
                  Email {c.stage_meta.approver}
                </button>
                {c.state !== "PAID" && (
                  <button
                    onClick={() => signCaseGate(c.case_id, `${c.stage_meta!.action_label} via Portal`, stageInputs)}
                    className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-500 transition"
                  >
                    Sign &amp; Advance ({c.stage_meta.approver}) →
                  </button>
                )}
              </div>
            </div>

            {c.bids.length > 0 && ["RFP_ISSUED", "BIDS_RECEIVED", "TECH_EVAL", "TEC_APPROVED", "PRICE_OPEN", "CNC"].includes(c.state) && (() => {
              const compliantBids = c.bids
                .filter((b) => b.result === "Compliant")
                .sort((a, b) => (a.price ?? Number.MAX_SAFE_INTEGER) - (b.price ?? Number.MAX_SAFE_INTEGER));
              const l1 = compliantBids[0];
              return (
                <div className="bg-black/30 border border-white/10 rounded-lg px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="text-slate-300">
                    Bids Logged: <strong className="text-white">{c.bids.length}</strong> ({compliantBids.length} Compliant) ·{" "}
                    {c.price_key_released && l1 ? (
                      <span className="text-emerald-300 font-medium">
                        Selected L1 Vendor: <strong>{l1.vendor_name}</strong> ({l1.price_display})
                      </span>
                    ) : (
                      <span className="text-amber-300 font-medium">Commercial prices sealed until CFA TEC Approval</span>
                    )}
                  </div>
                  {c.price_key_released && compliantBids.length > 1 && (
                    <div className="flex flex-wrap gap-1.5 text-[11px]">
                      {compliantBids.map((b, i) => (
                        <span
                          key={b.bid_id}
                          className={`px-2 py-0.5 rounded border font-medium ${
                            i === 0
                              ? "border-emerald-400/35 bg-emerald-500/15 text-emerald-200"
                              : "border-white/15 bg-white/5 text-slate-300"
                          }`}
                        >
                          L{i + 1}: {b.vendor_name} ({b.price_display})
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              );
            })()}

            {c.stage_meta.input_fields && c.stage_meta.input_fields.length > 0 && c.state !== "PAID" && (
              <div className="pt-3 border-t border-white/10">
                <div className="text-xs font-semibold text-slate-200 mb-2">
                  Enter Stage Details for Official Document ({c.stage_meta.doc_type})
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
                  {c.stage_meta.input_fields.map((fld) => (
                    <div key={fld.key}>
                      <label className="block text-[11px] font-medium text-slate-400 mb-1 truncate">{fld.label}</label>
                      <input
                        value={stageInputs[fld.key] ?? ""}
                        onChange={(e) => setStageInputs((prev) => ({ ...prev, [fld.key]: e.target.value }))}
                        placeholder={fld.placeholder}
                        className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-white/35"
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* 4. Clean 4-Tab Workspace */}
        <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-2xl border border-white/10 overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-2 px-5 pt-3 border-b border-white/10 bg-black/25">
            <div className="flex flex-wrap gap-1">
              {[
                { id: "docs" as WorkspaceTab, label: `Documents & PDF (${folios.length})` },
                { id: "notes" as WorkspaceTab, label: `Notes & Signatures (${c.notes.length})` },
                { id: "bids" as WorkspaceTab, label: `Bids & CST (${c.bids.length})` },
                { id: "route" as WorkspaceTab, label: `Route & DPM Rules (${c.route_spec?.code || "DPM"})` },
              ].map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`px-3.5 py-2 text-xs font-medium rounded-t-lg border-b-2 transition ${
                    activeTab === tab.id
                      ? "border-white text-white bg-white/10"
                      : "border-transparent text-slate-400 hover:text-white"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-2 pb-2">
              <button
                onClick={() => verifyChain()}
                className="px-2.5 py-1 rounded-md bg-white/5 border border-white/15 text-[11px] font-medium text-emerald-300 hover:bg-white/10"
              >
                Verify Hash Chain
              </button>
            </div>
          </div>

          {activeTab === "docs" && (
            <div className="p-5 space-y-4">
              {folios.length === 0 ? (
                <div className="text-xs text-slate-400 py-8 text-center">
                  No PDF documents generated yet. Click &quot;Generate {c.stage_meta?.doc_type || "SOC"} PDF&quot; above.
                </div>
              ) : (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="flex flex-wrap gap-2">
                      {folios.map((f, idx) => (
                        <button
                          key={f.id}
                          onClick={() => setSelectedFolioIdx(idx)}
                          className={`text-xs font-medium px-3 py-1.5 rounded-lg border transition ${
                            selectedFolioIdx === idx
                              ? "border-white bg-white text-slate-950"
                              : "border-white/15 bg-white/5 text-slate-300 hover:bg-white/10"
                          }`}
                        >
                          <span className="font-mono text-[11px] opacity-75 mr-1.5">F{f.folio_no}</span>
                          {f.doc_type.replace(/_/g, " ")}
                        </button>
                      ))}
                    </div>
                    {activeFolio && (
                      <a
                        href={`${API_BASE}${activeFolio.pdf_url}`}
                        target="_blank"
                        rel="noreferrer"
                        className="text-xs font-medium text-sky-300 hover:underline shrink-0"
                      >
                        Open / Download PDF ↗
                      </a>
                    )}
                  </div>

                  {activeFolio && (
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center justify-between text-xs text-slate-400 px-1">
                        <span className="font-medium text-slate-200">{activeFolio.title}</span>
                        <span className="font-mono text-[11px]">
                          SHA-256: <span className="text-emerald-300">{activeFolio.sha256}</span>
                        </span>
                      </div>
                      <iframe
                        src={`${API_BASE}${activeFolio.pdf_url}#toolbar=1&navpanes=0`}
                        title={activeFolio.title}
                        className="w-full h-[560px] rounded-xl border border-white/15 bg-slate-900"
                      />
                    </div>
                  )}
                </>
              )}
            </div>
          )}

          {activeTab === "notes" && (
            <div className="p-5 grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-200">Hash-Chained Note Sheet</span>
                  <span className="text-xs text-slate-400">SHA-256 linked</span>
                </div>

                <div className="space-y-2.5 max-h-[360px] overflow-y-auto pr-1">
                  {c.notes.map((n) => (
                    <div key={n.note_no} className="border-l-4 border-l-emerald-400 pl-3.5 py-2.5 bg-white/[0.03] rounded-r-lg border border-white/10">
                      <div className="flex items-center justify-between text-xs mb-1">
                        <span className="font-semibold text-white">
                          Note {n.note_no} · {n.author} ({n.type})
                        </span>
                        <span className="font-mono text-[11px] text-slate-400">{n.signed_at} · #{n.hash}</span>
                      </div>
                      <div className="text-xs text-slate-300 leading-relaxed">{n.text}</div>
                    </div>
                  ))}
                </div>

                <form onSubmit={handleNoteSubmit} className="space-y-2.5 pt-3 border-t border-white/10">
                  <textarea
                    value={noteText}
                    onChange={(e) => setNoteText(e.target.value)}
                    rows={2}
                    placeholder="Append signed remark to Note Sheet..."
                    className="w-full bg-black/50 border border-white/15 rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-white/35"
                  />
                  <div className="flex items-center justify-between">
                    <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer select-none">
                      <input type="checkbox" checked={draftOnly} onChange={(e) => setDraftOnly(e.target.checked)} />
                      Save as private draft only
                    </label>
                    <button type="submit" className="px-3.5 py-1.5 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200">
                      {draftOnly ? "Save Draft" : "Sign & Append Note →"}
                    </button>
                  </div>
                </form>
              </div>

              <div className="space-y-4">
                <div className="text-xs font-semibold text-slate-200">Gate Cryptographic Signature Chain</div>
                <div className="divide-y divide-white/10 bg-white/[0.03] rounded-xl border border-white/10 px-4">
                  {c.signature_chain.map((s) => (
                    <div key={s.role} className="py-3 flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-200">{s.role}</span>
                      <span className={`font-semibold ${s.signed ? "text-emerald-300" : "text-amber-300"}`}>
                        {s.signed ? "Signed" : "Pending"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === "bids" && (
            <div className="p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-3 text-xs">
                  <span className="font-semibold text-slate-200">Vendor Bids &amp; TEC Matrix</span>
                  <span className={`px-2.5 py-0.5 rounded text-[11px] font-medium border ${c.price_key_released ? "border-emerald-400/30 bg-emerald-500/15 text-emerald-200" : "border-amber-400/30 bg-amber-500/15 text-amber-200"}`}>
                    {c.price_key_released ? "Prices Decrypted" : "Prices Sealed (Fernet)"}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => generateFolioPdf(c.case_id, "CST", stageInputs)}
                    className="px-3 py-1.5 rounded-lg bg-white/5 border border-white/15 text-xs font-medium text-slate-200 hover:bg-white/10"
                  >
                    Generate CST PDF
                  </button>
                  <button
                    onClick={() => setShowBidModal(true)}
                    className="px-3.5 py-1.5 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200"
                  >
                    + Add Vendor Bid
                  </button>
                </div>
              </div>

              {c.bids.length === 0 ? (
                <div className="text-xs text-slate-400 py-6 text-center bg-white/[0.03] rounded-xl border border-white/10">
                  No vendor bids logged yet. Click &quot;+ Add Vendor Bid&quot; to submit a sealed quote.
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-white/10 font-semibold text-slate-400">
                        <th className="py-2">Vendor</th>
                        <th className="py-2">Technical Result</th>
                        <th className="py-2">Compliance Notes</th>
                        <th className="py-2 text-right">Quoted Price</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-white/10">
                      {c.bids.map((b) => (
                        <tr key={b.bid_id}>
                          <td className="py-2.5 text-white font-medium">{b.vendor_name}</td>
                          <td className={`py-2.5 font-semibold ${b.result === "Compliant" ? "text-emerald-300" : "text-red-300"}`}>{b.result}</td>
                          <td className="py-2.5 text-slate-300">{b.reason}</td>
                          <td className="py-2.5 text-right font-mono font-medium text-white">{b.price_display}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {activeTab === "route" && c.route_spec && (
            <div className="p-5 space-y-4">
              {c.route_spec.agent_rationale && (
                <div className="bg-emerald-500/10 border border-emerald-400/25 rounded-xl p-4 space-y-1.5">
                  <div className="text-xs font-semibold text-emerald-200">Agent Route Selection Rationale</div>
                  <div className="text-xs text-slate-200 leading-relaxed">{c.route_spec.agent_rationale}</div>
                  {c.route_spec.rag_sources && c.route_spec.rag_sources.length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-1 text-[11px] text-slate-300">
                      {c.route_spec.rag_sources.map((src, i) => (
                        <span key={i} className="px-2 py-0.5 rounded bg-black/40 border border-white/15 font-mono">
                          {src.document} · {src.clause}, p.{src.page}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                <div className="space-y-2 bg-white/[0.03] p-4 rounded-xl border border-white/10">
                  <div className="font-semibold text-white">DPMF / Form Mapping</div>
                  <div><span className="text-slate-400">Primary:</span> <span className="text-slate-100">{c.route_spec.primary_format}</span></div>
                  <div><span className="text-slate-400">Sanction:</span> <span className="text-slate-100">{c.route_spec.sanction_forms}</span></div>
                  <div><span className="text-slate-400">Tender:</span> <span className="text-slate-100">{c.route_spec.tender_forms}</span></div>
                  <div><span className="text-slate-400">Contract:</span> <span className="text-slate-100">{c.route_spec.contract_forms}</span></div>
                  {c.route_spec.fields.map((fld) => (
                    <div key={fld.key}>
                      <span className="text-slate-400">{fld.label}:</span>{" "}
                      <span className="text-white font-medium">{fld.value}</span>
                    </div>
                  ))}
                </div>

                <div className="space-y-1.5 bg-white/[0.03] p-4 rounded-xl border border-white/10">
                  <div className="font-semibold text-white">Route Clauses &amp; Add-Ons</div>
                  {c.route_spec.clauses.map((cl, i) => (
                    <div key={i} className="text-slate-300">• {cl}</div>
                  ))}
                  {c.route_spec.addon_clauses.map((cl, i) => (
                    <div key={`ao-${i}`} className="text-amber-300">• {cl}</div>
                  ))}
                  {c.route_spec.addon_forms.length > 0 && (
                    <div className="font-medium text-emerald-300 pt-1">
                      Add-On Forms: {c.route_spec.addon_forms.join(" · ")}
                    </div>
                  )}
                </div>

                <div className="space-y-1.5 bg-white/[0.03] p-4 rounded-xl border border-white/10">
                  <div className="font-semibold text-white">4-Part Tender Structure</div>
                  {c.route_spec.backbone.map((bp) => (
                    <div key={bp.part} className="text-slate-300">
                      <strong className="text-white">{bp.part}:</strong> {bp.details}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Modals */}
      {showQueryModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-[#0B1118]/95 border border-white/15 rounded-2xl p-6 space-y-4 shadow-2xl">
            <div className="text-sm font-semibold text-white">Raise Observation / Query</div>
            <textarea
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
              rows={3}
              placeholder="Enter observation to return case to Dir Proc..."
              className="w-full bg-black/50 border border-white/15 rounded-lg p-3 text-xs text-white"
            />
            <div className="flex justify-end gap-2">
              <button onClick={() => setShowQueryModal(false)} className="px-3 py-1.5 text-xs text-slate-400 hover:text-white">
                Cancel
              </button>
              <button
                onClick={async () => {
                  await raiseCaseQuery(c.case_id, queryText || "Clarification sought on LPP variance.");
                  setShowQueryModal(false);
                  setQueryText("");
                }}
                className="px-4 py-1.5 rounded-lg bg-amber-600 text-white text-xs font-medium hover:bg-amber-500"
              >
                Submit Query →
              </button>
            </div>
          </div>
        </div>
      )}

      {showBidModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!bidVendor.trim()) return;
              await addBid(c.case_id, bidVendor.trim(), parseInt(bidPrice || "1000000", 10), bidCompliant, bidReason);
              setShowBidModal(false);
              setBidVendor("");
            }}
            className="w-full max-w-md bg-[#0B1118]/95 border border-white/15 rounded-2xl p-6 space-y-4 shadow-2xl"
          >
            <div className="text-sm font-semibold text-white">Add Encrypted Vendor Bid ({c.case_id})</div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Vendor Name</label>
              <input
                value={bidVendor}
                onChange={(e) => setBidVendor(e.target.value)}
                placeholder="e.g. Bharat Electronics Ltd"
                required
                className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Quoted Price (INR — Sealed with Fernet)</label>
              <input
                type="number"
                value={bidPrice}
                onChange={(e) => setBidPrice(e.target.value)}
                className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">TEC Compliance Note</label>
              <input
                value={bidReason}
                onChange={(e) => setBidReason(e.target.value)}
                className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-xs text-white"
              />
            </div>
            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input type="checkbox" checked={bidCompliant} onChange={(e) => setBidCompliant(e.target.checked)} />
              Technically Compliant (PASS)
            </label>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowBidModal(false)} className="px-3 py-1.5 text-xs text-slate-400 hover:text-white">
                Cancel
              </button>
              <button type="submit" className="px-4 py-1.5 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200">
                Encrypt &amp; Log Bid →
              </button>
            </div>
          </form>
        </div>
      )}

      {showEditModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await updateCaseDetails(c.case_id, {
                item: editItem.trim(),
                qty: parseInt(editQty || "1", 10),
                est_value: parseInt(editEst || "100000", 10),
                route_code: editRouteCode,
                addons: editAddons,
                route_fields: editFields,
              });
              setShowEditModal(false);
            }}
            className="w-full max-w-2xl max-h-[90vh] overflow-y-auto bg-[#0B1118]/95 border border-white/15 rounded-2xl p-6 space-y-4 shadow-2xl"
          >
            <div className="text-base font-semibold text-white">Edit Case Details &amp; Route ({c.case_id})</div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="md:col-span-3">
                <label className="block text-xs font-medium text-slate-300 mb-1">Item Description</label>
                <input value={editItem} onChange={(e) => setEditItem(e.target.value)} className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-xs text-white" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Quantity</label>
                <input type="number" value={editQty} onChange={(e) => setEditQty(e.target.value)} className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-xs text-white" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Est. Value (INR)</label>
                <input type="number" value={editEst} onChange={(e) => setEditEst(e.target.value)} className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-xs text-white" />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Procurement Route</label>
                <select value={editRouteCode} onChange={(e) => handleEditRouteChange(e.target.value)} className="w-full bg-black/70 border border-white/15 rounded-lg px-2.5 py-2 text-xs text-white">
                  {routeCatalog?.routes.map((r) => (
                    <option key={r.code} value={r.code} className="bg-slate-900">{r.label}</option>
                  ))}
                </select>
              </div>
            </div>

            {selectedEditRoute && selectedEditRoute.dynamic_fields.length > 0 && (
              <div className="p-3 rounded-xl bg-white/[0.03] border border-white/10 space-y-2">
                <div className="text-xs font-semibold text-slate-200">Route Fields ({selectedEditRoute.code})</div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
                  {selectedEditRoute.dynamic_fields.map((fld) => (
                    <div key={fld.key}>
                      <label className="block text-[11px] font-medium text-slate-400 mb-1">{fld.label}</label>
                      <input
                        value={editFields[fld.key] ?? fld.default}
                        onChange={(e) => setEditFields((prev) => ({ ...prev, [fld.key]: e.target.value }))}
                        className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-xs text-white"
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="flex flex-wrap gap-2">
              {routeCatalog?.addons.map((a) => {
                const active = editAddons.includes(a.code);
                return (
                  <button
                    key={a.code}
                    type="button"
                    onClick={() => setEditAddons((prev) => (prev.includes(a.code) ? prev.filter((x) => x !== a.code) : [...prev, a.code]))}
                    className={`px-2.5 py-1.5 rounded-lg border text-xs ${
                      active ? "bg-amber-500/15 border-amber-400/40 text-amber-200" : "border-white/15 bg-white/5 text-slate-300"
                    }`}
                  >
                    {active ? "✓ " : "+ "}{a.label}
                  </button>
                );
              })}
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowEditModal(false)} className="px-3 py-1.5 text-xs text-slate-400 hover:text-white">
                Cancel
              </button>
              <button type="submit" className="px-4 py-1.5 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200">
                Save &amp; Update PDF →
              </button>
            </div>
          </form>
        </div>
      )}

      {showEmailModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <form onSubmit={handleDispatchEmail} className="w-full max-w-md bg-[#0B1118]/95 border border-white/15 rounded-2xl p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <div className="text-sm font-semibold text-white">Dispatch Approval Email ({c.case_id})</div>
              <button
                type="button"
                onClick={() => {
                  setShowEmailModal(false);
                  setShowMailSettings(true);
                }}
                className="text-xs font-medium text-sky-300 hover:underline"
              >
                Configure SMTP ⚙
              </button>
            </div>

            {!smtpConfigured && (
              <div className="text-xs px-3 py-2 rounded-lg bg-amber-500/15 border border-amber-400/30 text-amber-200">
                External SMTP not configured yet — email will also be captured in Mail Inbox unless Gmail/SMTP is configured.
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Approving Role</label>
              <input value={emailTargetRole} readOnly className="w-full bg-white/[0.04] border border-white/10 rounded-lg px-3 py-1.5 text-xs text-slate-200 font-mono" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Officer Name &amp; Rank</label>
              <input value={emailToName} onChange={(e) => setEmailToName(e.target.value)} required className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-1.5 text-xs text-white" />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Officer Email Address</label>
              <input
                type="email"
                value={emailToAddr}
                onChange={(e) => setEmailToAddr(e.target.value)}
                placeholder="officer@gmail.com"
                required
                className="w-full bg-black/50 border border-white/15 rounded-lg px-3 py-1.5 text-xs text-white font-mono"
              />
            </div>

            <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input type="checkbox" checked={saveEmailDefault} onChange={(e) => setSaveEmailDefault(e.target.checked)} />
              Save as default email for {emailTargetRole}
            </label>

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowEmailModal(false)} className="px-3 py-1.5 text-xs text-slate-400 hover:text-white">
                Cancel
              </button>
              <button
                type="submit"
                disabled={sendingEmail}
                className="px-4 py-1.5 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200"
              >
                {sendingEmail ? "Sending..." : "Send Approval Email →"}
              </button>
            </div>
          </form>
        </div>
      )}

      <MailSettingsModal
        open={showMailSettings}
        onClose={() => setShowMailSettings(false)}
        token={token}
        onSaved={(officers, configured) => {
          setSmtpConfigured(configured);
          const match = officers.find((o) => o.appointment_id === emailTargetRole);
          if (match) {
            setEmailToName(match.name);
            setEmailToAddr(match.email);
          }
        }}
      />
    </div>
  );
}
