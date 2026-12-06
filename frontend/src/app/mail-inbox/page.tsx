"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import MailSettingsModal from "@/components/MailSettingsModal";
import PageBackground from "@/components/PageBackground";
import { apiFetch } from "@/lib/api";

interface MailItem {
  id: string;
  recipient_email: string;
  recipient_name: string;
  subject: string;
  html_body: string;
  approval_token: string;
  case_id: string;
  smtp_status: string;
  created_at: string;
}

export default function MailInboxPage() {
  const [emails, setEmails] = useState<MailItem[]>([]);
  const [selected, setSelected] = useState<MailItem | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    setToken(typeof window !== "undefined" ? localStorage.getItem("adn_c2_token") : null);
    apiFetch<{ emails: MailItem[] }>("/api/mail-inbox")
      .then((res) => {
        setEmails(res.emails);
        if (res.emails.length > 0) setSelected(res.emails[0]);
      })
      .catch(() => null);
  }, []);

  return (
    <>
      <PageBackground viewKey="dgo" />
      <div className="min-h-screen p-6 max-w-6xl mx-auto space-y-6">
        <div className="pb-4 border-b border-white/10 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-xs font-medium text-emerald-300">
              Approval Email Archive &amp; Outbox
            </div>
            <h1 className="text-2xl font-semibold text-white mt-0.5">Officer Email Inbox</h1>
          </div>
          <div className="flex items-center gap-2">
            {token && (
              <button
                onClick={() => setShowSettings(true)}
                className="px-3.5 py-2 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200"
              >
                Officer Emails &amp; SMTP ⚙
              </button>
            )}
            <Link
              href="/"
              className="px-3.5 py-2 rounded-lg border border-white/15 bg-white/5 text-xs font-medium text-slate-200 hover:bg-white/10"
            >
              ← Back to Console
            </Link>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-4 border border-white/10 space-y-2">
            <div className="text-xs font-semibold text-slate-300 pb-2 border-b border-white/10">
              Dispatched Emails ({emails.length})
            </div>
            {emails.length === 0 ? (
              <div className="text-xs text-slate-400 py-6 text-center">
                No approval emails dispatched yet. Open any case and click &quot;Email Approver&quot;.
              </div>
            ) : (
              emails.map((m) => (
                <button
                  key={m.id}
                  onClick={() => setSelected(m)}
                  className={`w-full text-left p-3 rounded-lg border-l-4 transition ${
                    selected?.id === m.id
                      ? "border-l-white bg-white/10"
                      : "border-l-white/15 bg-white/[0.02] hover:bg-white/[0.06]"
                  }`}
                >
                  <div className="text-xs font-semibold text-emerald-300">{m.recipient_name}</div>
                  <div className="text-xs font-medium text-white mt-0.5 line-clamp-2">{m.subject}</div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    {m.created_at} · {m.smtp_status}
                  </div>
                </button>
              ))
            )}
          </div>

          <div className="lg:col-span-2 bg-[#0B1117]/78 backdrop-blur-md rounded-xl p-6 border border-white/10 space-y-4">
            {!selected ? (
              <div className="text-sm text-slate-400">
                Select an email to inspect its contents and approval link.
              </div>
            ) : (
              <>
                <div className="pb-3 border-b border-white/10 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="font-mono text-xs text-slate-400">
                      To: {selected.recipient_email}
                    </div>
                    <h2 className="text-lg font-semibold text-white mt-1">{selected.subject}</h2>
                  </div>
                  <Link
                    href={`/approve/${selected.approval_token}`}
                    className="px-4 py-2 rounded-lg bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-500"
                  >
                    Open Approval Link →
                  </Link>
                </div>
                <div
                  className="rounded-lg overflow-hidden border border-white/15 bg-white text-slate-900"
                  dangerouslySetInnerHTML={{ __html: selected.html_body }}
                />
              </>
            )}
          </div>
        </div>
      </div>
      <MailSettingsModal open={showSettings} onClose={() => setShowSettings(false)} token={token} />
    </>
  );
}
