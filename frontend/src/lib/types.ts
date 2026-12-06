export type RoleKey = "USER" | "DGO" | "HQ";

export interface C2User {
  id: string;
  username: string;
  role: RoleKey;
  label: string;
  name: string;
  email?: string;
  appointment: string;
  branch_id: string;
  branch: string;
  branchShort: string;
  clearance: string;
  serviceId: string;
  accent: string;
}

export interface HealthStatus {
  status: string;
  network: string;
  offline_verified: boolean;
  agent: string;
  ollama_online: boolean;
  ollama_models: string[];
}

export interface DashboardData {
  total_cases: number;
  stalled_count: number;
  stalled_cases: { case_id: string; item: string; stage: string; days: number; norm: number; holder: string }[];
  stages: { stage: string; count: number; norm_days: number }[];
  budget: {
    code_head: string;
    allotment: number;
    spent: number;
    committed: number;
    free: number;
    spent_pct: number;
    committed_pct: number;
    free_pct: number;
  };
  insights: {
    pbg_expiring: { case_id: string; days_left: number } | null;
    draft_ready: { case_id: string; title: string } | null;
  };
  focus_case: {
    case_id: string;
    item: string;
    state: string;
    price_key_released: boolean;
    mini_cst: { vendor: string; result: string; reason: string; price: string }[];
  } | null;
  latest_logs: { seq: number; time: string; actor_type: string; appointment: string; action: string; object: string; result: string }[];
}

export interface CaseSummary {
  case_id: string;
  item: string;
  qty: number;
  est_value: number;
  state: string;
  pipeline_stage: string;
  holder: string;
  branch_id: string;
  price_key_released: boolean;
}

export interface DynamicRouteField {
  key: string;
  label: string;
  placeholder: string;
  default: string;
}

export interface RouteTemplate {
  code: string;
  label: string;
  group: string;
  primary_format: string;
  sanction_forms: string;
  tender_forms: string;
  contract_forms: string;
  requires_bids: boolean;
  max_limit_inr: number | null;
  clauses: string[];
  dynamic_fields: DynamicRouteField[];
}

export interface AddonTemplate {
  code: string;
  label: string;
  forms: string[];
  clauses: string[];
}

export interface BackbonePart {
  part: string;
  details: string;
}

export interface RouteCatalog {
  routes: RouteTemplate[];
  addons: AddonTemplate[];
  backbone: BackbonePart[];
}

export interface PipelineStep {
  id: string;
  label: string;
  dpmf: string;
  stage_name: string;
  doc_type: string;
  states: string[];
  approver?: string;
  approvers?: string[];
  authority?: string;
  action_label?: string;
}

export interface CaseRouteSpec {
  code: string;
  label: string;
  group: string;
  primary_format: string;
  sanction_forms: string;
  tender_forms: string;
  contract_forms: string;
  requires_bids: boolean;
  max_limit_inr: number | null;
  clauses: string[];
  addons: string[];
  addon_forms: string[];
  addon_clauses: string[];
  backbone: BackbonePart[];
  fields: { key: string; label: string; value: string }[];
  raw_fields: Record<string, string>;
  stage_inputs?: Record<string, string>;
  pipeline_steps?: PipelineStep[];
  agent_rationale?: string;
  rag_sources?: ChatSource[];
}

export interface CaseDetail {
  case_id: string;
  item: string;
  qty: number;
  route: string;
  route_spec?: CaseRouteSpec;
  est_value: number;
  est_cost: string;
  state: string;
  pipeline_stage: string;
  day_current: number;
  day_norm: number;
  stalled: boolean;
  holder: string;
  classification: string;
  branch_id: string;
  price_key_released: boolean;
  stage_meta?: {
    phase?: string;
    authority?: string;
    next_state: string;
    next_stage: string;
    next_holder: string;
    doc_type: string;
    approver: string;
    action_label: string;
    required_doc: string;
    input_fields?: { key: string; label: string; placeholder: string; default: string }[];
  };
  notes: { note_no: number; type: string; author: string; signer_mode: string; text: string; signed_at: string; hash: string }[];
  folios: { id: number; folio_no: number; doc_type: string; title: string; sha256: string; pdf_url: string }[];
  bids: { bid_id: string; vendor_name: string; lpp_flag: string; result: string; reason: string; folio_ref: string; price: number | null; price_display: string }[];
  signature_chain: { role: string; signed: boolean }[];
}

