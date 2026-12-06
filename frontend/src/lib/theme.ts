export interface RouteTheme {
  key: string;
  image: string;
  accentHex: string;
  washTint: string;
  borderClass: string;
  textClass: string;
  badgeClass: string;
  label: string;
}

export const ROUTE_THEMES: Record<string, RouteTheme> = {
  login: {
    key: "login",
    image: "/images/backgrounds/bg-login.png?v=2",
    accentHex: "#93C5FD",
    washTint: "rgba(30, 58, 138, 0.14)",
    borderClass: "border-slate-400/40",
    textClass: "text-slate-200",
    badgeClass: "bg-slate-800/70 text-slate-200 border-white/15",
    label: "ADN Gate",
  },
  chat: {
    key: "chat",
    image: "/images/backgrounds/bg-main-agent.png?v=2",
    accentHex: "#93C5FD",
    washTint: "rgba(30, 58, 138, 0.14)",
    borderClass: "border-sky-300/40",
    textClass: "text-sky-200",
    badgeClass: "bg-slate-800/70 text-sky-200 border-sky-400/25",
    label: "Main Agent",
  },
  "loe-procurement": {
    key: "loe-procurement",
    image: "/images/backgrounds/bg-procurement.png?v=2",
    accentHex: "#6EE7B7",
    washTint: "rgba(16, 185, 129, 0.10)",
    borderClass: "border-emerald-400/35",
    textClass: "text-emerald-200",
    badgeClass: "bg-emerald-950/60 text-emerald-200 border-emerald-400/25",
    label: "LOE-01 · Procurement",
  },
  "case-detail": {
    key: "case-detail",
    image: "/images/backgrounds/bg-procurement.png?v=2",
    accentHex: "#6EE7B7",
    washTint: "rgba(16, 185, 129, 0.10)",
    borderClass: "border-emerald-400/35",
    textClass: "text-emerald-200",
    badgeClass: "bg-emerald-950/60 text-emerald-200 border-emerald-400/25",
    label: "Case File",
  },
  crossings: {
    key: "crossings",
    image: "/images/backgrounds/bg-procurement.png?v=2",
    accentHex: "#6EE7B7",
    washTint: "rgba(16, 185, 129, 0.10)",
    borderClass: "border-emerald-400/35",
    textClass: "text-emerald-200",
    badgeClass: "bg-emerald-950/60 text-emerald-200 border-emerald-400/25",
    label: "Zone 1 Crossings",
  },
  "loe-satellite": {
    key: "loe-satellite",
    image: "/images/backgrounds/bg-satellite.png?v=2",
    accentHex: "#7DD3FC",
    washTint: "rgba(56, 189, 248, 0.10)",
    borderClass: "border-sky-300/35",
    textClass: "text-sky-200",
    badgeClass: "bg-slate-800/70 text-sky-200 border-sky-400/25",
    label: "LOE-02 · Satellite",
  },
  "loe-intel": {
    key: "loe-intel",
    image: "/images/backgrounds/bg-intelligence.png?v=2",
    accentHex: "#A5B4FC",
    washTint: "rgba(99, 102, 241, 0.10)",
    borderClass: "border-indigo-300/35",
    textClass: "text-indigo-200",
    badgeClass: "bg-indigo-950/60 text-indigo-200 border-indigo-400/25",
    label: "LOE-03 · Intelligence",
  },
  "loe-equipment": {
    key: "loe-equipment",
    image: "/images/backgrounds/bg-equipment.png?v=2",
    accentHex: "#93C5FD",
    washTint: "rgba(59, 130, 246, 0.10)",
    borderClass: "border-blue-300/35",
    textClass: "text-blue-200",
    badgeClass: "bg-blue-950/60 text-blue-200 border-blue-400/25",
    label: "LOE-04 · Equipment",
  },
  "loe-decision": {
    key: "loe-decision",
    image: "/images/backgrounds/bg-decision.png?v=2",
    accentHex: "#FCD34D",
    washTint: "rgba(217, 119, 6, 0.10)",
    borderClass: "border-amber-300/35",
    textClass: "text-amber-200",
    badgeClass: "bg-amber-950/60 text-amber-200 border-amber-400/25",
    label: "LOE-05 · Decision",
  },
  dgo: {
    key: "dgo",
    image: "/images/backgrounds/bg-dgo.png?v=2",
    accentHex: "#6EE7B7",
    washTint: "rgba(16, 185, 129, 0.10)",
    borderClass: "border-emerald-400/35",
    textClass: "text-emerald-200",
    badgeClass: "bg-emerald-950/60 text-emerald-200 border-emerald-400/25",
    label: "DGO Console",
  },
  hq: {
    key: "hq",
    image: "/images/backgrounds/bg-hq.png?v=2",
    accentHex: "#FCD34D",
    washTint: "rgba(245, 158, 11, 0.12)",
    borderClass: "border-amber-300/35",
    textClass: "text-amber-200",
    badgeClass: "bg-amber-950/60 text-amber-200 border-amber-400/25",
    label: "Global Command",
  },
};

export function getRouteTheme(viewId: string): RouteTheme {
  return ROUTE_THEMES[viewId] || ROUTE_THEMES.chat;
}

export const UNIQUE_BG_IMAGES: string[] = Array.from(
  new Set(Object.values(ROUTE_THEMES).map((t) => t.image))
);
