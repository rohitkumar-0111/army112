"use client";

import React, { use, useEffect, useState } from "react";
import Link from "next/link";
import PageBackground from "@/components/PageBackground";
import { API_BASE, apiFetch } from "@/lib/api";

interface ApprovalPayload {
  status: string;
  target_appointment: string;
  recipient_name: string;
  case: {
    case_id: string;
    item: string;
    qty: number;
    est_value: number;
    state: string;
    pipeline_stage: string;
    classification: string;
    price_key_released: boolean;
  };
  folios: { id: number; folio_no: number; title: string; sha256: string; pdf_url: string }[];
}

export default function ExternalApprovalPage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const [data, setData] = useState<ApprovalPayload | null>(null);
  const [error, setError] = useState("");
  const [remark, setRemark] = useState("");
  const [selectedFolio, setSelectedFolio] = useState(0);
  const [acting, setActing] = useState(false);

  const load = () => {
    apiFetch<ApprovalPayload>(`/api/approvals/email/${token}`)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Invalid token"));
  };

  useEffect(() => {
    load();
  }, [token]);

  const handleAct = async (action: "APPROVE" | "QUERY") => {
    setActing(true);
    try {
      await apiFetch(`/api/approvals/email/${token}/act`, {
        method: "POST",
        body: JSON.stringify({ action, remark }),
      });
      load();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Action failed");
    } finally {
      setActing(false);
    }
  };

  const activeFolio = data?.folios[selectedFolio] || data?.folios[0];

  return (
    <>
      <PageBackground viewKey="loe-procurement" />
      <div className="min-h-screen p-6 max-w-5xl mx-auto space-y-6">
        <div className="pb-4 border-b border-white/10 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs font-medium text-emerald-300">
              External Officer Clearance Portal · Single-Use Token
            </div>
            <h1 className="text-2xl font-semibold text-white mt-1">
              {data ? `${data.case.case_id} — ${data.case.item}` : "Clearance Verification"}
            </h1>
          </div>
          <Link
            href="/"
            className="px-3.5 py-2 rounded-lg border border-white/15 bg-white/5 text-xs font-medium text-slate-200 hover:bg-white/10"
          >
            Open Main Console →
          </Link>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-red-500/15 border border-red-400/30 text-xs text-red-200">
            {error}
          </div>
        )}

        {data && data.status === "APPROVED" && (
          <div className="p-4 rounded-xl bg-emerald-500/15 border border-emerald-400/30 text-xs text-emerald-200 font-medium">
            Approval recorded for {data.case.case_id} ({data.case.item}) — Case advanced to{" "}
            {data.case.pipeline_stage} ({data.case.state}).
          </div>
        )}

        {data && (
          <>
            <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10 flex flex-wrap items-center justify-between gap-4">
              <div className="space-y-1 text-xs text-slate-300">
                <div>
                  Target Appointment:{" "}
                  <strong className="text-white">{data.target_appointment}</strong> ({data.recipient_name})
                </div>
                <div>
                  Stage:{" "}
                  <strong className="text-white">
                    {data.case.pipeline_stage} ({data.case.state})
                  </strong>{" "}
                  · Est. Value:{" "}
                  <strong className="text-white">
                    ₹ {data.case.est_value.toLocaleString("en-IN")}
                  </strong>{" "}
                  · Bids:{" "}
                  <strong className={data.case.price_key_released ? "text-emerald-300" : "text-amber-300"}>
                    {data.case.price_key_released ? "Decrypted" : "Sealed"}
                  </strong>
                </div>
              </div>
              <span
                className={`text-xs font-medium px-3 py-1 rounded border ${
                  data.status === "PENDING"
                    ? "bg-amber-500/15 border-amber-400/30 text-amber-200"
                    : "bg-emerald-500/15 border-emerald-400/30 text-emerald-200"
                }`}
              >
                {data.status === "PENDING" ? "Awaiting Action" : `Signed (${data.status})`}
              </span>
            </div>

            {data.folios.length > 0 && (
              <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10 space-y-3">
                <div className="flex flex-wrap gap-2">
                  {data.folios.map((f, i) => (
                    <button
                      key={f.id}
                      onClick={() => setSelectedFolio(i)}
                      className={`text-xs font-medium px-3 py-1.5 rounded-lg border transition ${
                        selectedFolio === i
                          ? "border-white bg-white text-slate-950"
                          : "border-white/15 bg-white/5 text-slate-300 hover:bg-white/10"
                      }`}
                    >
                      {f.title}
                    </button>
                  ))}
                </div>
                {activeFolio && (
                  <>
                    <div className="flex items-center justify-between font-mono text-[11px] text-slate-400">
                      <span>SHA-256: {activeFolio.sha256}</span>
                      <a
                        href={`${API_BASE}${activeFolio.pdf_url}`}
                        target="_blank"
                        rel="noreferrer"
                        className="font-sans text-sky-300 hover:underline"
                      >
                        Open PDF in Tab ↗
                      </a>
                    </div>
                    <iframe
                      src={`${API_BASE}${activeFolio.pdf_url}#toolbar=1&navpanes=0`}
                      title={activeFolio.title}
                      className="w-full h-[460px] rounded-xl border border-white/15 bg-slate-900"
                    />
                  </>
                )}
              </div>
            )}

            {data.status === "PENDING" && (
              <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-5 border border-white/10 space-y-4">
                <div className="text-xs text-slate-300">
                  Signing unlocks sealed commercial bids (when applicable) and appends an immutable hash-chained approval note.
                </div>
                <textarea
                  value={remark}
                  onChange={(e) => setRemark(e.target.value)}
                  rows={2}
                  placeholder="Optional concurrence remark or query observation..."
                  className="w-full bg-black/50 border border-white/15 rounded-lg p-3 text-sm text-white"
                />
                <div className="flex flex-wrap gap-3">
                  <button
                    disabled={acting}
                    onClick={() => handleAct("APPROVE")}
                    className="px-5 py-2.5 rounded-lg bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-500"
                  >
                    Approve &amp; Sign →
                  </button>
                  <button
                    disabled={acting}
                    onClick={() => handleAct("QUERY")}
                    className="px-4 py-2.5 rounded-lg bg-amber-500/15 border border-amber-400/30 text-xs font-medium text-amber-200 hover:bg-amber-500/25"
                  >
                    Raise Query
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </>
  );
}
