"use client";

import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";
import {
  ApprovalNotification,
  C2User,
  CaseDetail,
  CaseSummary,
  ChatAction,
  ChatMessage,
  ChatSession,
  CrossingsData,
  DashboardData,
  DgoInterbranchReq,
  DgoRuleItem,
  HealthStatus,
  HqOverviewData,
  RoleKey,
  RouteCatalog,
} from "@/lib/types";

interface ToastState {
  title: string;
  subtitle: string;
  tone: "emerald" | "amber" | "crimson";
}

interface C2ContextValue {
  token: string | null;
  user: C2User | null;
  health: HealthStatus | null;
  activeView: string;
  activeCaseId: string;
  activeCase: CaseDetail | null;
  leftSidebarOpen: boolean;
  setLeftSidebarOpen: (open: boolean) => void;
  chatDockOpen: boolean;
  dashboard: DashboardData | null;
  cases: CaseSummary[];
  dgoRequests: DgoInterbranchReq[];
  dgoRules: DgoRuleItem[];
  hqOverview: HqOverviewData | null;
  crossings: CrossingsData | null;
  messages: ChatMessage[];
  chatSessions: ChatSession[];
  activeSessionId: string;
  notifications: ApprovalNotification[];
  unreadNotifCount: number;
  markNotificationsRead: () => void;
  routeCatalog: RouteCatalog | null;
  chatLoading: boolean;
  toast: ToastState | null;
  login: (username: string, password: string) => Promise<void>;
  demoSwitch: (role: RoleKey) => Promise<void>;
  logout: () => void;
  navigate: (viewId: string) => void;
  openCase: (caseId: string) => Promise<void>;
  setChatDockOpen: (open: boolean) => void;
  sendMessage: (text: string) => Promise<void>;
  startNewChat: () => Promise<void>;
  selectChatSession: (sessionId: string) => Promise<void>;
  deleteChatSession: (sessionId: string) => Promise<void>;
  runChatAction: (action: ChatAction) => Promise<void>;
  addCaseNote: (caseId: string, text: string, draftOnly?: boolean) => Promise<void>;
  createCase: (
    item: string,
    qty: number,
    estValue: number,
    route?: string,
    classification?: string,
    routeCode?: string,
    addons?: string[],
    routeFields?: Record<string, string>
  ) => Promise<void>;
  updateCaseDetails: (
    caseId: string,
    patch: { item?: string; qty?: number; est_value?: number; route?: string; route_code?: string; addons?: string[]; route_fields?: Record<string, string>; classification?: string }
  ) => Promise<void>;
  addBid: (caseId: string, vendorName: string, price: number, compliant: boolean, reason: string) => Promise<void>;
  signCaseGate: (caseId: string, remark?: string, stageInputs?: Record<string, string>) => Promise<void>;
  raiseCaseQuery: (caseId: string, question: string) => Promise<void>;
  generateFolioPdf: (caseId: string, docType: string, stageInputs?: Record<string, string>) => Promise<void>;
  sendApprovalEmail: (
    caseId: string,
    opts?: { target_appointment?: string; recipient_email?: string; recipient_name?: string; save_as_default?: boolean }
  ) => Promise<{ approve_url: string; smtp_status: string; smtp_detail?: string; recipient_email?: string; target_appointment?: string } | null>;
  verifyChain: () => Promise<{ status: string; notes_checked: number; logs_checked: number; broken: unknown[] }>;
  decideDgoRequest: (reqId: string, decision: "APPROVED" | "DENIED") => Promise<void>;
  updateDgoRule: (ruleId: string, plainText: string, effect: string, enabled: boolean) => Promise<void>;
  breakGlassAccess: (branchId: string, justification: string) => Promise<{ cases: { case_id: string; item: string; state: string; est_value: number }[] }>;
  refreshAll: () => Promise<void>;
  showToast: (title: string, subtitle: string, tone?: "emerald" | "amber" | "crimson") => void;
  getContextLabel: () => string;
}

const C2Context = createContext<C2ContextValue | null>(null);

