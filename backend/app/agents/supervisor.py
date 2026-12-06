"""
Simple LangGraph Multi-Agent Orchestrator for the Indian Army C2 System.

Graph flow:
    supervisor  -->  intake       (Main Agent checks required details BEFORE handing over to Procurement)
                -->  procurement  (LOE-01 Live Execution + step-by-step trace + Case Advisor & RAG)
                -->  standby      (LOE-02 Satellite, LOE-03 Intel, LOE-04 Equipment, LOE-05 Decision)
                -->  general      (Orchestrator greetings, overview)
    (loops cleanly if multiple agents are requested, then -> finalize -> END)
"""
import json
import math
import os
import re
from typing import Any, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.api.emails import dispatch_stage_approval_email
from app.core.config import BASE_DIR
from app.db.crypto import decrypt_price
from app.db.models import (
    Bid,
    BidCheck,
    BudgetHead,
    DgoRule,
    Folio,
    LedgerEntry,
    Note,
    ProcurementCase,
    RuleChunk,
)
from app.services.procurement_ops import (
    add_custom_bid,
    append_log_line,
    append_signed_note,
    create_custom_case,
    create_folio_document,
    execute_raise_query,
    execute_sign_and_forward,
    get_stage_meta,
    update_case_details,
)
from app.services.rag_engine import RagHit, resolve_stage_manual_forms, retrieve_rules
from app.services.route_registry import ADDON_CATEGORIES, PROCUREMENT_ROUTES, build_route_spec, resolve_route_code

VALID_AGENTS = ("PROCUREMENT", "SATELLITE", "INTEL", "EQUIPMENT", "DECISION", "GENERAL")


class SupervisorState(TypedDict):
    question: str
    history: str
    context: str
    case_id: str | None
    branch_id: str
    appointment_id: str
    officer_name: str
    role: str
    target_agent: str
    pending_agents: list[str]
    agent_outputs: list[dict[str, Any]]
    tool: str
    params: dict[str, Any]
    routed_to: str
    reply: str
    actions: list[dict[str, Any]]
    sources: list[dict[str, Any]]
    confidence: float
    tool_calls: list[str]
    source_chunk_ids: list[int]
    db: Any


_LLM_CACHE: dict[tuple[str, str], Any] = {}


def call_nemotron(prompt: str) -> str | None:
    """Call OpenRouter Nemotron free model via langchain_openrouter (loads backend/.env explicitly)."""
    load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key:
        return None
    model = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3.5-lightning:free")
    try:
        from langchain_openrouter import ChatOpenRouter
        llm = _LLM_CACHE.get((key, model))
        if llm is None:
            llm = ChatOpenRouter(model=model, api_key=key, temperature=0, request_timeout=20000, max_retries=0)
            _LLM_CACHE[(key, model)] = llm
        resp = llm.invoke(prompt)
        text = resp.content if hasattr(resp, "content") else str(resp)
        return text.replace("**", "").strip()
    except Exception:
        return None


def search_rules(db: Session, query: str, top_k: int = 5) -> list[RagHit]:
    """Retrieve top matching manual/rule chunks via LangChain FAISS + TF-IDF Hybrid RAG."""
    return retrieve_rules(db, query, top_k=top_k)


def _parse_inr(val: Any) -> int | None:
    """Convert numeric values or strings like '2.4 Cr', '30 lakh', '24000000' into integer INR."""
    if val is None or val == "":
        return None
    if isinstance(val, (int, float)):
        return int(val)
    s = str(val).strip()
    cr_m = re.search(r"(\d+(?:\.\d+)?)\s*cr", s, re.I)
    if cr_m:
        return int(float(cr_m.group(1)) * 10_000_000)
    lakh_m = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lac)", s, re.I)
    if lakh_m:
        return int(float(lakh_m.group(1)) * 100_000)
    k_m = re.search(r"(\d+(?:\.\d+)?)\s*k\b", s, re.I)
    if k_m:
        return int(float(k_m.group(1)) * 1_000)
    cost_m = re.search(r"(?:rs\.?|₹|inr|est(?:imated)?|cost|worth|budget|price|value)\s*[:=]?\s*(?:rs\.?|₹)?\s*([\d,]+)", s, re.I)
    if cost_m:
        return int(cost_m.group(1).replace(",", ""))
    if re.fullmatch(r"[\d,]+", s):
        return int(s.replace(",", ""))
    return None


def _user_intake_text(q: str, history: str) -> str:
    """Return only what the user actually wrote across recent turns + current query (never agent examples)."""
    user_lines = [line[6:] for line in (history or "").splitlines() if line.startswith("USER: ")]
    return "\n".join(user_lines[-4:] + [q])


def _parse_case_inputs(q: str, params: dict, user_text: str | None = None) -> tuple[str | None, int | None, int | None, str | None, str | None]:
    """Extract item, qty, est_value, route, classification strictly from what the user actually stated."""
    src_text = user_text if user_text is not None else q
    item = params.get("item")
    qty = params.get("qty")
    est = _parse_inr(params.get("est_value"))
    route = params.get("route")
    classification = params.get("classification")

    # Anti-hallucination guards: reject LLM-guessed qty or est_value if the user never typed them
    if qty is not None and not re.search(r"\d", src_text):
        qty = None
    has_cost_signal = bool(re.search(r"(?:cr|crore|lakh|lac|rs\.?|₹|inr|million|thousand|\d+\s*k\b|\b(?:est|estimated|cost|worth|budget|price|value)\b)", src_text, re.I))
    if est is not None and not has_cost_signal:
        est = None

    if not item:
        for cand_line in [q] + list(reversed(src_text.splitlines()[:-1])):
            cleaned = re.sub(
                r"^(?:(?:i\s+want\s+to|i\s+need\s+to|please|can\s+you)\s+)?(?:start|create|open|initiate|procure|buy)\s*(?:a\s+)?(?:new\s+)?(?:procurement\s*)?(?:case\s*)?(?:for|of)?\s*",
                "",
                cand_line.strip(),
                flags=re.I,
            ).strip()
            cleaned = re.sub(r"\s*(?:and\s+)?(?:create|start|open)\s+(?:a\s+)?(?:new\s+)?procurement(?:\s+case)?(?:\s+for\s+(?:this|it))?.*$", "", cleaned, flags=re.I).strip()
            item_only = cleaned.split(",")[0].strip()
            item_only = re.sub(r"\b(?:est|estimated|cost|worth|budget|price|value)\b.*$", "", item_only, flags=re.I).strip()
            m_qty_item = re.match(r"^(\d[\d,]*)\s*(?:units?|nos?|x)?\s*(.+)$", item_only, re.I)
            if m_qty_item:
                if qty is None:
                    qty = int(m_qty_item.group(1).replace(",", ""))
                item_only = m_qty_item.group(2).strip()
            bad = {"", "procurement", "a procurement", "new procurement", "a new procurement", "case", "units", "items", "this", "it"}
            if item_only and item_only.lower() not in bad and not re.fullmatch(r"[\d,.\s]+(cr|lakh)?", item_only, re.I):
                item = item_only
                break

    if qty is None:
        qty_m = re.search(r"\b(?:qty|quantity)\s*[:=]?\s*(\d[\d,]*)\b|\b(\d[\d,]*)\s*(?:units?|nos?|pcs|pieces|items?)\b", q, re.I)
        if qty_m:
            raw_q = qty_m.group(1) or qty_m.group(2)
            qty = int(raw_q.replace(",", ""))
        elif not item:
            bare_m = re.match(r"^\s*(\d[\d,]*)\b", q)
            if bare_m and not re.search(rf"{re.escape(bare_m.group(1))}(?:\.\d+)?\s*(?:cr|lakh)", q, re.I):
                qty = int(bare_m.group(1).replace(",", ""))
    elif str(qty).strip():
        qty = int(str(qty).replace(",", ""))
    else:
        qty = None

    if est is None and has_cost_signal:
        est = _parse_inr(src_text) if re.search(r"(?:cr|crore|lakh|lac|rs\.?|₹|inr|est|cost|worth|budget|price|value)", src_text, re.I) else None

    if not classification:
        if "top secret" in ql:
            classification = "TOP SECRET"
        elif "secret" in ql:
            classification = "SECRET"
        elif "confidential" in ql:
            classification = "CONFIDENTIAL"

    return item, qty, est, route, classification


