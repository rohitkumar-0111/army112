"use client";

import React, { useState } from "react";
import { useC2 } from "@/context/C2Context";

const QUICK_PROMPTS = [
  "Start a new procurement for 200 thermal scopes, est 2.4 Cr",
  "Check DPM 2025 Para 4.18 & single-tender rules",
  "What is the EMD percentage in DPM 2025?",
  "Explain Inter-Branch Rule IB-04",
];

export default function MainAgentHome() {
  const {
    user,
    messages,
    chatSessions,
    activeSessionId,
    chatLoading,
    sendMessage,
    startNewChat,
    selectChatSession,
    deleteChatSession,
    runChatAction,
  } = useC2();
  const [input, setInput] = useState("");
  const [sessionsOpen, setSessionsOpen] = useState(true);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const txt = input;
    setInput("");
    await sendMessage(txt);
  };

  return (
    <div className="flex-1 flex min-w-0 min-h-0 overflow-hidden">
      <div className="flex-1 flex flex-col max-w-4xl mx-auto w-full min-w-0 px-6 py-6">
        <div className="pb-4 border-b border-white/10 flex items-center justify-between gap-4">
          <div>
            <div className="text-xs font-medium text-sky-300 mb-0.5">
              Main Orchestrator · {user?.branchShort}
            </div>
            <h1 className="text-xl font-semibold text-white">
              Command &amp; Procurement Assistant
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setSessionsOpen((v) => !v)}
              className="text-xs px-3 py-1.5 rounded-lg border border-white/15 bg-white/5 text-slate-200 hover:bg-white/10 transition"
            >
              {sessionsOpen ? "Hide History" : `History (${chatSessions.length})`}
            </button>
            <button
              type="button"
              onClick={() => startNewChat()}
              disabled={chatLoading}
              className="text-xs font-medium px-3.5 py-1.5 rounded-lg bg-white text-slate-950 hover:bg-slate-200 transition whitespace-nowrap"
            >
              + New Chat
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto py-5 space-y-4">
          {messages.map((m) => (
            <div
              key={m.id}
              className={`rounded-xl p-4 border backdrop-blur-md ${
                m.sender === "user"
                  ? "bg-white/10 border-white/20 ml-8 text-white"
                  : "bg-[#0B1117]/80 border-white/10 mr-4 text-slate-200"
              }`}
            >
              <div className="flex items-center justify-between text-xs mb-1.5">
                <span
                  className={`font-semibold ${
                    m.sender === "user" ? "text-white" : "text-sky-300"
                  }`}
                >
                  {m.sender === "user" ? `${user?.name} (${user?.role})` : m.routedTo}
                </span>
                <span className="text-slate-400">{m.time}</span>
              </div>
              <div className="text-sm leading-relaxed whitespace-pre-wrap">{m.content}</div>
              {m.actions && m.actions.length > 0 && (
                <div className="flex flex-wrap gap-2 mt-3">
                  {m.actions.map((a, idx) => (
                    <button
                      key={idx}
                      onClick={() => runChatAction(a)}
                      className="text-xs font-medium px-3 py-1.5 rounded-lg bg-white/10 border border-white/20 text-white hover:bg-white/20 transition"
                    >
                      {a.label} →
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
          {chatLoading && (
            <div className="p-3 rounded-lg bg-sky-500/10 border border-sky-400/25 text-xs text-sky-200">
              Main Agent classifying request &amp; querying DPM 2025 manuals…
            </div>
          )}
        </div>

        <div className="pt-4 border-t border-white/10 space-y-3">
          <div className="flex flex-wrap gap-2">
            {QUICK_PROMPTS.map((q) => (
              <button
                key={q}
                onClick={() => sendMessage(q)}
                className="text-xs px-3 py-1.5 rounded-lg bg-white/5 border border-white/10 text-slate-300 hover:text-white hover:bg-white/10 transition"
              >
                {q}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="flex gap-2.5">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a DPM 2025 question or describe a new procurement (e.g., 200 thermal scopes, est 2.4 Cr)..."
              className="flex-1 bg-[#0B1117]/80 border border-white/15 rounded-xl px-4 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-white/40 backdrop-blur-md"
            />
            <button
              type="submit"
              disabled={chatLoading}
              className="px-5 py-2.5 rounded-xl bg-white text-slate-950 text-sm font-semibold hover:bg-slate-200 transition disabled:opacity-50"
            >
              Send →
            </button>
          </form>
        </div>
      </div>

      {sessionsOpen && (
        <aside className="w-72 shrink-0 border-l border-white/10 bg-[#06090B]/70 backdrop-blur-md flex flex-col min-h-0">
          <div className="px-4 py-4 border-b border-white/10 flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold text-white">Saved Conversations</div>
              <div className="text-[11px] text-slate-400">
                {chatSessions.length} session{chatSessions.length === 1 ? "" : "s"}
              </div>
            </div>
            <button
              type="button"
              onClick={() => startNewChat()}
              disabled={chatLoading}
              className="text-xs font-medium px-2.5 py-1 rounded-md bg-white/10 text-white hover:bg-white/20 transition"
            >
              + New
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-2">
            {chatSessions.map((s) => {
              const isActive = s.session_id === activeSessionId;
              return (
                <div
                  key={s.session_id}
                  onClick={() => selectChatSession(s.session_id)}
                  className={`group cursor-pointer rounded-xl p-3 border transition ${
                    isActive
                      ? "bg-white/10 border-white/25"
                      : "bg-white/[0.03] border-white/10 hover:bg-white/[0.07]"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="text-xs font-semibold text-white truncate">{s.title}</div>
                    <button
                      type="button"
                      title="Delete Chat"
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteChatSession(s.session_id);
                      }}
                      className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-red-300 text-xs px-1 transition"
                    >
                      ✕
                    </button>
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1 line-clamp-2 leading-snug">
                    {s.preview}
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-slate-500 mt-2">
                    <span>{s.message_count} messages</span>
                    <span>{s.time}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </aside>
      )}
    </div>
  );
}
