from datetime import datetime, timezone
import os
import socket
import urllib.request
import json
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import OLLAMA_URL, OPENROUTER_API_KEY, OPENROUTER_MODEL
from app.core.security import OfficerSession, get_current_session
from app.db.crypto import compute_log_hash, compute_note_hash, decrypt_price
from app.db.models import (
    AgentDraft,
    Bid,
    BidCheck,
    BudgetHead,
    Contract,
    LedgerEntry,
    LogLine,
    Note,
    ProcurementCase,
    StageNorm,
)
from app.db.session import get_db
from app.services.rag_engine import MANUALS_DIR, get_manuals_status, rebuild_rag_index, retrieve_rules
from app.services.route_registry import ADDON_CATEGORIES, PROCUREMENT_ROUTES, UNIVERSAL_BACKBONE

router = APIRouter(prefix="/api", tags=["core"])


def _probe_external_network() -> bool:
    """Fast 400ms socket probe to test whether device is truly offline."""
    try:
        s = socket.create_connection(("1.1.1.1", 53), timeout=0.4)
        s.close()
        return True
    except Exception:
        return False


def _probe_ollama() -> tuple[bool, list[str]]:
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=0.8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            models = [m.get("name", "") for m in data.get("models", [])]
            return True, models
    except Exception:
        return False, []


@router.get("/routes")
def list_procurement_routes():
    return {
        "routes": list(PROCUREMENT_ROUTES.values()),
        "addons": list(ADDON_CATEGORIES.values()),
        "backbone": UNIVERSAL_BACKBONE,
    }