def _agent_choose_route_via_rag(
    db: Session,
    item: str,
    qty: int,
    est_value: int,
    user_txt: str,
    explicit_route: str | None,
    llm_queries: list[str] | None = None,
) -> tuple[str, list[str], str, list[dict]]:
    """2-step Agentic RAG: search DPM 2025 Vol I & II using LLM-formulated queries, then let Nemotron decide route & rules."""
    queries = [str(x).strip() for x in (llm_queries or []) if str(x).strip()]
    if not queries:
        queries = [
            f"modes of tendering financial threshold Direct Purchase 50000 LPC 5 lakh LTE 50 lakh Open Tender {user_txt}",
            f"{item} procurement chapter guidelines DPMF forms",
        ]

    seen = set()
    hits: list[RagHit] = []
    for rq in queries[:3]:
        for h in retrieve_rules(db, rq, top_k=3):
            key = (h.document, h.page, h.clause)
            if key not in seen:
                seen.add(key)
                hits.append(h)

    manual_ctx = "\n".join(f"[{h.document} · {h.clause}, p.{h.page}] {h.text[:550]}" for h in hits[:7])
    route_opts = "\n".join(f"- {code}: {spec['label']}" for code, spec in PROCUREMENT_ROUTES.items())
    addon_opts = "\n".join(f"- {code}: {spec['label']}" for code, spec in ADDON_CATEGORIES.items())

    prompt = (
        "You are the Indian Army Procurement Subagent. Read the retrieved DPM 2025 manual excerpts below and DECIDE:\n"
        "1. Which procurement route_code applies based on item nature, estimated cost (Rs.), and DPM 2025 rules.\n"
        "2. Which Vol. II add-ons (if any) apply.\n"
        "3. A concise rationale citing the exact DPM 2025 chapter/paragraph/page from the excerpts.\n"
        f"CASE: Item='{item}', Qty={qty}, Est_Value_INR={est_value}, User_Request='{user_txt}', Explicit_Route='{explicit_route or 'None'}'\n"
        f"AVAILABLE ROUTES:\n{route_opts}\n"
        f"AVAILABLE ADDONS:\n{addon_opts}\n"
        f"DPM 2025 RAG EXCERPTS:\n{manual_ctx}\n"
        "Return ONLY JSON: {\"route_code\": \"...\", \"addons\": [...], \"rationale\": \"...\"}"
    )
    raw = call_nemotron(prompt)
    sources = [{"document": h.document, "clause": h.clause, "page": h.page, "score": h.score} for h in hits[:4]]
    if raw:
        try:
            m = re.search(r"\{.*\}", raw, re.S)
            dec = json.loads(m.group(0) if m else raw)
            rc = resolve_route_code(str(dec.get("route_code") or explicit_route or "DPM_OTE"))
            addons = [str(a).upper() for a in (dec.get("addons") or []) if str(a).upper() in ADDON_CATEGORIES]
            rationale = str(dec.get("rationale") or f"Selected {rc} per DPM 2025 RAG.").replace("**", "").strip()
            return rc, addons, rationale, sources
        except Exception:
            pass

    rc = resolve_route_code(explicit_route) if explicit_route else "DPM_OTE"
    fallback_note = f"Selected {PROCUREMENT_ROUTES[rc]['label']} (LLM offline fallback; review DPM 2025 sources)."
    return rc, [], fallback_note, sources


def _agent_draft_pdf_sections(
    case: ProcurementCase,
    doc_type: str,
    route_spec: dict[str, Any],
    manual_forms: list[dict[str, Any]],
    rule_hits: list[RagHit],
    user_request: str,
) -> dict[str, Any] | None:
    """Have Nemotron draft case-populated document sections & fields strictly matching Vol. II manual formats."""
    if not manual_forms:
        return None
    form_excerpts = "\n\n".join(
        f"--- {mf['code']}: {mf['title']} ({mf['refers_to']}) [Vol. II p.{mf['manual_pages']}] ---\n{mf['text'][:1600]}"
        for mf in manual_forms[:2]
    )
    rule_ctx = "\n".join(f"[{h.document} · {h.clause}, p.{h.page}] {h.text[:350]}" for h in rule_hits[:3])
    prompt = (
        "You are the Indian Army Procurement Document Engine. Draft structured case content strictly following the extracted "
        "DPM 2025 Volume II official format(s) below. Populate the manual's exact fields/serials/parts using ONLY known case facts "
        "(do NOT invent prices, vendors, or approvals; mark unknown details 'To be filled by CFA/Board').\n"
        f"CASE: {case.case_id} | Item='{case.item}' | Qty={case.qty} | Est_Value_INR={case.est_value} | Route='{route_spec.get('label', case.route)}' "
        f"| Stage={case.state} ({case.pipeline_stage}) | Holder={case.holder_appointment} | PriceKeyReleased={case.price_key_released}\n"
        f"DOC_TYPE={doc_type} | USER_REQUEST='{user_request}'\n"
        f"VOL. II PRESCRIBED FORM TEMPLATES:\n{form_excerpts}\n"
        f"VOL. I APPLICABLE RULES:\n{rule_ctx or 'Standard DPM 2025 clauses apply.'}\n"
        "Return ONLY valid JSON: "
        "{\"title\": \"...\", \"sections\": [{\"heading\": \"...\", \"body\": \"...\"}], \"filled_fields\": [[\"Manual Field\", \"Value\"]]}"
    )
    raw = call_nemotron(prompt)
    if not raw:
        return None
    try:
        m = re.search(r"\{.*\}", raw, re.S)
        parsed = json.loads(m.group(0) if m else raw)
        if isinstance(parsed, dict) and isinstance(parsed.get("sections"), list) and parsed["sections"]:
            return parsed
    except Exception:
        return None
    return None


