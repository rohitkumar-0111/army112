"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

export interface OfficerEmailEntry {
  appointment_id: string;
  name: string;
  email: string;
}

export interface SmtpConfigState {
  host: string;
  port: number;
  username: string;
  password: string;
  from_email: string;
  use_tls: boolean;
  use_ssl: boolean;
  has_password?: boolean;
  configured?: boolean;
}

interface MailSettingsModalProps {
  open: boolean;
  onClose: () => void;
  token: string | null;
  onSaved?: (officers: OfficerEmailEntry[], smtpConfigured: boolean) => void;
}

export default function MailSettingsModal({ open, onClose, token, onSaved }: MailSettingsModalProps) {
  const [officers, setOfficers] = useState<OfficerEmailEntry[]>([]);
  const [smtp, setSmtp] = useState<SmtpConfigState>({
    host: "smtp.gmail.com",
    port: 587,
    username: "",
    password: "",
    from_email: "",
    use_tls: true,
    use_ssl: false,
  });
  const [testEmail, setTestEmail] = useState("");
  const [statusMsg, setStatusMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open || !token) return;
    setStatusMsg(null);
    apiFetch<{
      officers: OfficerEmailEntry[];
      smtp: Omit<SmtpConfigState, "password"> & { has_password: boolean; configured: boolean };
    }>("/api/mail/config", {}, token)
      .then((res) => {
        setOfficers(res.officers);
        setSmtp({
          host: res.smtp.host,
          port: res.smtp.port,
          username: res.smtp.username,
          password: "",
          from_email: res.smtp.from_email,
          use_tls: res.smtp.use_tls,
          use_ssl: res.smtp.use_ssl,
          has_password: res.smtp.has_password,
          configured: res.smtp.configured,
        });
        if (!testEmail && res.officers[0]?.email) {
          setTestEmail(res.officers[0].email);
        }
      })
      .catch(() => null);
  }, [open, token]);

  if (!open) return null;

  const applyPreset = (preset: "gmail" | "outlook" | "local") => {
    if (preset === "gmail") {
      setSmtp((s) => ({ ...s, host: "smtp.gmail.com", port: 587, use_tls: true, use_ssl: false }));
    } else if (preset === "outlook") {
      setSmtp((s) => ({ ...s, host: "smtp.office365.com", port: 587, use_tls: true, use_ssl: false }));
    } else {
      setSmtp((s) => ({ ...s, host: "127.0.0.1", port: 1025, use_tls: false, use_ssl: false, username: "", password: "" }));
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setSaving(true);
    setStatusMsg(null);
    try {
      const res = await apiFetch<{
        officers: OfficerEmailEntry[];
        smtp: { configured: boolean };
      }>(
        "/api/mail/config",
        {
          method: "PUT",
          body: JSON.stringify({
            officers,
            smtp: {
              host: smtp.host,
              port: Number(smtp.port),
              username: smtp.username,
              password: smtp.password || undefined,
              from_email: smtp.from_email || smtp.username,
              use_tls: smtp.use_tls,
              use_ssl: smtp.use_ssl,
            },
          }),
        },
        token
      );
      setOfficers(res.officers);
      setStatusMsg({ ok: true, text: "Officer email directory & SMTP settings saved." });
      onSaved?.(res.officers, res.smtp.configured);
    } catch (err: unknown) {
      setStatusMsg({ ok: false, text: err instanceof Error ? err.message : "Failed to save settings" });
    } finally {
      setSaving(false);
    }
  };

  const handleSendTest = async () => {
    if (!token || !testEmail.trim()) return;
    setStatusMsg({ ok: true, text: "Sending test email..." });
    try {
      await apiFetch(
        "/api/mail/config",
        {
          method: "PUT",
          body: JSON.stringify({
            officers,
            smtp: {
              host: smtp.host,
              port: Number(smtp.port),
              username: smtp.username,
              password: smtp.password || undefined,
              from_email: smtp.from_email || smtp.username,
              use_tls: smtp.use_tls,
              use_ssl: smtp.use_ssl,
            },
          }),
        },
        token
      );
      const res = await apiFetch<{ status: string; detail: string }>(
        "/api/mail/test",
        { method: "POST", body: JSON.stringify({ to_email: testEmail.trim() }) },
        token
      );
      setStatusMsg({
        ok: res.status === "SENT_SMTP",
        text: res.status === "SENT_SMTP" ? `Test email sent: ${res.detail}` : `SMTP did not deliver: ${res.detail}`,
      });
    } catch (err: unknown) {
      setStatusMsg({ ok: false, text: err instanceof Error ? err.message : "Test email failed" });
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
      <form
        onSubmit={handleSave}
        className="w-full max-w-3xl max-h-[90vh] overflow-y-auto bg-[#0B1118]/95 border border-white/15 rounded-2xl p-6 space-y-5 shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-white/10 pb-3">
          <div>
            <div className="text-xs font-medium text-emerald-300">Email Directory &amp; SMTP</div>
            <h2 className="text-base font-semibold text-white mt-0.5">
              Officer Email Addresses &amp; Outbound Mail Server
            </h2>
          </div>
          <button type="button" onClick={onClose} className="text-sm text-slate-400 hover:text-white px-2 py-1">
            ✕
          </button>
        </div>

        <div className="space-y-2.5">
          <div className="text-xs font-semibold text-slate-200">Command Officer Directory</div>
          <div className="space-y-2">
            {officers.map((off, idx) => (
              <div
                key={off.appointment_id}
                className="grid grid-cols-1 md:grid-cols-12 gap-2 items-center bg-white/[0.03] p-2.5 rounded-lg border border-white/10"
              >
                <div className="md:col-span-3 text-xs font-semibold text-white">{off.appointment_id}</div>
                <input
                  value={off.name}
                  onChange={(e) => {
                    const next = [...officers];
                    next[idx] = { ...off, name: e.target.value };
                    setOfficers(next);
                  }}
                  placeholder="Officer Name & Rank"
                  className="md:col-span-4 bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-xs text-white"
                />
                <input
                  type="email"
                  value={off.email}
                  onChange={(e) => {
                    const next = [...officers];
                    next[idx] = { ...off, email: e.target.value };
                    setOfficers(next);
                  }}
                  placeholder="officer@domain.com"
                  className="md:col-span-5 bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-xs text-white font-mono"
                />
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-3 pt-3 border-t border-white/10">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs font-semibold text-slate-200">Outbound SMTP Server</div>
            <div className="flex gap-1.5 text-xs">
              <button
                type="button"
                onClick={() => applyPreset("gmail")}
                className="px-2.5 py-1 rounded-md bg-white/5 border border-white/15 text-slate-200 hover:bg-white/10"
              >
                Gmail (587)
              </button>
              <button
                type="button"
                onClick={() => applyPreset("outlook")}
                className="px-2.5 py-1 rounded-md bg-white/5 border border-white/15 text-slate-200 hover:bg-white/10"
              >
                Outlook (587)
              </button>
              <button
                type="button"
                onClick={() => applyPreset("local")}
                className="px-2.5 py-1 rounded-md bg-white/5 border border-white/15 text-slate-400 hover:text-white"
              >
                Local Offline (1025)
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
            <div className="md:col-span-2">
              <label className="block text-[11px] font-medium text-slate-400 mb-1">SMTP Host</label>
              <input
                value={smtp.host}
                onChange={(e) => setSmtp({ ...smtp, host: e.target.value })}
                placeholder="smtp.gmail.com"
                className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-white font-mono"
              />
            </div>
            <div>
              <label className="block text-[11px] font-medium text-slate-400 mb-1">Port</label>
              <input
                type="number"
                value={smtp.port}
                onChange={(e) => setSmtp({ ...smtp, port: parseInt(e.target.value || "587", 10) })}
                className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-white font-mono"
              />
            </div>
            <div className="flex items-end pb-1.5 gap-3 text-xs text-slate-300">
              <label className="flex items-center gap-1.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={smtp.use_tls}
                  onChange={(e) => setSmtp({ ...smtp, use_tls: e.target.checked, use_ssl: false })}
                />
                STARTTLS
              </label>
              <label className="flex items-center gap-1.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={smtp.use_ssl}
                  onChange={(e) => setSmtp({ ...smtp, use_ssl: e.target.checked, use_tls: false })}
                />
                SSL
              </label>
            </div>
            <div className="md:col-span-2">
              <label className="block text-[11px] font-medium text-slate-400 mb-1">SMTP Username / Sender Email</label>
              <input
                value={smtp.username}
                onChange={(e) => setSmtp({ ...smtp, username: e.target.value })}
                placeholder="youraccount@gmail.com"
                className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-white font-mono"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-[11px] font-medium text-slate-400 mb-1">
                App Password {smtp.has_password ? <span className="text-emerald-300">(Saved · leave blank to keep)</span> : ""}
              </label>
              <input
                type="password"
                value={smtp.password}
                onChange={(e) => setSmtp({ ...smtp, password: e.target.value })}
                placeholder="16-char Google App Password"
                className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-white font-mono"
              />
            </div>
            <div className="md:col-span-2">
              <label className="block text-[11px] font-medium text-slate-400 mb-1">From Address</label>
              <input
                value={smtp.from_email}
                onChange={(e) => setSmtp({ ...smtp, from_email: e.target.value })}
                placeholder="defaults to SMTP Username"
                className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-white font-mono"
              />
            </div>
            <div className="md:col-span-2 flex items-end gap-2">
              <div className="flex-1">
                <label className="block text-[11px] font-medium text-slate-400 mb-1">Test Recipient Email</label>
                <input
                  type="email"
                  value={testEmail}
                  onChange={(e) => setTestEmail(e.target.value)}
                  placeholder="verify@gmail.com"
                  className="w-full bg-black/50 border border-white/15 rounded-md px-2.5 py-1.5 text-white font-mono"
                />
              </div>
              <button
                type="button"
                onClick={handleSendTest}
                className="px-3 py-1.5 rounded-md bg-white/10 border border-white/20 text-xs font-medium text-white hover:bg-white/20 shrink-0"
              >
                Send Test
              </button>
            </div>
          </div>
        </div>

        {statusMsg && (
          <div
            className={`px-3 py-2 rounded-lg text-xs border ${
              statusMsg.ok
                ? "bg-emerald-500/15 border-emerald-400/30 text-emerald-200"
                : "bg-amber-500/15 border-amber-400/30 text-amber-200"
            }`}
          >
            {statusMsg.text}
          </div>
        )}

        <div className="flex justify-end gap-2 pt-3 border-t border-white/10">
          <button type="button" onClick={onClose} className="px-4 py-1.5 text-xs font-medium text-slate-400 hover:text-white">
            Close
          </button>
          <button type="submit" disabled={saving} className="px-4 py-1.5 rounded-lg bg-white text-slate-950 text-xs font-semibold hover:bg-slate-200 disabled:opacity-50">
            {saving ? "Saving..." : "Save Emails & SMTP Config"}
          </button>
        </div>
      </form>
    </div>
  );
}
