from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.security import OfficerSession, get_current_session, require_roles
from app.db.models import (
    Branch,
    DgoRule,
    InterbranchRequest,
    LogLine,
    ProcurementCase,
    TransferManifest,
)
from app.db.session import get_db
from app.services.procurement_ops import append_log_line

router = APIRouter(prefix="/api", tags=["oversight"])


class DgoDecisionReq(BaseModel):
    decision: str  # APPROVED | DENIED
    remark: str = ""


class DgoRuleUpdateReq(BaseModel):
    plain_text: str
    effect: str = "ALLOW"
    enabled: bool = True


class BreakGlassReq(BaseModel):
    branch_id: str
    justification: str


@router.get("/dgo/approvals")
def get_dgo_approvals(session: OfficerSession = Depends(require_roles("DGO", "HQ")), db: Session = Depends(get_db)):
    q = db.query(InterbranchRequest)
    if session.role != "HQ":
        q = q.filter((InterbranchRequest.to_branch == session.branch_id) | (InterbranchRequest.from_branch == session.branch_id))
    rows = q.order_by(InterbranchRequest.created_at.desc()).all()
    return {
        "requests": [
            {
                "id": r.id,
                "from_branch": r.from_branch,
                "to_branch": r.to_branch,
                "case_id": r.case_id,
                "requested_by": r.requested_by,
                "subject": r.subject,
                "rule_id": r.rule_id,
                "status": r.status,
                "reason": r.reason,
            }
            for r in rows
        ]
    }


@router.post("/dgo/approvals/{req_id}")
def decide_dgo_approval(
    req_id: str,
    body: DgoDecisionReq,
    session: OfficerSession = Depends(require_roles("DGO", "HQ")),
    db: Session = Depends(get_db),
):
    r = db.query(InterbranchRequest).filter(InterbranchRequest.id == req_id).first()
    if not r:
        raise HTTPException(404, "Inter-branch request not found")

    dec = body.decision.strip().upper()
    # Enforce DGO plain-language rules live!
    rules = db.query(DgoRule).filter(DgoRule.branch_id == session.branch_id, DgoRule.enabled == True).all()
    for rule in rules:
        if rule.keyword_scope in r.subject.lower() and rule.effect == "DENY" and dec == "APPROVED":
            r.status = "BLOCKED"
            r.reason = f"Blocked by {rule.id}: {rule.plain_text}"
            append_log_line(db, "OFFICER", session.appointment_id, session.branch_id, "DGO_IB_BLOCK", req_id, "BLOCKED", rule.id)
            db.commit()
            return {"request": {"id": r.id, "status": r.status, "reason": r.reason}}

    r.status = dec
    r.reason = body.remark or f"{dec} by {session.officer.name}"
    append_log_line(db, "OFFICER", session.appointment_id, session.branch_id, "DGO_IB_DECIDE", req_id, dec, r.rule_id)
    db.commit()
    return {"request": {"id": r.id, "status": r.status, "reason": r.reason}}


@router.get("/dgo/rules")
def get_dgo_rules(session: OfficerSession = Depends(require_roles("DGO", "HQ")), db: Session = Depends(get_db)):
    q = db.query(DgoRule)
    if session.role != "HQ":
        q = q.filter(DgoRule.branch_id == session.branch_id)
    return {
        "rules": [
            {"id": r.id, "branch_id": r.branch_id, "plain_text": r.plain_text, "effect": r.effect, "keyword_scope": r.keyword_scope, "enabled": r.enabled}
            for r in q.order_by(DgoRule.id.asc()).all()
        ]
    }


@router.put("/dgo/rules/{rule_id}")
def update_dgo_rule(
    rule_id: str,
    body: DgoRuleUpdateReq,
    session: OfficerSession = Depends(require_roles("DGO", "HQ")),
    db: Session = Depends(get_db),
):
    r = db.query(DgoRule).filter(DgoRule.id == rule_id).first()
    if not r:
        raise HTTPException(404, "DGO rule not found")
    r.plain_text = body.plain_text
    r.effect = body.effect.upper()
    r.enabled = body.enabled
    append_log_line(db, "OFFICER", session.appointment_id, session.branch_id, "UPDATE_DGO_RULE", f"{rule_id} -> {r.effect}", "PASS", rule_id)
    db.commit()
    return {"rule": {"id": r.id, "plain_text": r.plain_text, "effect": r.effect, "enabled": r.enabled}}


@router.get("/hq/overview")
def hq_overview(session: OfficerSession = Depends(require_roles("HQ")), db: Session = Depends(get_db)):
    branches = db.query(Branch).filter(Branch.id != "HQ-GC").order_by(Branch.id.asc()).all()
    branch_rows = []
    for b in branches:
        cnt = db.query(ProcurementCase).filter(ProcurementCase.branch_id == b.id).count()
        branch_rows.append({
            "id": b.id, "name": b.name, "code": b.code, "dgo": b.dgo_name,
            "active_cases": cnt, "sla": b.sla_pct, "compliance": b.compliance_status,
        })
    ibs = db.query(InterbranchRequest).order_by(InterbranchRequest.created_at.desc()).all()
    logs = db.query(LogLine).order_by(LogLine.seq.desc()).limit(25).all()
    return {
        "branches": branch_rows,
        "interbranch_ledger": [
            {"id": i.id, "from": i.from_branch, "to": i.to_branch, "subject": i.subject, "rule_id": i.rule_id, "status": i.status}
            for i in ibs
        ],
        "logs": [
            {"seq": l.seq, "time": l.time, "branch": l.branch_id, "actor_type": l.actor_type, "appointment": l.appointment, "action": l.action, "object": l.object, "result": l.result}
            for l in logs
        ],
    }


@router.post("/hq/break-glass")
def hq_break_glass(body: BreakGlassReq, session: OfficerSession = Depends(require_roles("HQ")), db: Session = Depends(get_db)):
    if not body.justification.strip():
        raise HTTPException(400, "Break-Glass requires written justification")
    append_log_line(db, "HQ", session.appointment_id, body.branch_id, "BREAK_GLASS_ACCESS", f"{body.branch_id}: {body.justification[:60]}", "LOGGED_BOTH_CHAINS", "HQ-BG-01")
    cases = db.query(ProcurementCase).filter(ProcurementCase.branch_id == body.branch_id).limit(10).all()
    db.commit()
    return {
        "notified_dgo": True,
        "branch_id": body.branch_id,
        "cases": [{"case_id": c.case_id, "item": c.item, "state": c.state, "est_value": c.est_value} for c in cases],
    }


@router.get("/crossings")
def list_zone1_crossings(session: OfficerSession = Depends(get_current_session), db: Session = Depends(get_db)):
    rows = db.query(TransferManifest).order_by(TransferManifest.created_at.desc()).all()
    return {
        "label": "Planned External Bridge Design (Zone 1 Air-Gapped Transfer)",
        "steps": [
            "1. Officer Request",
            "2. Manifest + SHA-256 Hashes",
            "3. Sanitise / Strip Internal Notes",
            "4. Officer Release",
            "5. Diode / Media Transfer",
            "6. Dual-Side Log",
        ],
        "manifests": [
            {
                "id": m.id,
                "portal": m.portal,
                "case_id": m.case_id,
                "direction": m.direction,
                "step_index": m.step_index,
                "status": m.status,
                "sha256": m.manifest_sha256[:16] + "...",
                "sanitised_fields": m.sanitised_fields,
            }
            for m in rows
        ],
    }