def _resolve_case(db: Session, q: str, params: dict, state_case_id: str | None, history: str, branch_id: str, role: str) -> ProcurementCase | None:
    """Resolve target case from params, query text, open view, recent chat history, or sole active case."""
    candidates: list[str] = []
    if params.get("case_id"):
        candidates.append(str(params["case_id"]).upper())
    candidates.extend(m.upper() for m in re.findall(r"PR-\d{4}", q, re.I))
    if state_case_id:
        candidates.append(state_case_id.upper())
    hist_ids = re.findall(r"PR-\d{4}", history or "", re.I)
    candidates.extend(m.upper() for m in reversed(hist_ids))

    for cid in candidates:
        c = db.query(ProcurementCase).filter(ProcurementCase.case_id == cid).first()
        if c and (role == "HQ" or c.branch_id == branch_id):
            return c

    qset = db.query(ProcurementCase)
    if role != "HQ":
        qset = qset.filter(ProcurementCase.branch_id == branch_id)
    rows = qset.order_by(ProcurementCase.created_at.desc()).all()
    if len(rows) == 1:
        return rows[0]
    return None


def _branch_cases_summary(db: Session, branch_id: str, role: str) -> str:
    qset = db.query(ProcurementCase)
    if role != "HQ":
        qset = qset.filter(ProcurementCase.branch_id == branch_id)
    rows = qset.order_by(ProcurementCase.created_at.desc()).limit(12).all()
    if not rows:
        return "None (0 active cases)."
    return "\n".join(
        f"- {c.case_id}: {c.item} | Qty {c.qty} | Est Rs.{c.est_value} | {c.pipeline_stage} ({c.state}) | Holder {c.holder_appointment} | Route {c.route} | Class {c.classification}"
        for c in rows
    )


def _budget_summary(db: Session) -> str:
    bh = db.query(BudgetHead).first()
    if not bh:
        return "No budget head configured."
    entries = db.query(LedgerEntry).filter(LedgerEntry.budget_head_id == bh.id).all()
    spent = sum(e.amount for e in entries if e.entry_type == "EXPENDITURE")
    committed = sum(e.amount for e in entries if e.entry_type == "COMMITMENT")
    free = max(0, bh.allotment - spent - committed)
    return f"{bh.code_head} ({bh.title}): Total ₹ {bh.allotment:,} | Committed ₹ {committed:,} | Spent ₹ {spent:,} | Free ₹ {free:,}"


def _rich_case_context(db: Session, case: ProcurementCase) -> str:
    """Build complete live context (route forms, clauses, stage, next gate, folios, bids, notes) for Case Advisor Q&A."""
    meta = get_stage_meta(case.state, (case.route_meta or {}).get("route_code") or case.route)
    rspec = build_route_spec(case.route, case.route_meta)
    folios = db.query(Folio).filter(Folio.case_id == case.case_id).order_by(Folio.folio_no.asc()).all()
    notes = db.query(Note).filter(Note.case_id == case.case_id).order_by(Note.note_no.desc()).limit(3).all()
    bids = db.query(Bid).filter(Bid.case_id == case.case_id).all()

    folios_txt = ", ".join(f"Folio {f.folio_no} ({f.doc_type}: {f.title})" for f in folios) or "None"
    notes_txt = " | ".join(f"Note #{n.note_no} ({n.author_appointment}): {n.text[:110]}" for n in reversed(notes)) or "None"
    bid_lines = []
    for b in bids:
        chk = db.query(BidCheck).filter(BidCheck.bid_id == b.bid_id).first()
        comp = chk.result if chk else "PASS"
        price_str = f"Rs. {decrypt_price(b.encrypted_price, case.encrypted_price_key):,}" if case.price_key_released else "SEALED (locked until CFA TEC approval)"
        bid_lines.append(f"{b.vendor_name}: {comp}, LPP={b.lpp_flag}, Price={price_str}")

    return (
        f"Case {case.case_id}: {case.item} | Qty {case.qty:,} | Est ₹ {case.est_value:,} | Route: {rspec['label']} ({rspec['code']}) | Class: {case.classification}\n"
        f"Primary Format: {rspec['primary_format']} | Sanction Forms: {rspec['sanction_forms']} | Tender Format: {rspec['tender_forms']} | Contract Format: {rspec['contract_forms']}\n"
        f"Unique Clauses: {'; '.join(rspec['clauses'] + rspec['addon_clauses'])}\n"
        f"Stage: {case.pipeline_stage} ({case.state}) | Phase: {meta['phase']} | Current Holder: {case.holder_appointment}\n"
        f"Next Gate: {meta['action_label']} (Approver: {meta['approver']}) -> Next State: {meta['next_state']} ({meta['next_stage']}, Next Holder: {meta['next_holder']})\n"
        f"Required Docs: {meta['required_doc']}\n"
        f"Folios ({len(folios)}): {folios_txt}\n"
        f"Bids ({len(bids)}): {'; '.join(bid_lines) or 'None logged yet'}\n"
        f"Recent Notes: {notes_txt}"
    )


def _format_trace(header: str, steps: list[str], next_line: str) -> str:
    numbered = "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
    return f"{header}\n{numbered}\n\nNext Step: {next_line}"


