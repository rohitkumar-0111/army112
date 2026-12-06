"use client";

import React from "react";
import { useC2 } from "@/context/C2Context";
import CaseDetailView from "./CaseDetailView";
import DgoConsoleView from "./DgoConsoleView";
import DockedChatPanel from "./DockedChatPanel";
import GlobalCommandView from "./GlobalCommandView";
import LoginScreen from "./LoginScreen";
import MainAgentHome from "./MainAgentHome";
import PageBackground from "./PageBackground";
import ProcurementView from "./ProcurementView";
import Sidebar from "./Sidebar";
import StandbyLoeView from "./StandbyLoeView";
import TopBar from "./TopBar";
import Zone1CrossingsView from "./Zone1CrossingsView";

export default function C2Workspace() {
  const { user, activeView, toast, chatDockOpen } = useC2();

  const renderMain = () => {
    switch (activeView) {
      case "chat":
        return <MainAgentHome />;
      case "loe-procurement":
        return <ProcurementView />;
      case "loe-satellite":
      case "loe-intel":
      case "loe-equipment":
      case "loe-decision":
        return <StandbyLoeView loeId={activeView} />;
      case "case-detail":
        return <CaseDetailView />;
      case "crossings":
        return <Zone1CrossingsView />;
      case "dgo":
        return <DgoConsoleView />;
      case "hq":
        return <GlobalCommandView />;
      default:
        return <MainAgentHome />;
    }
  };

  return (
    <>
      <PageBackground viewKey={user ? activeView : "login"} />
      {!user ? (
        <LoginScreen />
      ) : (
        <div className="relative h-screen flex flex-col overflow-hidden text-slate-100">
          <TopBar />
          <div className="flex-1 flex min-h-0 overflow-hidden">
            <Sidebar />
            <main className="flex-1 flex min-w-0 min-h-0 overflow-hidden">{renderMain()}</main>
            {activeView !== "chat" && chatDockOpen && <DockedChatPanel />}
          </div>
        </div>
      )}

      {toast && (
        <div
          className={`fixed bottom-5 right-5 z-50 w-96 rounded-xl bg-[#0B1117]/95 backdrop-blur-xl shadow-2xl border p-4 ${
            toast.tone === "crimson"
              ? "border-red-400/40"
              : toast.tone === "amber"
              ? "border-amber-400/40"
              : "border-emerald-400/40"
          }`}
        >
          <div className="flex items-center justify-between text-xs mb-1">
            <span
              className={`font-semibold ${
                toast.tone === "crimson"
                  ? "text-red-300"
                  : toast.tone === "amber"
                  ? "text-amber-300"
                  : "text-emerald-300"
              }`}
            >
              {toast.title}
            </span>
          </div>
          <div className="text-xs text-slate-300 leading-relaxed">{toast.subtitle}</div>
        </div>
      )}
    </>
  );
}