export interface DgoInterbranchReq {
  id: string;
  from_branch: string;
  to_branch: string;
  case_id: string | null;
  requested_by: string;
  subject: string;
  rule_id: string;
  status: string;
  reason: string;
}

export interface DgoRuleItem {
  id: string;
  branch_id: string;
  plain_text: string;
  effect: string;
  keyword_scope: string;
  enabled: boolean;
}

export interface HqOverviewData {
  branches: { id: string; name: string; code: string; dgo: string; active_cases: number; sla: string; compliance: string }[];
  interbranch_ledger: { id: string; from: string; to: string; subject: string; rule_id: string; status: string }[];
  logs: { seq: number; time: string; branch: string; actor_type: string; appointment: string; action: string; object: string; result: string }[];
}

export interface CrossingsData {
  label: string;
  steps: string[];
  manifests: { id: string; portal: string; case_id: string; direction: string; step_index: number; status: string; sha256: string; sanitised_fields: string[] }[];
}

export interface ChatAction {
  label: string;
  action: "open_case" | "nav";
  target: string;
}

export interface ChatSource {
  document: string;
  clause: string;
  page: number;
  score: number;
}

export interface ChatMessage {
  id: string;
  sender: "user" | "agent";
  routedTo: string;
  time: string;
  content: string;
  actions?: ChatAction[];
  sources?: ChatSource[];
  confidence?: number;
}

export interface ChatSession {
  session_id: string;
  title: string;
  preview: string;
  message_count: number;
  time: string;
}

export interface ApprovalNotification {
  id: string;
  seq: number;
  time: string;
  branch: string;
  appointment: string;
  action: string;
  title: string;
  detail: string;
}

export const LOE_MODULES = [
  {
    id: "loe-procurement",
    code: "LOE-01",
    name: "Procurement",
    status: "ACTIVE" as const,
    agent: "Procurement Subagent",
    scope: "Revenue & Capital DPM 2025 Pipeline",
    desc: "End-to-end procurement orchestration, sealed encrypted bids, ReportLab PDF folios, hash-chained note sheets, and email/portal CFA gates.",
    capabilities: [],
  },
  {
    id: "loe-satellite",
    code: "LOE-02",
    name: "Satellite Imagery",
    status: "STANDBY" as const,
    agent: "GEOINT Imagery Subagent",
    scope: "Sector SAR / Optical Change Detection",
    desc: "Automated high-altitude terrain corridor analysis, depot thermal sweeps, and clearance-gated inter-branch imagery sharing.",
    capabilities: ["SAR Change Detection", "High-Altitude Corridor Mapping", "Convoy Movement Verification", "Inter-Branch Imagery Transfer"],
  },
  {
    id: "loe-intel",
    code: "LOE-03",
    name: "Intelligence Analysis",
    status: "STANDBY" as const,
    agent: "SIGINT / OSINT Fusion Subagent",
    scope: "Multi-Source Threat Synthesis",
    desc: "Automated pattern-of-life anomaly detection, SitRep drafting, and need-to-know redacted intelligence briefs across commands.",
    capabilities: ["Multi-Source Fusion", "Threat Pattern Synthesis", "Automated SitRep Drafting", "Need-to-Know Redaction"],
  },
  {
    id: "loe-equipment",
    code: "LOE-04",
    name: "Defence Equipment Mgmt",
    status: "STANDBY" as const,
    agent: "Ordnance & Readiness Subagent",
    scope: "Fleet Readiness & Depot Balancing",
    desc: "Real-time armoured fleet readiness telemetry, predictive maintenance scheduling, and ordnance spares balancing.",
    capabilities: ["Fleet Readiness Telemetry", "Predictive Maintenance Alerts", "Depot Stock Balancing", "Spares Inter-Branch Transfer"],
  },
  {
    id: "loe-decision",
    code: "LOE-05",
    name: "Decision Support & Validation",
    status: "STANDBY" as const,
    agent: "COA & Policy Validation Subagent",
    scope: "Wargaming & Doctrine Compliance",
    desc: "Course-of-Action (COA) risk simulation, DPM/doctrine compliance validation, and multi-agent cross-check synthesis.",
    capabilities: ["COA Risk Simulation", "Doctrine & DPM Compliance Check", "Resource Allocation Optimization", "Cross-LOE Conflict Resolution"],
  },
];