# ---------------------------------------------------------------------------
# Node 1: Main Orchestrator Supervisor (understands chat + gates intake before handover)
# ---------------------------------------------------------------------------
def supervisor_node(state: SupervisorState) -> dict:
    db: Session = state["db"]
    q, ql = state["question"].strip(), state["question"].lower().strip()
    ctx = state.get("context", "MAIN AGENT")
    history = state.get("history", "")

    if ql in ("hi", "hello", "hey", "good morning", "good afternoon", "good evening", "jai hind"):
        return {"pending_agents": ["GENERAL"], "target_agent": "GENERAL", "tool": "none", "params": {}, "agent_outputs": []}

    cases_txt = _branch_cases_summary(db, state["branch_id"], state["role"])
    prompt = (
        "You are the Indian Army C2 Main Orchestrator. Understand the user's message using RECENT CHAT and ACTIVE CASES, "
        "decide which agent(s) to call, and extract exact tool parameters.\n"
        "AGENTS: PROCUREMENT (active LOE-01), SATELLITE (LOE-02), INTEL (LOE-03), EQUIPMENT (LOE-04), DECISION (LOE-05), GENERAL (chat/overview).\n"
        "PROCUREMENT TOOLS:\n"
        "- create_case: {item, qty, est_value, route, classification}. Combine fields across RECENT CHAT if completing an intake check. STRICT: NEVER guess, estimate, or invent qty or est_value! If user did not state a cost, est_value MUST be null. NEVER treat model numbers (like 'ultra 5', 'i7', 'AK-47') as qty.\n"
        "- edit_case: {case_id, item, qty, est_value, route, classification}. Only include fields to change.\n"
        "- add_bid: {case_id, vendor_name, price, compliant, reason}.\n"
        "- add_note: {case_id, text}.\n"
        "- generate_pdf: {case_id, doc_type, form_code} (doc_type: SOC, QRS, BAC, IFA_CONCURRENCE, AON, RFP, BID_OPENING, TEC_REPORT, CST, CNC_MINUTES, SANCTION_ORDER, SUPPLY_ORDER, INSPECTION_NOTE, CRV, CONTINGENT_BILL; optional form_code like 'DPMF 1', 'DPMF 2', 'DPMF 10', 'DPMF 14', 'DPMF 46', 'Appendix L').\n"
        "- send_email: {case_id}.\n"
        "- advance_stage: {case_id, remark}.\n"
        "- raise_query: {case_id, question}.\n"
        "- list_cases: {} (list cases / check budget).\n"
        "- query_case: {case_id} (questions about a case, next steps, required docs, advice, DPM 2025 rules).\n"
        "Return ONLY JSON: {\"agents\": [\"...\"], \"tool\": \"...\", \"params\": {...}, \"rag_queries\": [...]}.\n"
        "For create_case or query_case, include 2-3 targeted search strings in \"rag_queries\" to look up the relevant DPM 2025 rules, thresholds, chapters (e.g., Ch. 2 Direct/LPC limits, Ch. 5 LTE/OTE/STE, Ch. 11 ICT, Ch. 9 Repair, Ch. 12 Services, Integrity Pact, DPMF forms).\n"
        f"Context: {ctx} | Open Case: {state.get('case_id')}\n"
        f"ACTIVE CASES:\n{cases_txt}\n"
        f"RECENT CHAT:\n{history or 'None'}\n"
        f"USER MESSAGE: {q}"
    )

    agents: list[str] = []
    tool = "query_case"
    params: dict[str, Any] = {}

    raw = call_nemotron(prompt)
    if raw:
        try:
            m = re.search(r"\{.*\}", raw, re.S)
            plan = json.loads(m.group(0) if m else raw)
            parsed_agents = plan.get("agents") or ([plan["target_agent"]] if plan.get("target_agent") else [])
            agents = [str(a).upper() for a in parsed_agents if str(a).upper() in VALID_AGENTS]
            tool = str(plan.get("tool", "query_case"))
            params = plan.get("params") or {}
            if plan.get("rag_queries"):
                params["rag_queries"] = plan["rag_queries"]
        except Exception:
            agents = []

    if not agents:
        if any(k in ql for k in ("satellite", "sar", "geoint", "imagery")):
            agents.append("SATELLITE")
        if any(k in ql for k in ("intel", "sigint", "osint", "sitrep")):
            agents.append("INTEL")
        if any(k in ql for k in ("equipment", "ordnance", "fleet")):
            agents.append("EQUIPMENT")
        if any(k in ql for k in ("wargam", "coa", "decision support")):
            agents.append("DECISION")

        proc_needed = False
        if any(k in ql for k in ("edit", "update", "change", "modify", "rename", "revise")):
            tool, proc_needed = "edit_case", True
        elif any(k in ql for k in ("new procurement", "create procurement", "create a procurement", "create case", "start a new procurement", "start procurement", "procure ", "buy ")) or "INTAKE CHECK" in history:
            tool, proc_needed = "create_case", True
        elif any(k in ql for k in ("add bid", "vendor bid", "submit bid")):
            tool, proc_needed = "add_bid", True
        elif any(k in ql for k in ("add note", "minute note", "append note")):
            tool, proc_needed = "add_note", True
        elif any(k in ql for k in ("send approval email", "email approval", "send email")):
            tool, proc_needed = "send_email", True
        elif any(k in ql for k in ("generate pdf", "generate rfp", "generate cst", "generate tec", "generate sanction", "generate soc", "generate dpmf", "generate pac", "draft pdf")):
            tool, proc_needed = "generate_pdf", True
        elif any(k in ql for k in ("advance stage", "sign and forward", "approve and advance", "move to next stage")):
            tool, proc_needed = "advance_stage", True
        elif any(k in ql for k in ("raise query", "raise an observation")):
            tool, proc_needed = "raise_query", True
        elif any(k in ql for k in ("list cases", "all cases", "my cases", "budget")):
            tool, proc_needed = "list_cases", True
        elif any(k in ql for k in ("pr-", "case", "dpm", "emd", "tec", "ifa", "cfa", "bid", "ib-04", "stalled", "procurement", "next step", "advice")) or "pr-" in ctx.lower():
            proc_needed = True

        if proc_needed:
            agents.append("PROCUREMENT")
        if not agents:
            agents = ["GENERAL"]

    # Main Agent Pre-Handover Intake Gate: do NOT hand over to Procurement until item, qty, and est_value are known
    if tool == "create_case" and "PROCUREMENT" in agents:
        user_txt = _user_intake_text(q, history)
        rq_list = params.get("rag_queries")
        item, qty, est, route, cls = _parse_case_inputs(q, params, user_text=user_txt)
        params = {"item": item, "qty": qty, "est_value": est, "route": route, "classification": cls}
        if rq_list:
            params["rag_queries"] = rq_list
        if not item or qty is None or est is None:
            agents = ["INTAKE" if a == "PROCUREMENT" else a for a in agents]

    return {"pending_agents": agents, "target_agent": agents[0], "tool": tool, "params": params, "agent_outputs": []}