@router.get("/manuals")
def list_manuals(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    return get_manuals_status(db)


@router.post("/manuals/upload")
async def upload_manual_pdf(
    file: UploadFile = File(...),
    session: OfficerSession = Depends(get_current_session),
    db: Session = Depends(get_db),
):
    fname = os.path.basename(file.filename or "")
    if not fname.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF manual files are supported.")
    dest = os.path.join(MANUALS_DIR, fname)
    content = await file.read()
    with open(dest, "wb") as f:
        f.write(content)
    res = rebuild_rag_index(db)
    return res


@router.post("/manuals/reindex")
def reindex_manuals(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    return rebuild_rag_index(db)


@router.delete("/manuals/{filename}")
def delete_manual(filename: str, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    safe_name = os.path.basename(filename)
    fpath = os.path.join(MANUALS_DIR, safe_name)
    if os.path.exists(fpath):
        os.remove(fpath)
    return rebuild_rag_index(db)


@router.get("/manuals/search")
def search_manuals_endpoint(q: str, top_k: int = 5, session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    hits = retrieve_rules(db, q, top_k=top_k)
    return {
        "query": q,
        "hits": [
            {"document": h.document, "clause": h.clause, "page": h.page, "score": h.score, "text": h.text}
            for h in hits
        ],
    }


@router.get("/health")
def health():
    external_up = _probe_external_network()
    ollama_up, models = _probe_ollama()
    has_or = bool(OPENROUTER_API_KEY)
    agent_label = (
        f"Online · {OPENROUTER_MODEL.split('/')[-1]}" if has_or
        else ("Online · on-premise" if ollama_up else "Standby · add OPENROUTER_API_KEY")
    )
    return {
        "status": "ok",
        "network": "EXTERNAL LINK DETECTED" if external_up else "ADN · isolated",
        "offline_verified": not external_up,
        "agent": agent_label,
        "ollama_online": ollama_up or has_or,
        "ollama_models": models,
    }


@router.get("/dashboard")
def dashboard(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    cases = db.query(ProcurementCase).all()
    norms = {n.stage_label: n.norm_days for n in db.query(StageNorm).all()}
    now = datetime.now(timezone.utc)

    stage_order = ["01 SoC", "02 AoN", "03 RFP", "04 TEC", "05 CNC", "06 Contract", "07 I-Note", "08 Payment"]
    state_to_bucket = {
        "DRAFT_SOC": "01 SoC", "SOC_APPROVED": "01 SoC",
        "SPECS_VETTED": "02 AoN", "FIN_VETTING": "02 AoN", "OBSERVATION": "02 AoN", "SANCTIONED": "02 AoN",
        "RFP_ISSUED": "03 RFP", "BIDS_RECEIVED": "03 RFP",
        "TECH_EVAL": "04 TEC",
        "TEC_APPROVED": "05 CNC", "CNC": "05 CNC", "PRICE_OPEN": "05 CNC", "AWARD_SANCTIONED": "05 CNC",
        "CONTRACTED": "06 Contract",
        "INSPECTED": "07 I-Note", "RECEIVED": "07 I-Note",
        "BILLED": "08 Payment", "PAID": "08 Payment",
    }
    stage_counts = {s: 0 for s in stage_order}
    stalled_cases = []

    for c in cases:
        bucket = c.pipeline_stage if c.pipeline_stage in stage_counts else state_to_bucket.get(c.state, "01 SoC")
        stage_counts[bucket] += 1
        entered = c.stage_entered_at
        if entered.tzinfo is None:
            entered = entered.replace(tzinfo=timezone.utc)
        days_in = max(0, (now - entered).days)
        norm = norms.get(c.pipeline_stage, 10)
        if days_in > norm:
            stalled_cases.append({"case_id": c.case_id, "item": c.item, "stage": c.pipeline_stage, "days": days_in, "norm": norm, "holder": c.holder_appointment})

    # Budget metrics
    bh = db.query(BudgetHead).first()
    entries = db.query(LedgerEntry).filter(LedgerEntry.budget_head_id == bh.id).all() if bh else []
    spent = sum(e.amount for e in entries if e.entry_type == "EXPENDITURE")
    committed = sum(e.amount for e in entries if e.entry_type == "COMMITMENT")
    allot = bh.allotment if bh else 1
    spent_pct = round(spent * 100 / allot)
    committed_pct = round(committed * 100 / allot)
    free_pct = max(0, 100 - spent_pct - committed_pct)

    # Mini-CST for PR-0412
    focus = db.query(ProcurementCase).filter(ProcurementCase.case_id == "PR-0412").first()
    mini_cst = []
    if focus:
        for b in db.query(Bid).filter(Bid.case_id == focus.case_id).order_by(Bid.bid_id.asc()).all():
            chk = db.query(BidCheck).filter(BidCheck.bid_id == b.bid_id).first()
            price_val = decrypt_price(b.encrypted_price, focus.encrypted_price_key) if focus.price_key_released else None
            mini_cst.append({
                "vendor": b.vendor_name,
                "result": "Compliant" if (not chk or chk.result == "PASS") else "Non-compliant",
                "reason": chk.reason if chk else "",
                "price": f"₹ {price_val:,}" if price_val is not None else "SEALED",
            })

    contract_340 = db.query(Contract).filter(Contract.case_id == "PR-0340").first()
    draft_420 = db.query(AgentDraft).filter(AgentDraft.case_id == "PR-0420").first()
    logs = db.query(LogLine).order_by(LogLine.seq.desc()).limit(10).all()

    return {
        "total_cases": len(cases),
        "stalled_count": len(stalled_cases),
        "stalled_cases": stalled_cases,
        "stages": [{"stage": s, "count": stage_counts[s], "norm_days": norms.get(s, 10)} for s in stage_order],
        "budget": {
            "code_head": bh.code_head if bh else "110/04",
            "allotment": allot,
            "spent": spent,
            "committed": committed,
            "free": max(0, allot - spent - committed),
            "spent_pct": spent_pct,
            "committed_pct": committed_pct,
            "free_pct": free_pct,
        },
        "insights": {
            "pbg_expiring": {"case_id": contract_340.case_id, "days_left": max(0, (contract_340.pbg_expiry.replace(tzinfo=timezone.utc) - now).days)} if contract_340 else None,
            "draft_ready": {"case_id": draft_420.case_id, "title": draft_420.title} if draft_420 else None,
        },
        "focus_case": {
            "case_id": focus.case_id,
            "item": focus.item,
            "state": focus.state,
            "price_key_released": focus.price_key_released,
            "mini_cst": mini_cst,
        } if focus else None,
        "latest_logs": [
            {"seq": l.seq, "time": l.time, "actor_type": l.actor_type, "appointment": l.appointment, "action": l.action, "object": l.object, "result": l.result}
            for l in logs
        ],
    }


@router.get("/budget")
def get_budget(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    bh = db.query(BudgetHead).first()
    entries = db.query(LedgerEntry).filter(LedgerEntry.budget_head_id == bh.id).order_by(LedgerEntry.id.asc()).all() if bh else []
    return {
        "budget_head": {"id": bh.id, "code_head": bh.code_head, "title": bh.title, "allotment": bh.allotment} if bh else None,
        "entries": [
            {"id": e.id, "type": e.entry_type, "amount": e.amount, "case_id": e.case_id, "note": e.note}
            for e in entries
        ],
    }


@router.get("/logs")
def get_logs(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    q = db.query(LogLine)
    if session.role != "HQ":
        q = q.filter(LogLine.branch_id == session.branch_id)
    rows = q.order_by(LogLine.seq.desc()).limit(50).all()
    return {
        "logs": [
            {
                "seq": r.seq, "time": r.time, "actor_type": r.actor_type, "appointment": r.appointment,
                "branch": r.branch_id, "action": r.action, "object": r.object, "result": r.result,
                "rule_id": r.rule_id, "hash": r.hash[:16] + "...",
            }
            for r in rows
        ]
    }


@router.get("/verify-chain")
def verify_chain(db: Session = Depends(get_db)):
    broken = []
    case_ids = [r[0] for r in db.query(Note.case_id).distinct().all()]
    for cid in case_ids:
        notes = db.query(Note).filter(Note.case_id == cid).order_by(Note.note_no.asc()).all()
        prev = "GENESIS"
        for n in notes:
            expected = compute_note_hash(prev, n.note_no, n.author_appointment, n.text, n.signed_at)
            if n.prev_hash != prev or n.hash != expected:
                broken.append({"table": "note", "case_id": cid, "note_no": n.note_no})
            prev = n.hash

    logs = db.query(LogLine).order_by(LogLine.seq.asc()).all()
    prev_l = "GENESIS"
    for l in logs:
        expected_l = compute_log_hash(prev_l, l.seq, l.time, l.appointment, l.action, l.object, l.result)
        if l.prev_hash != prev_l or l.hash != expected_l:
            broken.append({"table": "log_line", "seq": l.seq})
        prev_l = l.hash

    return {
        "status": "TAMPERED" if broken else "VALID",
        "notes_checked": db.query(Note).count(),
        "logs_checked": len(logs),
        "broken": broken,
    }


@router.get("/notifications")
def get_approval_notifications(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    q = db.query(LogLine).filter(LogLine.action.in_(("ADVANCE_STAGE", "DGO_IB_DECIDE")))
    if session.role != "HQ":
        q = q.filter(LogLine.branch_id == session.branch_id)
    rows = q.order_by(LogLine.seq.desc()).limit(25).all()
    return {
        "notifications": [
            {
                "id": f"notif-{r.seq}",
                "seq": r.seq,
                "time": r.time,
                "branch": r.branch_id,
                "appointment": r.appointment,
                "action": r.action,
                "title": f"Approval Done · {r.object.split(' ')[0]}",
                "detail": f"{r.object} approved by {r.appointment} ({r.result})",
            }
            for r in rows
        ]
    }
