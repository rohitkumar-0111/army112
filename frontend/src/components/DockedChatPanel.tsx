"use client";

import React, { useState } from "react";
import { useC2 } from "@/context/C2Context";

export default function DockedChatPanel() {
  const {
    user,
    messages,
    chatLoading,
    sendMessage,
    runChatAction,
    setChatDockOpen,
    getContextLabel,
    activeView,
    activeCase,
  } = useC2();
  const [input, setInput] = useState("");
  const ctxLabel = getContextLabel();

  const quickChips =
    activeView === "case-detail" && activeCase
      ? [
          {
            label: "Check DPM rule",
            prompt: `Check applicable DPM 2025 chapter and rules for ${activeCase.case_id}`,
          },
          {
            label: "Pending gate summary",
            prompt: `Summarize the pending gate and required documents for ${activeCase.case_id}`,
          },
          {
            label: "Draft minute note",
            prompt: `Draft an official minute note for ${activeCase.case_id}`,
          },
        ]
      : [
          { label: "List stalled cases", prompt: "List all stalled cases across stages" },
          { label: "Budget status", prompt: "Show available procurement budget and committed balance" },
        ];

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    const txt = input;
    setInput("");
    await sendMessage(txt);
  };

  return (
    <aside className="w-80 xl:w-96 shrink-0 border-l border-white/10 flex flex-col bg-[#06090B]/85 backdrop-blur-md z-20">
      <div className="px-4 py-3 border-b border-white/10 flex items-center justify-between">
        <div>
          <div className="text-xs font-semibold text-white">Main Agent</div>
          <div className="text-[11px] text-slate-400">Context: {ctxLabel}</div>
        </div>
        <button
          type="button"
          onClick={() => setChatDockOpen(false)}
          className="text-xs text-slate-400 hover:text-white px-2 py-1 rounded hover:bg-white/10"
        >
          Close
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`text-xs leading-relaxed p-3 rounded-lg border ${
              m.sender === "user"
                ? "bg-white/10 border-white/15 text-white ml-6"
                : "bg-black/40 border-white/10 text-slate-200 mr-2"
            }`}
          >
            <div className="flex items-center justify-between text-[11px] mb-1">
              <span className="font-medium text-slate-300">
                {m.sender === "user" ? user?.name : m.routedTo}
              </span>
              <span className="text-slate-500">{m.time}</span>
            </div>
            <div className="whitespace-pre-wrap">{m.content}</div>
            {m.actions && m.actions.length > 0 && (
              <div className="flex flex-wrap gap-1.5 mt-2 pt-2 border-t border-white/10">
                {m.actions.map((a, idx) => (
                  <button
                    type="button"
                    key={idx}
                    onClick={() => runChatAction(a)}
                    className="px-2.5 py-1 rounded border border-white/20 bg-white/10 text-[11px] text-white hover:bg-white/20 transition"
                  >
                    {a.label} →
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
        {chatLoading && (
          <div className="text-xs text-slate-400 animate-pulse px-1">
            Querying agent &amp; DPM manuals…
          </div>
        )}
      </div>

      <div className="px-4 py-3 border-t border-white/10 space-y-2 bg-black/30">
        <div className="flex flex-wrap gap-1.5">
          {quickChips.map((chip) => (
            <button
              type="button"
              key={chip.label}
              disabled={chatLoading}
              onClick={() => sendMessage(chip.prompt)}
              className="px-2.5 py-1 rounded border border-white/10 bg-white/5 text-[11px] text-slate-300 hover:text-white hover:border-white/25 transition disabled:opacity-40"
            >
              {chip.label}
            </button>
          ))}
        </div>

        <form onSubmit={handleSend} className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask in this context..."
            className="flex-1 bg-black/50 border border-white/15 rounded-lg px-3 py-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-white/40"
          />
          <button
            type="submit"
            disabled={chatLoading}
            className="px-3.5 py-2 rounded-lg bg-white/15 border border-white/20 text-white text-xs font-medium hover:bg-white/25 disabled:opacity-40 transition"
          >
            Send
          </button>
        </form>
      </div>
    </aside>
  );
}