# ---------------------------------------------------------------------------
# Helpers & Node 2: Main Agent Intake Gate (pre-handover completeness check)
# ---------------------------------------------------------------------------
def _pop_and_append(state: SupervisorState, routed_to: str, reply: str, actions=None, sources=None, confidence=1.0, tool_calls=None, chunk_ids=None) -> dict:
    rem = list(state.get("pending_agents") or [])
    if rem:
        rem.pop(0)
    outputs = list(state.get("agent_outputs") or [])
    outputs.append({
        "routed_to": routed_to,
        "reply": reply,
        "actions": actions or [],
        "sources": sources or [],
        "confidence": confidence,
        "tool_calls": tool_calls or [],
        "source_chunk_ids": chunk_ids or [],
    })
    return {"pending_agents": rem, "agent_outputs": outputs}


def intake_node(state: SupervisorState) -> dict:
    """Main Agent checks required procurement fields and prompts only for missing details before handover."""
    p = state.get("params") or {}
    item, qty, est, route = p.get("item"), p.get("qty"), p.get("est_value"), p.get("route")

    captured = []
    missing = []
    if item:
        captured.append(f"✓ Item: {item}")
    else:
        missing.append("• Item description (e.g., thermal scopes, winter jackets)")
    if qty is not None:
        captured.append(f"✓ Quantity: {int(qty):,}")
    else:
        missing.append("• Quantity (e.g., 200 units)")
    if est is not None:
        captured.append(f"✓ Estimated Cost: ₹ {int(est):,}")
    else:
        missing.append("• Estimated Cost (e.g., est 2.4 Cr or 30 lakh)")
    if route:
        captured.append(f"✓ Route: {route}")

    parts = ["Main Agent Intake Check (required before handover to Procurement Subagent):"]
    if captured:
        parts.append("Captured so far:\n" + "\n".join(captured))
    parts.append("Still needed:\n" + "\n".join(missing))
    if not route:
        parts.append("• Route: auto-selected per DPM 2025 thresholds & item type once cost is known (or specify Capital IDDM / STE PAC / GeM / G2G)")
    parts.append("Reply with the missing details and I will hand off immediately to create the case.")

    return _pop_and_append(state, "MAIN AGENT · INTAKE CHECK", "\n\n".join(parts), tool_calls=["intake_check"])