export function C2Provider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<C2User | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [activeView, setActiveView] = useState<string>("chat");
  const [activeCaseId, setActiveCaseId] = useState<string>("PR-0412");
  const [activeCase, setActiveCase] = useState<CaseDetail | null>(null);
  const [leftSidebarOpen, setLeftSidebarOpen] = useState<boolean>(true);
  const [chatDockOpen, setChatDockOpen] = useState<boolean>(false);

  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [dgoRequests, setDgoRequests] = useState<DgoInterbranchReq[]>([]);
  const [dgoRules, setDgoRules] = useState<DgoRuleItem[]>([]);
  const [hqOverview, setHqOverview] = useState<HqOverviewData | null>(null);
  const [crossings, setCrossings] = useState<CrossingsData | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [chatSessions, setChatSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string>("default");
  const [notifications, setNotifications] = useState<ApprovalNotification[]>([]);
  const [unreadNotifCount, setUnreadNotifCount] = useState<number>(0);
  const lastSeenNotifSeqRef = useRef<number | null>(null);
  const [routeCatalog, setRouteCatalog] = useState<RouteCatalog | null>(null);
  const [chatLoading, setChatLoading] = useState<boolean>(false);
  const [toast, setToast] = useState<ToastState | null>(null);

  const showToast = useCallback((title: string, subtitle: string, tone: "emerald" | "amber" | "crimson" = "emerald") => {
    setToast({ title, subtitle, tone });
    setTimeout(() => setToast(null), 4500);
  }, []);

  const getContextLabel = useCallback(() => {
    if (activeView === "chat") return "MAIN AGENT";
    if (activeView === "loe-procurement") return "LOE-01 · PROCUREMENT";
    if (activeView === "case-detail") return `CASE · ${activeCaseId}`;
    if (activeView === "crossings") return "ZONE 1 CROSSINGS";
    if (activeView === "dgo") return "DGO CONSOLE";
    if (activeView === "hq") return "GLOBAL COMMAND HQ";
    return activeView.toUpperCase();
  }, [activeView, activeCaseId]);

  const loadWorkspaceData = useCallback(async (tok: string, usr: C2User, caseIdToLoad = "PR-0412", sessionIdToLoad = "default") => {
    try {
      const [hRes, dashRes, casesRes, chatRes, sessRes, crossRes, notifRes, routesRes] = await Promise.all([
        apiFetch<HealthStatus>("/api/health"),
        apiFetch<DashboardData>("/api/dashboard", {}, tok),
        apiFetch<{ cases: CaseSummary[] }>("/api/cases", {}, tok),
        apiFetch<{ messages: ChatMessage[] }>(`/api/chat?session_id=${encodeURIComponent(sessionIdToLoad)}`, {}, tok),
        apiFetch<{ sessions: ChatSession[] }>("/api/chat/sessions", {}, tok),
        apiFetch<CrossingsData>("/api/crossings", {}, tok),
        apiFetch<{ notifications: ApprovalNotification[] }>("/api/notifications", {}, tok),
        apiFetch<RouteCatalog>("/api/routes"),
      ]);
      setHealth(hRes);
      setDashboard(dashRes);
      setCases(casesRes.cases);
      setMessages(chatRes.messages);
      setChatSessions(sessRes.sessions);
      setCrossings(crossRes);
      setRouteCatalog(routesRes);

      const list = notifRes.notifications || [];
      setNotifications(list);
      const topSeq = list.length > 0 ? list[0].seq : 0;
      if (lastSeenNotifSeqRef.current === null) {
        lastSeenNotifSeqRef.current = topSeq;
      } else if (topSeq > lastSeenNotifSeqRef.current) {
        const fresh = list.filter((n) => n.seq > (lastSeenNotifSeqRef.current ?? 0));
        lastSeenNotifSeqRef.current = topSeq;
        setUnreadNotifCount((prev) => prev + fresh.length);
        if (fresh[0]) {
          showToast(fresh[0].title, fresh[0].detail, "emerald");
        }
      }

      try {
        const cRes = await apiFetch<{ case: CaseDetail }>(`/api/cases/${caseIdToLoad}`, {}, tok);
        setActiveCase(cRes.case);
      } catch {
        setActiveCase(null);
      }

      if (usr.role === "DGO" || usr.role === "HQ") {
        const [aprRes, rulesRes] = await Promise.all([
          apiFetch<{ requests: DgoInterbranchReq[] }>("/api/dgo/approvals", {}, tok),
          apiFetch<{ rules: DgoRuleItem[] }>("/api/dgo/rules", {}, tok),
        ]);
        setDgoRequests(aprRes.requests);
        setDgoRules(rulesRes.rules);
      } else {
        setDgoRequests([]);
        setDgoRules([]);
      }

      if (usr.role === "HQ") {
        const hqRes = await apiFetch<HqOverviewData>("/api/hq/overview", {}, tok);
        setHqOverview(hqRes);
      } else {
        setHqOverview(null);
      }
    } catch (e) {
      console.error("Workspace load error:", e);
    }
  }, [showToast]);

  const markNotificationsRead = useCallback(() => {
    setUnreadNotifCount(0);
  }, []);

  useEffect(() => {
    if (!token || !user) return;
    const id = setInterval(async () => {
      try {
        const notifRes = await apiFetch<{ notifications: ApprovalNotification[] }>("/api/notifications", {}, token);
        const list = notifRes.notifications || [];
        setNotifications(list);
        const topSeq = list.length > 0 ? list[0].seq : 0;
        if (lastSeenNotifSeqRef.current !== null && topSeq > lastSeenNotifSeqRef.current) {
          const fresh = list.filter((n) => n.seq > (lastSeenNotifSeqRef.current ?? 0));
          lastSeenNotifSeqRef.current = topSeq;
          setUnreadNotifCount((prev) => prev + fresh.length);
          if (fresh[0]) showToast(fresh[0].title, fresh[0].detail, "emerald");
          loadWorkspaceData(token, user, activeCaseId, activeSessionId);
        }
      } catch {
        // ignore transient poll errors
      }
    }, 8000);
    return () => clearInterval(id);
  }, [token, user, activeCaseId, activeSessionId, loadWorkspaceData, showToast]);

  useEffect(() => {
    apiFetch<HealthStatus>("/api/health").then(setHealth).catch(() => null);
    const saved = typeof window !== "undefined" ? localStorage.getItem("adn_c2_token") : null;
    if (saved) {
      apiFetch<{ user: C2User }>("/api/auth/me", {}, saved)
        .then((res) => {
          setToken(saved);
          setUser(res.user);
          loadWorkspaceData(saved, res.user);
        })
        .catch(() => localStorage.removeItem("adn_c2_token"));
    }
  }, [loadWorkspaceData]);

  const login = async (username: string, password: string) => {
    const res = await apiFetch<{ access_token: string; user: C2User }>("/api/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    localStorage.setItem("adn_c2_token", res.access_token);
    setToken(res.access_token);
    setUser(res.user);
    setActiveView("chat");
    await loadWorkspaceData(res.access_token, res.user);
    showToast("Authenticated on ADN", `${res.user.name} (${res.user.appointment})`, "emerald");
  };

  const demoSwitch = async (role: RoleKey) => {
    const res = await apiFetch<{ access_token: string; user: C2User }>("/api/auth/demo-switch", {
      method: "POST",
      body: JSON.stringify({ role }),
    });
    localStorage.setItem("adn_c2_token", res.access_token);
    setToken(res.access_token);
    setUser(res.user);
    if (activeView === "dgo" && role === "USER") setActiveView("chat");
    if (activeView === "hq" && role !== "HQ") setActiveView("chat");
    await loadWorkspaceData(res.access_token, res.user, activeCaseId);
    showToast(`Role Switched: ${res.user.role}`, `${res.user.name} · ${res.user.appointment}`, "emerald");
  };

  const logout = () => {
    localStorage.removeItem("adn_c2_token");
    setToken(null);
    setUser(null);
    setActiveView("chat");
  };

  const navigate = (viewId: string) => {
    if (viewId === "dgo" && user?.role === "USER") {
      showToast("3-Check Gate Blocked", "DGO Console requires DGO or HQ tier.", "crimson");
      return;
    }
    if (viewId === "hq" && user?.role !== "HQ") {
      showToast("3-Check Gate Blocked", "Global Command requires HQ tier.", "crimson");
      return;
    }
    setActiveView(viewId);
    // When opening any dedicated agent/governance view, collapse sidebars by default for clean focus
    if (viewId !== "chat") {
      setLeftSidebarOpen(false);
      setChatDockOpen(false);
    } else {
      setLeftSidebarOpen(true);
    }
  };

  const openCase = async (caseId: string) => {
    setActiveCaseId(caseId);
    setActiveView("case-detail");
    setLeftSidebarOpen(false);
    setChatDockOpen(false);
    if (token) {
      try {
        const res = await apiFetch<{ case: CaseDetail }>(`/api/cases/${caseId}`, {}, token);
        setActiveCase(res.case);
      } catch (e: unknown) {
        showToast("Access Denied", e instanceof Error ? e.message : "Cannot open case", "crimson");
      }
    }
  };

  const refreshAll = async (sessionOverride?: string) => {
    if (token && user) {
      await loadWorkspaceData(token, user, activeCaseId, sessionOverride ?? activeSessionId);
    }
  };

  const selectChatSession = async (sessionId: string) => {
    if (!token) return;
    setActiveSessionId(sessionId);
    try {
      const res = await apiFetch<{ messages: ChatMessage[] }>(`/api/chat?session_id=${encodeURIComponent(sessionId)}`, {}, token);
      setMessages(res.messages);
    } catch (e: unknown) {
      showToast("Chat Load Error", e instanceof Error ? e.message : "Failed", "crimson");
    }
  };

  const startNewChat = async () => {
    if (!token || chatLoading) return;
    try {
      const res = await apiFetch<{ session: ChatSession; messages: ChatMessage[] }>("/api/chat/sessions", { method: "POST" }, token);
      setActiveSessionId(res.session.session_id);
      setMessages(res.messages);
      setChatSessions((prev) => [res.session, ...prev]);
    } catch (e: unknown) {
      showToast("New Chat Error", e instanceof Error ? e.message : "Failed", "crimson");
    }
  };

  const deleteChatSession = async (sessionId: string) => {
    if (!token || chatLoading) return;
    try {
      const res = await apiFetch<{ sessions: ChatSession[] }>(`/api/chat/sessions/${encodeURIComponent(sessionId)}`, { method: "DELETE" }, token);
      setChatSessions(res.sessions);
      if (sessionId === activeSessionId) {
        const nextSid = res.sessions[0]?.session_id || "default";
        await selectChatSession(nextSid);
      }
    } catch (e: unknown) {
      showToast("Delete Chat Error", e instanceof Error ? e.message : "Failed", "crimson");
    }
  };

  const sendMessage = async (text: string) => {
    if (!token || !text.trim() || chatLoading) return;
    setChatLoading(true);
    try {
      const res = await apiFetch<{ user_message: ChatMessage; agent_message: ChatMessage }>(
        "/api/assistant/ask",
        {
          method: "POST",
          body: JSON.stringify({
            question: text.trim(),
            context: getContextLabel(),
            case_id: activeView === "case-detail" ? activeCaseId : null,
            session_id: activeSessionId,
          }),
        },
        token
      );
      setMessages((prev) => [...prev, res.user_message, res.agent_message]);
      await refreshAll(activeSessionId);
    } catch (e: unknown) {
      showToast("Assistant Error", e instanceof Error ? e.message : "Failed", "crimson");
    } finally {
      setChatLoading(false);
    }
  };

  const runChatAction = async (act: ChatAction) => {
    if (act.action === "open_case") await openCase(act.target);
    else if (act.action === "nav") navigate(act.target);
  };

  const addCaseNote = async (caseId: string, text: string, draftOnly = false) => {
    if (!token) return;
    const res = await apiFetch<{ case?: CaseDetail; saved_draft?: boolean }>(`/api/cases/${caseId}/notes`, {
      method: "POST",
      body: JSON.stringify({ text, draft_only: draftOnly }),
    }, token);
    if (res.case) setActiveCase(res.case);
    await refreshAll();
    showToast(draftOnly ? "Private Draft Saved" : "Hash-Chained Note Appended", `Recorded on ${caseId}`, "emerald");
  };

  const createCase = async (
    item: string,
    qty: number,
    estValue: number,
    route = "REVENUE ROUTE · DPM 2025",
    classification = "RESTRICTED",
    routeCode?: string,
    addons: string[] = [],
    routeFields: Record<string, string> = {}
  ) => {
    if (!token) return;
    const res = await apiFetch<{ case: CaseDetail }>("/api/cases", {
      method: "POST",
      body: JSON.stringify({
        item,
        qty,
        est_value: estValue,
        route,
        classification,
        route_code: routeCode,
        addons,
        route_fields: routeFields,
      }),
    }, token);
    setActiveCase(res.case);
    setActiveCaseId(res.case.case_id);
    setActiveView("case-detail");
    await refreshAll();
    showToast("Custom Case Created", `${res.case.case_id} opened at Stage 01 SoC with route-locked Folio 1 PDF.`, "emerald");
  };

  const updateCaseDetails = async (
    caseId: string,
    patch: { item?: string; qty?: number; est_value?: number; route?: string; route_code?: string; addons?: string[]; route_fields?: Record<string, string>; classification?: string }
  ) => {
    if (!token) return;
    const res = await apiFetch<{ case: CaseDetail; changes: string[] }>(`/api/cases/${caseId}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }, token);
    setActiveCase(res.case);
    await refreshAll();
    showToast("Case Updated", `${caseId}: ${res.changes.join(" · ") || "Route fields saved"}`, "emerald");
  };

  const addBid = async (caseId: string, vendorName: string, price: number, compliant: boolean, reason: string) => {
    if (!token) return;
    const res = await apiFetch<{ case: CaseDetail }>(`/api/cases/${caseId}/bids`, {
      method: "POST",
      body: JSON.stringify({ vendor_name: vendorName, price, compliant, reason }),
    }, token);
    setActiveCase(res.case);
    await refreshAll();
    showToast("Encrypted Bid Logged", `${vendorName} price sealed with Fernet key.`, "emerald");
  };

  const signCaseGate = async (caseId: string, remark = "", stageInputs: Record<string, string> = {}) => {
    if (!token) return;
    try {
      const res = await apiFetch<{ case: CaseDetail }>(`/api/cases/${caseId}/sign`, {
        method: "POST",
        body: JSON.stringify({ remark, stage_inputs: stageInputs }),
      }, token);
      setActiveCase(res.case);
      await refreshAll();
      showToast("Approval Done · " + caseId, `${res.case.item} approved → ${res.case.pipeline_stage} (${res.case.state})`, "emerald");
    } catch (e: unknown) {
      showToast("Cannot Advance Stage", e instanceof Error ? e.message : "Prerequisite missing", "crimson");
    }
  };

  const raiseCaseQuery = async (caseId: string, question: string) => {
    if (!token) return;
    const res = await apiFetch<{ case: CaseDetail }>(`/api/cases/${caseId}/query`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }, token);
    setActiveCase(res.case);
    await refreshAll();
    showToast("Query Raised", `${caseId} moved to OBSERVATION · returned to Dir Proc`, "amber");
  };

  const generateFolioPdf = async (caseId: string, docType: string, stageInputs: Record<string, string> = {}) => {
    if (!token) return;
    await apiFetch(`/api/cases/${caseId}/folios/generate`, {
      method: "POST",
      body: JSON.stringify({ doc_type: docType, stage_inputs: stageInputs }),
    }, token);
    await refreshAll();
    showToast("PDF Folio Generated", `Saved ${docType} PDF with SHA-256 hash.`, "emerald");
  };

  const sendApprovalEmail = async (
    caseId: string,
    opts?: { target_appointment?: string; recipient_email?: string; recipient_name?: string; save_as_default?: boolean }
  ) => {
    if (!token) return null;
    const res = await apiFetch<{
      approve_url: string;
      smtp_status: string;
      smtp_detail?: string;
      recipient_email?: string;
      target_appointment?: string;
    }>(
      `/api/cases/${caseId}/send-approval-email`,
      {
        method: "POST",
        body: JSON.stringify(opts || {}),
      },
      token
    );
    await refreshAll();
    const sentReal = res.smtp_status === "SENT_SMTP";
    showToast(
      sentReal ? `Email Sent to ${res.recipient_email}` : "Approval Email Dispatched (Mail Inbox)",
      res.smtp_detail || `Status: ${res.smtp_status}`,
      sentReal ? "emerald" : "amber"
    );
    return res;
  };

  const verifyChain = async () => {
    const res = await apiFetch<{ status: string; notes_checked: number; logs_checked: number; broken: unknown[] }>("/api/verify-chain");
    showToast(
      res.status === "VALID" ? "Hash Chain Verified: VALID" : "TAMPER DETECTED",
      `${res.notes_checked} notes & ${res.logs_checked} logs checked.`,
      res.status === "VALID" ? "emerald" : "crimson"
    );
    return res;
  };

  const decideDgoRequest = async (reqId: string, decision: "APPROVED" | "DENIED") => {
    if (!token) return;
    const res = await apiFetch<{ request: { status: string; reason: string } }>(`/api/dgo/approvals/${reqId}`, {
      method: "POST",
      body: JSON.stringify({ decision }),
    }, token);
    await refreshAll();
    showToast(`Request ${res.request.status}`, res.request.reason, res.request.status === "BLOCKED" ? "crimson" : "emerald");
  };

  const updateDgoRule = async (ruleId: string, plainText: string, effect: string, enabled: boolean) => {
    if (!token) return;
    await apiFetch(`/api/dgo/rules/${ruleId}`, {
      method: "PUT",
      body: JSON.stringify({ plain_text: plainText, effect, enabled }),
    }, token);
    await refreshAll();
    showToast(`DGO Rule ${ruleId} Updated`, `Effect: ${effect}`, "emerald");
  };

  const breakGlassAccess = async (branchId: string, justification: string) => {
    if (!token) return { cases: [] };
    const res = await apiFetch<{ cases: { case_id: string; item: string; state: string; est_value: number }[] }>("/api/hq/break-glass", {
      method: "POST",
      body: JSON.stringify({ branch_id: branchId, justification }),
    }, token);
    await refreshAll();
    showToast("Break-Glass Access Logged", `DGO notified · logged in both audit chains.`, "amber");
    return res;
  };

  return (
    <C2Context.Provider
      value={{
        token, user, health, activeView, activeCaseId, activeCase, leftSidebarOpen, setLeftSidebarOpen, chatDockOpen,
        dashboard, cases, dgoRequests, dgoRules, hqOverview, crossings,
        messages, chatSessions, activeSessionId, notifications, unreadNotifCount, markNotificationsRead, routeCatalog, chatLoading, toast,
        login, demoSwitch, logout, navigate, openCase, setChatDockOpen,
        sendMessage, startNewChat, selectChatSession, deleteChatSession, runChatAction, addCaseNote, createCase, updateCaseDetails, addBid, signCaseGate, raiseCaseQuery,
        generateFolioPdf, sendApprovalEmail, verifyChain, decideDgoRequest,
        updateDgoRule, breakGlassAccess, refreshAll, showToast, getContextLabel,
      }}
    >
      {children}
    </C2Context.Provider>
  );
}

export function useC2() {
  const ctx = useContext(C2Context);
  if (!ctx) throw new Error("useC2 must be used inside C2Provider");
  return ctx;
}