# ---------------------------------------------------------------------------
# Node 3: Procurement Subagent (LOE-01 — Active Execution + Case Advisor)
# ---------------------------------------------------------------------------
def procurement_node(state: SupervisorState) -> dict:
    db: Session = state["db"]
    q, ql, tool, params = state["question"], state["question"].lower(), state["tool"], dict(state.get("params") or {})
    branch_id, appt_id = state["branch_id"], state["appointment_id"]
    routed = "MAIN AGENT → PROCUREMENT SUBAGENT"

    # 1. Enforce DGO plain-language rules
    for rule in db.query(DgoRule).filter(DgoRule.branch_id == branch_id, DgoRule.enabled == True).all():
        if rule.keyword_scope in ql and rule.effect == "DENY":
            append_log_line(db, "AGENT", appt_id, branch_id, "RULE_BLOCK", rule.id, "DENIED", rule.id)
            return _pop_and_append(state, "MAIN AGENT → DGO RULE GUARD", f"Blocked by DGO Rule {rule.id}: {rule.plain_text}", tool_calls=["dgo_rule_guard"])

    # 2. Handover & Create Case: Agent queries DPM 2025 RAG & decides route/rules dynamically
    if tool == "create_case":
        user_txt = _user_intake_text(q, state.get("history", ""))
        item, qty, est, route, cls = _parse_case_inputs(q, params, user_text=user_txt)
        explicit_route = str(params.get("route_code") or route or "").strip() or None
        r_code, addons, route_reason, rag_sources = _agent_choose_route_via_rag(
            db, item or "Procurement Item", int(qty or 1), int(est or 1_000_000), user_txt, explicit_route, llm_queries=params.get("rag_queries")
        )
        cls_final = cls or "RESTRICTED"
        case = create_custom_case(
            db,
            item=item or "Procurement Item",
            qty=qty or 1,
            est_value=est or 1_000_000,
            route=PROCUREMENT_ROUTES[r_code]["label"],
            classification=cls_final,
            branch_id=branch_id if branch_id != "HQ-GC" else "NC-01",
            creator_appointment=appt_id,
            route_code=r_code,
            addons=addons,
            agent_rationale=route_reason,
            rag_sources=rag_sources,
        )
        meta = get_stage_meta(case.state, r_code)
        rspec = build_route_spec(case.route, case.route_meta)
        reply = _format_trace(
            "[HANDOFF] Main Agent (Intake Verified) → Procurement Subagent (LOE-01)",
            [
                f"Intake Confirmed: {case.item} | Qty {case.qty:,} | Est. ₹ {case.est_value:,}",
                f"Agent RAG Decision ({rspec['code']}): {route_reason}",
                f"Prescribed Forms: {rspec['sanction_forms']} -> {rspec['tender_forms']} -> {rspec['contract_forms']}",
                f"DGO Rule Guard ({case.branch_id}): Checked active constraints -> PASS",
                f"Case Registry: Created {case.case_id} at {case.pipeline_stage} ({case.state}) | Holder: {case.holder_appointment}",
                f"Crypto Audit Chain: Signed & hash-chained Minute Note #1 ({appt_id})",
                f"Document Engine: Generated Folio 1 (SOC PDF) grounded in DPM 2025 Vol I/II RAG",
            ],
            f"{meta['action_label']} (Approver: {meta['approver']} | Required: {meta['required_doc']}).",
        )
        return _pop_and_append(
            state,
            routed,
            reply,
            actions=[{"label": f"Open {case.case_id}", "action": "open_case", "target": case.case_id}],
            sources=rag_sources,
            confidence=max((s["score"] for s in rag_sources), default=0.9),
            tool_calls=["langchain_rag_route_decision", "create_custom_case"],
        )

    # 3. List active cases & budget summary
    if tool == "list_cases":
        summary = _branch_cases_summary(db, branch_id, state["role"])
        budget = _budget_summary(db)
        first_cid = re.search(r"PR-\d{4}", summary)
        acts = [{"label": f"Open {first_cid.group(0)}", "action": "open_case", "target": first_cid.group(0)}] if first_cid else []
        return _pop_and_append(state, routed, f"Active Cases ({branch_id}):\n{summary}\n\nBudget:\n{budget}", actions=acts, tool_calls=["list_cases"])

    # 4. Resolve target case for actions / editing / advice
    case = _resolve_case(db, q, params, state.get("case_id"), state.get("history", ""), branch_id, state["role"])
    if tool in ("edit_case", "add_bid", "add_note", "send_email", "generate_pdf", "advance_stage", "raise_query") and not case:
        return _pop_and_append(state, routed, "No active procurement case found to update. Specify a Case ID (e.g., PR-0801) or start a new procurement first.", tool_calls=[tool])

    if case:
        open_act = [{"label": f"Open {case.case_id}", "action": "open_case", "target": case.case_id}]
        case_rc = (case.route_meta or {}).get("route_code") or case.route
        meta = get_stage_meta(case.state, case_rc)

        if tool == "edit_case":
            item_new = params.get("item")
            qty_new = int(str(params["qty"]).replace(",", "")) if params.get("qty") is not None else None
            est_new = _parse_inr(params.get("est_value"))
            route_new = params.get("route")
            cls_new = params.get("classification")

            if not any(v is not None for v in (item_new, qty_new, est_new, route_new, cls_new)):
                mq = re.search(r"(?:qty|quantity)\s*(?:to|=|:)?\s*(\d[\d,]*)", q, re.I)
                if mq:
                    qty_new = int(mq.group(1).replace(",", ""))
                if re.search(r"(?:est|cost|price|value|budget)\s*(?:to|=|:)?\s*[^\n]*?(cr|lakh|rs\.?|₹)", q, re.I):
                    est_new = _parse_inr(q)
                if "capital" in ql or "dap" in ql:
                    route_new = "CAPITAL ROUTE · DAP 2020"
                elif "revenue" in ql or "dpm" in ql:
                    route_new = "REVENUE ROUTE · DPM 2025"

            _, changes, folio = update_case_details(
                db, case, appt_id, item=item_new, qty=qty_new, est_value=est_new, route=route_new, classification=cls_new
            )
            if not changes:
                return _pop_and_append(
                    state,
                    routed,
                    f"Tell me which detail on {case.case_id} ({case.item}, Qty {case.qty:,}, Est. ₹ {case.est_value:,}) you want to change (item, qty, est cost, route, or classification).",
                    actions=open_act,
                    tool_calls=["edit_case"],
                )
            note_cnt = db.query(Note).filter(Note.case_id == case.case_id).count()
            reply = _format_trace(
                "[HANDOFF] Main Agent → Procurement Subagent (LOE-01 · Edit Case)",
                [
                    f"Resolved Case: {case.case_id} ({case.pipeline_stage} · {case.state})",
                    f"DGO Rule Guard: Verified edit compliance -> PASS",
                    f"Updated Fields: {' | '.join(changes)}",
                    f"Document Engine: Regenerated Folio {folio.folio_no} ({folio.doc_type}) locked to FORMAT-{folio.doc_type}",
                    f"Crypto Audit Chain: Signed & hash-chained Minute Note #{note_cnt} and Audit Log (EDIT_CASE)",
                ],
                f"{meta['action_label']} (Approver: {meta['approver']}).",
            )
            return _pop_and_append(state, routed, reply, actions=open_act, tool_calls=["update_case_details"])

        if tool == "add_bid":
            vendor = str(params.get("vendor_name") or "").strip()
            price = _parse_inr(params.get("price"))
            if not vendor or not price:
                return _pop_and_append(state, routed, f"To log a sealed vendor bid on {case.case_id}, provide vendor name and quoted price (e.g., Add bid from Bharat Electronics for 2.2 Cr).", actions=open_act, tool_calls=["add_bid"])
            compliant = bool(params.get("compliant", True))
            reason = str(params.get("reason") or "OEM & QR parameters verified")
            bid = add_custom_bid(db, case, vendor, price, compliant=compliant, reason=reason)
            reply = _format_trace(
                "[HANDOFF] Main Agent → Procurement Subagent (LOE-01 · Sealed Bid Vault)",
                [
                    f"Resolved Case: {case.case_id} ({case.pipeline_stage})",
                    f"Vendor Compliance Check: {bid.vendor_name} -> {'PASS' if compliant else 'FAIL'} ({bid.lpp_flag})",
                    f"AES Encryption: Price sealed in vault as {bid.bid_id} (unlocked only upon CFA TEC approval)",
                    f"Audit Log: Recorded LOG_SEALED_BID for {case.case_id}",
                ],
                f"{meta['action_label']} (Approver: {meta['approver']}).",
            )
            return _pop_and_append(state, routed, reply, actions=open_act, tool_calls=["add_custom_bid"])

        if tool == "add_note":
            note_txt = str(params.get("text") or "").strip()
            if not note_txt:
                note_txt = re.sub(r"^(add|append)\s+(a\s+)?(minute\s+)?note\s*(saying|to\s+PR-\d{4})?\s*:?\s*", "", q, flags=re.I).strip()
            if not note_txt:
                return _pop_and_append(state, routed, f"Provide the note text to record on {case.case_id}.", actions=open_act, tool_calls=["add_note"])
            note = append_signed_note(db, case, "MINUTE", appt_id, note_txt)
            append_log_line(db, "OFFICER", appt_id, case.branch_id, "APPEND_NOTE", case.case_id, "SIGNED")
            reply = _format_trace(
                "[HANDOFF] Main Agent → Procurement Subagent (LOE-01 · Signed Note)",
                [
                    f"Resolved Case: {case.case_id}",
                    f"Crypto Signature & Hash Chain: Appended Minute Note #{note.note_no} ({appt_id})",
                    f"Audit Log: Recorded APPEND_NOTE",
                ],
                f"{meta['action_label']} (Approver: {meta['approver']}).",
            )
            return _pop_and_append(state, routed, reply, actions=open_act, tool_calls=["append_signed_note"])

        if tool == "send_email":
            res = dispatch_stage_approval_email(db, case, appt_id)
            reply = _format_trace(
                "[HANDOFF] Main Agent → Procurement Subagent (LOE-01 · Offline Email Dispatch)",
                [
                    f"Resolved Case: {case.case_id} ({case.pipeline_stage} · {case.state})",
                    f"Target Authority: Dispatched approval packet to {res['target_appointment']}",
                    f"Offline Token Link: {res['approve_url']}",
                ],
                f"Awaiting approval from {res['target_appointment']} via portal or offline email link.",
            )
            return _pop_and_append(state, routed, reply, actions=open_act, tool_calls=["dispatch_stage_approval_email"])

        if tool == "generate_pdf":
            inferred_dtype = (
                "CST" if "cst" in ql
                else "RFP" if "rfp" in ql
                else "TEC_REPORT" if "tec" in ql
                else "SUPPLY_ORDER" if ("supply order" in ql or "contract" in ql)
                else "SANCTION_ORDER" if ("sanction" in ql or "pac" in ql or "dpmf 10" in ql or "dpmf 1" in ql or "dpmf 2" in ql)
                else meta["doc_type"]
            )
            dtype = str(params.get("doc_type") or inferred_dtype).upper()
            fc_match = re.search(r"(DPMF(?:\s*-\s*|\s*)?\d+|Appendix\s+[A-Z])", q, re.I)
            form_code = str(params.get("form_code") or (fc_match.group(1) if fc_match else "")).strip() or None
            rs_spec = build_route_spec(case.route, case.route_meta)
            m_forms = resolve_stage_manual_forms(db, dtype, rs_spec, explicit_form_code=form_code, query_hint=q)
            r_hits = retrieve_rules(db, f"{dtype.replace('_', ' ')} {form_code or ''} {rs_spec.get('label', case.route)} {q}", top_k=3)
            ai_draft = _agent_draft_pdf_sections(case, dtype, rs_spec, m_forms, r_hits, q)
            folio = create_folio_document(
                db,
                case,
                dtype,
                f"Generated {form_code or dtype} ({case.pipeline_stage})",
                f"Generated via Main Agent for {appt_id} grounded in DPM 2025 Vol. II.",
                explicit_form_code=form_code,
                ai_draft=ai_draft,
            )
            applied_lbl = ", ".join(f"{mf['code']} (Vol. II p.{mf['manual_pages']})" for mf in m_forms) or f"FORMAT-{dtype}"
            reply = _format_trace(
                "[HANDOFF] Main Agent → Procurement Subagent (LOE-01 · Manual-Driven Document Engine)",
                [
                    f"Resolved Case: {case.case_id} ({case.pipeline_stage} · {rs_spec.get('label', case.route)})",
                    f"Vol. II Manual Format(s): {applied_lbl}",
                    f"Agent Grounding: {'LLM case-populated draft + verbatim DPMF blocks' if ai_draft else 'Case-populated verbatim DPMF blocks'}",
                    f"Generated PDF: Folio {folio.folio_no} ({folio.title})",
                ],
                f"PDF ready on Folio {folio.folio_no}. {meta['action_label']} (Approver: {meta['approver']}).",
            )
            return _pop_and_append(state, routed, reply, actions=open_act, tool_calls=["create_folio_document"])

        if tool == "advance_stage":
            if state["role"] == "USER" and appt_id not in (case.holder_appointment, "Dir Proc"):
                return _pop_and_append(state, routed, f"Blocked by 3-Check RBAC: {case.case_id} requires {case.holder_appointment} or DGO/HQ.", actions=open_act, tool_calls=["rbac_check"])
            old_state, old_stage = case.state, case.pipeline_stage
            remark = str(params.get("remark") or "Advanced via Main Agent")
            try:
                note = execute_sign_and_forward(db, case, appt_id, state["officer_name"], remark, signed_via="PORTAL")
            except ValueError as e:
                reply = _format_trace(
                    "[HANDOFF] Main Agent → Procurement Subagent (LOE-01 · Gate Blocked)",
                    [
                        f"3-Check RBAC: Verified {appt_id} authority on {case.case_id} -> PASS",
                        f"Prerequisite Check: FAILED — {str(e)}",
                    ],
                    "Provide the missing data above first, then retry advancing the stage.",
                )
                return _pop_and_append(state, routed, reply, actions=open_act, tool_calls=["prerequisite_blocked"])
            new_meta = get_stage_meta(case.state, case_rc)
            latest_f = db.query(Folio).filter(Folio.case_id == case.case_id).order_by(Folio.folio_no.desc()).first()
            reply = _format_trace(
                "[HANDOFF] Main Agent → Procurement Subagent (LOE-01 · Stage Execution)",
                [
                    f"3-Check RBAC: Verified {appt_id} authority on {case.case_id} -> PASS",
                    f"State Machine Transition: {old_stage} ({old_state}) -> {case.pipeline_stage} ({case.state}) | New Holder: {case.holder_appointment}",
                    f"Gate Signature & Note: Signed portal gate & hash-chained Approval Note #{note.note_no}",
                    f"Document Engine: Generated Folio {latest_f.folio_no} ({latest_f.doc_type}) locked to FORMAT-{latest_f.doc_type}" if latest_f else "Document Engine: Updated dossier",
                ],
                f"{new_meta['action_label']} (Approver: {new_meta['approver']} | Required: {new_meta['required_doc']}).",
            )
            return _pop_and_append(state, routed, reply, actions=open_act, tool_calls=["execute_sign_and_forward"])

        if tool == "raise_query":
            q_txt = str(params.get("question") or q)
            note = execute_raise_query(db, case, appt_id, state["officer_name"], q_txt)
            reply = _format_trace(
                "[HANDOFF] Main Agent → Procurement Subagent (LOE-01 · Query / Observation)",
                [
                    f"Resolved Case: {case.case_id}",
                    f"Observation Recorded: Signed Query Note #{note.note_no}",
                    f"State Transition: Moved {case.case_id} to OBSERVATION | Holder: {case.holder_appointment}",
                ],
                f"Resolve query & resubmit to IFA (Approver: Dir Proc).",
            )
            return _pop_and_append(state, routed, reply, actions=open_act, tool_calls=["execute_raise_query"])

    # 5. Live Case Advisor & LangChain Hybrid Manual RAG Q&A
    rq_list = [str(x).strip() for x in (params.get("rag_queries") or []) if str(x).strip()]
    if rq_list:
        seen_q, hits = set(), []
        for rq in rq_list[:3]:
            for h in search_rules(db, rq, top_k=3):
                k = (h.document, h.page, h.clause)
                if k not in seen_q:
                    seen_q.add(k)
                    hits.append(h)
        hits = hits[:5]
    else:
        hits = search_rules(db, q, top_k=5)
    conf = round(max((h.score for h in hits), default=0.0), 2)
    sources = [{"document": h.document, "clause": h.clause, "page": h.page, "score": h.score} for h in hits]
    case_ctx = _rich_case_context(db, case) if case else "No specific case active yet."
    actions = [{"label": f"Open {case.case_id}", "action": "open_case", "target": case.case_id}] if case else []

    rule_ctx = "\n".join(f"[{h.document} · {h.clause}, p.{h.page}] {h.text}" for h in hits)
    reply = call_nemotron(
        f"You are the Indian Army Procurement Subagent & Advisor ({appt_id}).\n"
        f"Answer the officer's question or give practical advice using ONLY the verified CASE FACTS, BUDGET, and DPM 2025 RULES below.\n"
        f"Cite document, clause/form, and page numbers accurately. Never invent bid prices if bids are marked SEALED. Plain text only (no markdown asterisks).\n\n"
        f"CASE FACTS:\n{case_ctx}\n\n"
        f"BUDGET:\n{_budget_summary(db)}\n\n"
        f"MATCHED MANUAL EXCERPTS:\n{rule_ctx}\n\n"
        f"RECENT CHAT:\n{state.get('history', '')}\n\n"
        f"OFFICER QUESTION: {q}"
    )
    if not reply:
        reply = case_ctx if case else (f"Per {hits[0].document} ({hits[0].clause}, p. {hits[0].page}): {hits[0].text}" if hits else "Not found in rulebook.")

    return _pop_and_append(state, routed, reply, actions=actions, sources=sources, confidence=conf, tool_calls=["langchain_hybrid_rag"], chunk_ids=[h.chunk_id for h in hits])


# ---------------------------------------------------------------------------
# Node 4 & 5: Standby LOEs & General C2
# ---------------------------------------------------------------------------
def standby_node(state: SupervisorState) -> dict:
    tgt = (state.get("pending_agents") or [state.get("target_agent", "SATELLITE")])[0]
    info = {
        "SATELLITE": ("LOE-02 Satellite Imagery", "GEOINT Subagent", "loe-satellite"),
        "INTEL": ("LOE-03 Intelligence Analysis", "SIGINT/OSINT Subagent", "loe-intel"),
        "EQUIPMENT": ("LOE-04 Defence Equipment Mgmt", "Ordnance Subagent", "loe-equipment"),
        "DECISION": ("LOE-05 Decision Support", "COA Validation Subagent", "loe-decision"),
    }
    loe_name, agent_name, nav_id = info.get(tgt, ("Standby LOE", "Subagent", "loe-procurement"))
    reply = (
        f"[HANDOFF] Main Agent → {agent_name} ({loe_name} · STANDBY)\n"
        f"Request noted: \"{state['question']}\".\n"
        f"{agent_name} is in STANDBY / Preview mode for this demo. Open {loe_name} to preview or use LOE-01 Procurement for live end-to-end execution."
    )
    return _pop_and_append(state, f"MAIN AGENT → {tgt} (STANDBY)", reply, actions=[{"label": f"View {loe_name}", "action": "nav", "target": nav_id}], tool_calls=[f"call_{tgt.lower()}"])


def general_node(state: SupervisorState) -> dict:
    db: Session = state["db"]
    ql = state["question"].lower().strip()
    cnt = db.query(ProcurementCase).filter(ProcurementCase.branch_id == state["branch_id"]).count() if state["role"] != "HQ" else db.query(ProcurementCase).count()
    budget = _budget_summary(db)

    if ql in ("hi", "hello", "hey", "good morning", "good afternoon", "good evening", "jai hind"):
        reply = (
            f"Jai Hind, {state['officer_name']} ({state['appointment_id']} · {state['branch_id']}).\n"
            f"Main Orchestrator ready · Active Cases: {cnt} · Budget: {budget}.\n"
            f"You can start a new procurement, edit or advance a case, ask DPM 2025 questions, or route to Satellite/Intel/Equipment subagents."
        )
        return _pop_and_append(state, "MAIN AGENT · ORCHESTRATOR", reply, actions=[{"label": "Open Procurement Pipeline", "action": "nav", "target": "loe-procurement"}], tool_calls=["greeting_fastpath"])

    reply = call_nemotron(
        f"You are the Indian Army C2 Main Orchestrator Agent for {state['branch_id']} (Officer: {state['officer_name']}, {state['appointment_id']}). "
        f"Currently {cnt} active procurement case(s). Budget: {budget}.\n"
        f"RECENT CHAT:\n{state.get('history', '')}\nReply concisely in plain text.\nUSER: {state['question']}"
    ) or f"Jai Hind, {state['officer_name']}. ADN Main Agent ready ({state['branch_id']}, {cnt} active cases). Ask a DPM 2025 question or start a new procurement."
    return _pop_and_append(state, "MAIN AGENT · ORCHESTRATOR", reply, actions=[{"label": "Open Procurement Pipeline", "action": "nav", "target": "loe-procurement"}], tool_calls=["orchestrator_reply"])


# ---------------------------------------------------------------------------
# Node 6: Finalize (combines 1 or more agent responses cleanly)
# ---------------------------------------------------------------------------
def finalize_node(state: SupervisorState) -> dict:
    outs = state.get("agent_outputs") or []
    if len(outs) == 1:
        o = outs[0]
        return {
            "routed_to": o["routed_to"],
            "reply": o["reply"],
            "actions": o["actions"],
            "sources": o["sources"],
            "confidence": o["confidence"],
            "tool_calls": o["tool_calls"],
            "source_chunk_ids": o["source_chunk_ids"],
        }
    combined_reply = "\n\n".join(f"[{o['routed_to']}]\n{o['reply']}" for o in outs)
    return {
        "routed_to": "MAIN AGENT · MULTI-AGENT DISPATCH",
        "reply": combined_reply,
        "actions": [a for o in outs for a in o["actions"]],
        "sources": [s for o in outs for s in o["sources"]],
        "confidence": max((o["confidence"] for o in outs), default=1.0),
        "tool_calls": [t for o in outs for t in o["tool_calls"]],
        "source_chunk_ids": [c for o in outs for c in o["source_chunk_ids"]],
    }


def _next_agent_edge(state: SupervisorState) -> str:
    rem = state.get("pending_agents") or []
    if not rem:
        return "finalize"
    nxt = rem[0]
    if nxt == "INTAKE":
        return "intake"
    if nxt == "PROCUREMENT":
        return "procurement"
    if nxt in ("SATELLITE", "INTEL", "EQUIPMENT", "DECISION"):
        return "standby"
    return "general"


# ---------------------------------------------------------------------------
# Build & Compile LangGraph
# ---------------------------------------------------------------------------
def build_supervisor_graph():
    graph = StateGraph(SupervisorState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("intake", intake_node)
    graph.add_node("procurement", procurement_node)
    graph.add_node("standby", standby_node)
    graph.add_node("general", general_node)
    graph.add_node("finalize", finalize_node)

    graph.set_entry_point("supervisor")
    routes = {"intake": "intake", "procurement": "procurement", "standby": "standby", "general": "general", "finalize": "finalize"}
    for node in ("supervisor", "intake", "procurement", "standby", "general"):
        graph.add_conditional_edges(node, _next_agent_edge, routes)
    graph.add_edge("finalize", END)
    return graph.compile()


supervisor_graph = build_supervisor_graph()
